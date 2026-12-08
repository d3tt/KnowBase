"""Worker latar belakang: berjalan di thread terpisah dalam proses API (cocok untuk Render/Railway).

Ia memproses antrian dokumen terus-menerus, dan bisa "dibangunkan" segera setelah ada unggahan baru.
"""

import logging
import threading

from app.ai.providers import EmbeddingProvider
from app.core.config import Settings
from app.core.storage import StorageBackend
from app.db.session import Database
from app.modules.ingestion.pipeline import process_next

logger = logging.getLogger("knowbase.worker")


class IngestionWorker:
    def __init__(
        self,
        database: Database,
        storage: StorageBackend,
        embeddings: EmbeddingProvider,
        settings: Settings,
    ) -> None:
        self._database = database
        self._storage = storage
        self._embeddings = embeddings
        self._settings = settings
        self._wake = threading.Event()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="ingestion-worker", daemon=True)
        self._thread.start()
        logger.info("Ingestion worker berjalan")

    def wake(self) -> None:
        self._wake.set()

    def stop(self, timeout: float = 10.0) -> None:
        self._stop.set()
        self._wake.set()
        if self._thread:
            self._thread.join(timeout)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                with self._database.session_factory() as db:
                    result = process_next(
                        db,
                        storage=self._storage,
                        embeddings=self._embeddings,
                        settings=self._settings,
                    )
            except Exception:
                logger.exception("Worker error; mencoba lagi nanti")
                result = None
            if result is None:
                self._wake.wait(self._settings.worker_poll_seconds)
                self._wake.clear()
