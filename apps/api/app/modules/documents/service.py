import logging
import uuid

from sqlalchemy import Select, func, or_, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, aliased

from app.core.errors import AppError
from app.core.storage import StorageBackend, StorageError
from app.db.models import Collection, Document, DocumentChunk, Profile
from app.modules.documents.schemas import DocumentOut
from app.modules.documents.validation import ValidatedPdf, clean_title, safe_filename

logger = logging.getLogger("knowbase.documents")

Uploader = aliased(Profile)


def _base_query(org_id: uuid.UUID) -> Select[Document, str, str]:
    return (
        select(Document, Collection.name, func.coalesce(Uploader.full_name, Uploader.email))
        .join(Collection, Collection.id == Document.collection_id)
        .outerjoin(Uploader, Uploader.id == Document.uploaded_by)
        .where(Document.organization_id == org_id)
    )


def _to_out(doc: Document, collection_name: str, uploader: str | None) -> DocumentOut:
    return DocumentOut(
        id=doc.id,
        title=doc.title,
        original_filename=doc.original_filename,
        collection_id=doc.collection_id,
        collection_name=collection_name,
        status=doc.status,
        error_message=doc.error_message,
        page_count=doc.page_count,
        size_bytes=doc.size_bytes,
        uploaded_by_name=uploader,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
        processed_at=doc.processed_at,
    )


def list_documents(
    db: Session,
    org_id: uuid.UUID,
    *,
    collection_id: uuid.UUID | None,
    status: str | None,
    search: str | None,
    limit: int,
    offset: int,
) -> tuple[list[DocumentOut], int]:
    query = _base_query(org_id)
    if collection_id:
        query = query.where(Document.collection_id == collection_id)
    if status:
        query = query.where(Document.status == status)
    if search:
        pattern = "%" + search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        query = query.where(
            or_(Document.title.ilike(pattern), Document.original_filename.ilike(pattern))
        )
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    rows = db.execute(query.order_by(Document.created_at.desc()).limit(limit).offset(offset)).all()
    return [_to_out(row[0], row[1], row[2]) for row in rows], total


def get_document(db: Session, org_id: uuid.UUID, document_id: uuid.UUID) -> DocumentOut:
    row = db.execute(_base_query(org_id).where(Document.id == document_id)).first()
    if row is None:
        raise AppError(404, "document_not_found", "Dokumen tidak ditemukan.")
    return _to_out(row[0], row[1], row[2])


def get_document_row(db: Session, org_id: uuid.UUID, document_id: uuid.UUID) -> Document:
    doc = db.scalar(
        select(Document).where(Document.id == document_id, Document.organization_id == org_id)
    )
    if doc is None:
        raise AppError(404, "document_not_found", "Dokumen tidak ditemukan.")
    return doc


def resolve_collection(
    db: Session, org_id: uuid.UUID, collection_id: uuid.UUID | None
) -> Collection:
    query = select(Collection).where(Collection.organization_id == org_id)
    if collection_id:
        query = query.where(Collection.id == collection_id)
    else:
        query = query.order_by(Collection.created_at)
    collection = db.scalars(query.limit(1)).first()
    if collection is None:
        raise AppError(404, "collection_not_found", "Koleksi tidak ditemukan.")
    return collection


def create_document(
    db: Session,
    storage: StorageBackend,
    *,
    org_id: uuid.UUID,
    user_id: uuid.UUID,
    collection: Collection,
    pdf: ValidatedPdf,
    filename: str,
    title: str | None,
) -> DocumentOut:
    duplicate = db.scalar(
        select(Document.title).where(
            Document.organization_id == org_id, Document.sha256 == pdf.sha256
        )
    )
    if duplicate is not None:
        raise AppError(
            409, "duplicate_document", f"File yang sama sudah diunggah sebagai “{duplicate}”."
        )

    doc_id = uuid.uuid4()
    storage_path = f"org/{org_id}/doc/{doc_id}.pdf"
    try:
        storage.upload(storage_path, pdf.data, "application/pdf")
    except StorageError as exc:
        logger.error("Upload storage gagal doc=%s: %s", doc_id, exc)
        raise AppError(502, "storage_error", "Gagal menyimpan file. Coba lagi.") from exc

    doc = Document(
        id=doc_id,
        organization_id=org_id,
        collection_id=collection.id,
        title=(title or "").strip()[:255] or clean_title(filename),
        original_filename=safe_filename(filename),
        storage_path=storage_path,
        mime_type="application/pdf",
        size_bytes=len(pdf.data),
        sha256=pdf.sha256,
        page_count=pdf.page_count,
        status="pending",
        uploaded_by=user_id,
    )
    db.add(doc)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        storage.delete([storage_path])
        raise AppError(409, "duplicate_document", "File yang sama sudah diunggah.") from exc
    return get_document(db, org_id, doc_id)


def delete_document(
    db: Session, storage: StorageBackend, org_id: uuid.UUID, document_id: uuid.UUID
) -> None:
    doc = get_document_row(db, org_id, document_id)
    path = doc.storage_path
    db.delete(doc)  # chunk ikut terhapus (ON DELETE CASCADE)
    db.commit()
    try:
        storage.delete([path])
    except StorageError as exc:
        # Data di database sudah terhapus; file yatim dicatat untuk dibersihkan manual.
        logger.error("File gagal dihapus dari storage path=%s: %s", path, exc)


def move_document(db: Session, doc: Document, collection_id: uuid.UUID) -> None:
    """Pindah koleksi: kolom collection_id di chunk juga diperbarui (dipakai filter pencarian)."""
    doc.collection_id = collection_id
    db.execute(
        update(DocumentChunk)
        .where(DocumentChunk.document_id == doc.id)
        .values(collection_id=collection_id)
    )
