"""Koneksi database (SQLAlchemy 2, driver psycopg 3).

Kita memakai SQLAlchemy versi sinkron: lebih sederhana, dan FastAPI otomatis menjalankan
endpoint sinkron di thread pool sehingga server tetap bisa melayani banyak request.
"""

from collections.abc import Iterator

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings


def normalize_database_url(url: str) -> str:
    """Pastikan SQLAlchemy memakai driver psycopg 3."""
    for prefix in ("postgresql://", "postgres://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix) :]
    return url


def create_db_engine(settings: Settings) -> Engine:
    if settings.database_url is None:
        raise RuntimeError("DATABASE_URL belum diatur.")
    return create_engine(
        normalize_database_url(settings.database_url.get_secret_value()),
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_pool_size,
        pool_pre_ping=True,  # buang koneksi mati (penting untuk pooler cloud)
        pool_recycle=300,
        # Pooler Supabase (mode transaction) tidak mendukung prepared statement.
        connect_args={"prepare_threshold": None},
    )


class Database:
    """Membungkus engine + pabrik session supaya mudah diganti saat tes."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self.session_factory = sessionmaker(bind=engine, expire_on_commit=False)

    def session(self) -> Iterator[Session]:
        with self.session_factory() as session:
            yield session
