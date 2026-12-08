"""Pipeline pemrosesan satu dokumen: unduh -> ekstrak -> bersihkan -> potong -> embedding -> simpan.

Antrian memakai tabel `documents` (kolom status) dengan `FOR UPDATE SKIP LOCKED`, sehingga
beberapa proses worker bisa berjalan bersamaan tanpa mengambil dokumen yang sama, dan dokumen
yang terputus di tengah jalan (server restart) akan diambil ulang setelah batas waktu.
"""

import logging
import time
import uuid
from dataclasses import dataclass

from sqlalchemy import delete, func, insert, select, text, update
from sqlalchemy.orm import Session

from app.ai.providers import AIProviderError, EmbeddingProvider
from app.core.config import Settings
from app.core.storage import StorageBackend, StorageError
from app.db.models import Document, DocumentChunk
from app.modules.ingestion.chunk import chunk_pages, embedding_input
from app.modules.ingestion.clean import clean_pages
from app.modules.ingestion.extract import extract_pages

logger = logging.getLogger("knowbase.ingestion")

STALE_LOCK_MINUTES = 15
MIN_TEXT_CHARS = 20


class PermanentIngestionError(Exception):
    """Kesalahan yang tidak akan hilang bila dicoba ulang. Pesan aman ditampilkan ke user."""


@dataclass(frozen=True)
class IngestionResult:
    document_id: uuid.UUID
    status: str
    chunks: int = 0
    seconds: float = 0.0


def claim_next(db: Session) -> uuid.UUID | None:
    """Ambil satu dokumen yang menunggu (atau macet) dan tandai 'processing' secara atomik."""
    row = db.execute(
        text(
            """
            update documents set status = 'processing', locked_at = now(), attempts = attempts + 1
            where id = (
              select id from documents
              where status = 'pending'
                 or (status = 'processing' and locked_at < now() - make_interval(mins => :stale))
              order by created_at
              for update skip locked
              limit 1
            )
            returning id
            """
        ),
        {"stale": STALE_LOCK_MINUTES},
    ).first()
    db.commit()
    return row[0] if row else None


def _fail(db: Session, document_id: uuid.UUID, message: str) -> None:
    db.execute(
        update(Document)
        .where(Document.id == document_id)
        .values(status="failed", error_message=message, locked_at=None)
    )
    db.commit()


def process_document(
    db: Session,
    document_id: uuid.UUID,
    *,
    storage: StorageBackend,
    embeddings: EmbeddingProvider,
    settings: Settings,
) -> IngestionResult:
    started = time.perf_counter()
    # populate_existing: baca ulang dari DB; objek di memori bisa basi (claim memakai SQL mentah).
    doc = db.get(Document, document_id, populate_existing=True)
    if doc is None:  # dihapus saat menunggu
        return IngestionResult(document_id, "deleted")
    title, org_id, collection_id = doc.title, doc.organization_id, doc.collection_id

    try:
        data = storage.download(doc.storage_path)
        pages = clean_pages(extract_pages(data))
        if sum(len(p.text) for p in pages) < MIN_TEXT_CHARS:
            raise PermanentIngestionError(
                "PDF tidak berisi teks yang bisa dibaca (kemungkinan hasil scan/gambar). "
                "OCR belum didukung."
            )
        chunks = chunk_pages(
            pages,
            target_chars=settings.chunk_target_chars,
            overlap_chars=settings.chunk_overlap_chars,
        )
        vectors = embeddings.embed([embedding_input(title, c) for c in chunks])
        if len(vectors) != len(chunks):
            raise AIProviderError("Jumlah embedding tidak sesuai.", retryable=True)
    except PermanentIngestionError as exc:
        logger.info("Dokumen %s gagal diproses: %s", document_id, exc)
        _fail(db, document_id, str(exc))
        return IngestionResult(document_id, "failed")
    except (AIProviderError, StorageError) as exc:
        db.rollback()
        retryable = getattr(exc, "retryable", True)
        current = db.scalar(select(Document.attempts).where(Document.id == document_id))
        attempts = current if current is not None else settings.worker_max_attempts
        if retryable and attempts < settings.worker_max_attempts:
            logger.warning("Dokumen %s akan dicoba ulang (%s): %s", document_id, attempts, exc)
            db.execute(
                update(Document)
                .where(Document.id == document_id)
                .values(status="pending", locked_at=None)
            )
            db.commit()
            return IngestionResult(document_id, "pending")
        _fail(
            db,
            document_id,
            "Gagal memproses dokumen setelah beberapa percobaan. Coba proses ulang.",
        )
        return IngestionResult(document_id, "failed")
    except Exception:
        logger.exception("Error tak terduga saat memproses dokumen %s", document_id)
        db.rollback()
        _fail(db, document_id, "Terjadi kesalahan tak terduga saat memproses dokumen.")
        return IngestionResult(document_id, "failed")

    # Simpan semua chunk + ubah status dalam SATU transaksi: tidak ada keadaan setengah jadi.
    db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document_id))
    if chunks:
        db.execute(
            insert(DocumentChunk),
            [
                {
                    "document_id": document_id,
                    "organization_id": org_id,
                    "collection_id": collection_id,
                    "chunk_index": c.chunk_index,
                    "page_number": c.page_number,
                    "content": c.content,
                    "token_count": c.token_count,
                    "embedding": v,
                    "embedding_model": embeddings.model,
                }
                for c, v in zip(chunks, vectors, strict=True)
            ],
        )
    result = db.execute(
        update(Document)
        .where(Document.id == document_id, Document.status == "processing")
        .values(
            status="ready",
            error_message=None,
            locked_at=None,
            page_count=len(pages),
            processed_at=func.now(),
        )
    )
    if result.rowcount == 0:  # type: ignore[attr-defined]
        db.rollback()  # dokumen dihapus / diubah selama diproses
        return IngestionResult(document_id, "skipped")
    db.commit()
    seconds = time.perf_counter() - started
    logger.info("Dokumen %s siap: %d chunk, %.2f detik", document_id, len(chunks), seconds)
    return IngestionResult(document_id, "ready", len(chunks), seconds)


def process_next(
    db: Session, *, storage: StorageBackend, embeddings: EmbeddingProvider, settings: Settings
) -> IngestionResult | None:
    document_id = claim_next(db)
    if document_id is None:
        return None
    return process_document(
        db, document_id, storage=storage, embeddings=embeddings, settings=settings
    )


def count_chunks(db: Session, document_id: uuid.UUID) -> int:
    return (
        db.scalar(
            select(func.count())
            .select_from(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
        )
        or 0
    )
