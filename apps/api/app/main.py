"""Titik masuk aplikasi FastAPI KnowBase.

Jalankan saat development:
    uv run uvicorn app.main:app --reload
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import health
from app.core.config import Settings, get_settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging
from app.core.middleware import request_context_middleware


def create_app(settings: Settings | None = None) -> FastAPI:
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
    register_error_handlers(app)
    app.include_router(health.router)
    return app


app = create_app()
