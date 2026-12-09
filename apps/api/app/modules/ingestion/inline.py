"""Mode ingestion "inline": untuk hosting serverless (mis. Vercel Functions).

Di serverless tidak ada thread yang hidup terus, jadi antrean diproses sebagai *background task*
setelah request yang relevan (unggah, proses ulang, atau daftar dokumen yang masih menunggu).
Antrean tetap di database (SKIP LOCKED), jadi aman bila beberapa instance memproses bersamaan.
"""

import logging

from fastapi import BackgroundTasks, Request

from app.ai.providers import EmbeddingProvider
from app.core.config import Settings
from app.core.storage import StorageBackend
from app.db.session import Database
from app.modules.ingestion.pipeline import process_next

logger = logging.getLogger("knowbase.ingestion.inline")


def drain_queue(
    database: Database,
    storage: StorageBackend,
    embeddings: EmbeddingProvider,
    settings: Settings,
    max_items: int,
) -> int:
    """Proses dokumen yang menunggu sampai antrean kosong atau `max_items` tercapai."""
    processed = 0
    while processed < max_items:
        try:
            with database.session_factory() as db:
                result = process_next(db, storage=storage, embeddings=embeddings, settings=settings)
        except Exception:
            logger.exception("Gagal memproses antrean dokumen")
            break
        if result is None:
            break
        processed += 1
    return processed


def kick_ingestion(request: Request, background_tasks: BackgroundTasks) -> None:
    """Beri tahu pemroses bahwa ada pekerjaan: bangunkan worker, atau jadwalkan background task."""
    state = request.app.state
    worker = getattr(state, "ingestion_worker", None)
    if worker is not None:
        worker.wake()
        return
    settings: Settings = state.settings
    if settings.ingest_mode != "inline":
        return
    if state.db is None or state.storage is None or state.ai is None:
        return
    background_tasks.add_task(
        drain_queue, state.db, state.storage, state.ai[0], settings, settings.inline_max_documents
    )
