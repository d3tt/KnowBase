"""Titik masuk aplikasi FastAPI KnowBase.

Jalankan saat development:
    uv run uvicorn app.main:app --reload
"""

import secrets

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import dev_files, health
from app.core.auth import SupabaseTokenVerifier, TokenVerifier
from app.core.config import Settings, get_settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.middleware import request_context_middleware
from app.core.storage import LocalStorage, StorageBackend, SupabaseStorage
from app.db.session import Database, create_db_engine
from app.modules.collections import router as collections
from app.modules.documents import router as documents
from app.modules.organizations import router as organizations


def create_app(
    settings: Settings | None = None,
    *,
    database: Database | None = None,
    token_verifier: TokenVerifier | None = None,
    storage: StorageBackend | None = None,
) -> FastAPI:
    settings = settings or get_settings()
    configure_logging(settings.log_level)

    app = FastAPI(
        title="KnowBase API",
        version=settings.app_version,
        description="Backend KnowBase: dokumen, pencarian semantik, dan chat RAG.",
        # Dokumentasi interaktif hanya aktif di luar production.
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/openapi.json",
    )

    # CORS: hanya frontend yang terdaftar yang boleh memanggil API dari browser.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=False,  # Auth memakai header Bearer, bukan cookie.
        allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
    )
    app.middleware("http")(request_context_middleware)

    app.state.settings = settings
    # Dependency luar dibuat sekali; tes bisa menyuntikkan versi palsu/lokal.
    if database is None and settings.database_url is not None:
        database = Database(create_db_engine(settings))
    app.state.db = database
    if token_verifier is None and settings.supabase_url:
        token_verifier = SupabaseTokenVerifier(settings)
    app.state.token_verifier = token_verifier
    if storage is None:
        storage = _default_storage(settings)
    app.state.storage = storage
    app.state.ingestion_worker = None

    register_error_handlers(app)
    app.include_router(health.router)
    app.include_router(organizations.router)
    app.include_router(collections.router)
    app.include_router(documents.router)
    if isinstance(storage, LocalStorage):
        app.include_router(dev_files.router)
    return app


def _default_storage(settings: Settings) -> StorageBackend | None:
    if settings.storage_backend == "local":
        return LocalStorage(settings, secret=secrets.token_bytes(32))
    if settings.supabase_url and settings.supabase_secret_key is not None:
        return SupabaseStorage(settings)
    return None


app = create_app()
