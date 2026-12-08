"""Fixture tes bersama.

Tes integrasi memakai Postgres + pgvector sungguhan (Docker lokal / service container di CI):

    docker run -d --name knowbase-db -e POSTGRES_PASSWORD=postgres -p 54322:5432 pgvector/pgvector:pg17

Database tes dibuat ulang setiap sesi pytest, migrasi dijalankan, lalu aplikasi terhubung
sebagai role `knowbase_api` (role yang sama dengan produksi) supaya hak akses ikut teruji.
"""

import os
import uuid
from collections.abc import Iterator
from dataclasses import dataclass

import psycopg
import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text

from app.core.auth import AuthenticatedUser, AuthError
from app.core.config import Settings
from app.core.errors import AppError
from app.core.storage import LocalStorage
from app.db import migrate
from app.db.session import Database
from app.main import create_app

ADMIN_URL = os.environ.get(
    "TEST_DATABASE_ADMIN_URL", "postgresql://postgres:postgres@localhost:54322/postgres"
)
TEST_DB = "knowbase_test"
# Role adalah objek tingkat cluster: pakai password lokal yang sama dengan database dev.
API_PASSWORD = os.environ.get("TEST_API_PASSWORD", "localdev")


def _url_for(db: str, user: str = "postgres", password: str = "postgres") -> str:
    base = psycopg.conninfo.conninfo_to_dict(ADMIN_URL)
    host, port = base.get("host", "localhost"), base.get("port", "5432")
    return f"postgresql+psycopg://{user}:{password}@{host}:{port}/{db}"


@pytest.fixture(scope="session")
def database() -> Iterator[Database]:
    try:
        with psycopg.connect(ADMIN_URL, autocommit=True, connect_timeout=3) as conn:
            conn.execute(f"drop database if exists {TEST_DB} with (force)")
            conn.execute(f"create database {TEST_DB}")
    except psycopg.OperationalError as exc:  # pragma: no cover - lingkungan tanpa database
        if os.environ.get("KNOWBASE_SKIP_DB_TESTS") == "1":
            pytest.skip("Database tes tidak tersedia (KNOWBASE_SKIP_DB_TESTS=1).")
        raise RuntimeError(
            "Database tes tidak tersedia. Jalankan Postgres+pgvector (lihat tests/conftest.py)."
        ) from exc

    admin_db_url = _url_for(TEST_DB)
    migrate.run(admin_db_url, shim=True)
    with psycopg.connect(admin_db_url.replace("+psycopg", ""), autocommit=True) as conn:
        conn.execute(f"alter role knowbase_api password '{API_PASSWORD}'")

    engine = create_engine(_url_for(TEST_DB, "knowbase_api", API_PASSWORD), pool_pre_ping=True)
    yield Database(engine)
    engine.dispose()


@pytest.fixture
def admin_conn(database: Database) -> Iterator[psycopg.Connection]:
    """Koneksi superuser ke database tes (untuk menyiapkan data & membersihkan)."""
    with psycopg.connect(_url_for(TEST_DB).replace("+psycopg", ""), autocommit=True) as conn:
        yield conn
        conn.execute("truncate auth.users cascade")
        conn.execute("truncate public.organizations cascade")


def add_member(conn: psycopg.Connection, org_id: uuid.UUID, user_id: uuid.UUID, role: str) -> None:
    conn.execute(
        "insert into organization_members (organization_id, user_id, role) values (%s, %s, %s)",
        (org_id, user_id, role),
    )


@dataclass
class TestUser:
    id: uuid.UUID
    email: str
    token: str
    org_id: uuid.UUID
    collection_id: uuid.UUID


class FakeVerifier:
    """Verifier token palsu: token -> user. Verifikasi JWT asli dites di test_auth.py."""

    def __init__(self) -> None:
        self.users: dict[str, AuthenticatedUser] = {}

    def verify(self, token: str) -> AuthenticatedUser:
        try:
            return self.users[token]
        except KeyError as exc:
            raise AuthError("Token tidak valid.") from exc


@pytest.fixture
def verifier() -> FakeVerifier:
    return FakeVerifier()


@pytest.fixture
def make_user(admin_conn: psycopg.Connection, verifier: FakeVerifier):  # type: ignore[no-untyped-def]
    """Buat user lewat auth.users (trigger membuat profil, organisasi & collection 'Umum')."""

    def _make(name: str = "Budi") -> TestUser:
        user_id = uuid.uuid4()
        email = f"{name.lower()}-{user_id.hex[:6]}@contoh.id"
        admin_conn.execute(
            "insert into auth.users (id, email, raw_user_meta_data) values (%s, %s, %s::jsonb)",
            (user_id, email, f'{{"full_name": "{name}"}}'),
        )
        row = admin_conn.execute(
            "select m.organization_id, c.id from organization_members m "
            "join collections c on c.organization_id = m.organization_id "
            "where m.user_id = %s",
            (user_id,),
        ).fetchone()
        assert row is not None
        token = f"token-{user_id.hex}"
        verifier.users[token] = AuthenticatedUser(id=user_id, email=email)
        return TestUser(user_id, email, token, row[0], row[1])

    return _make


@pytest.fixture
def settings(tmp_path) -> Settings:  # type: ignore[no-untyped-def]
    # _env_file=None: tes tidak membaca file .env milik developer.
    return Settings(
        _env_file=None,
        app_env="test",
        cors_origins=["http://localhost:3000"],
        storage_backend="local",
        local_storage_dir=str(tmp_path / "storage"),
        public_api_url="http://testserver",
        max_upload_mb=2,
        max_pdf_pages=50,
        ai_provider="fake",
        run_worker=False,
    )


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    """Aplikasi tanpa database (untuk tes yang tidak butuh DB)."""
    application = create_app(settings)
    _add_test_routes(application)
    return application


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    # raise_server_exceptions=False: tes melihat respons 500 seperti klien sungguhan.
    return TestClient(app, raise_server_exceptions=False)


@pytest.fixture
def db_app(settings: Settings, database: Database, verifier: FakeVerifier) -> FastAPI:
    return create_app(
        settings,
        database=database,
        token_verifier=verifier,
        storage=LocalStorage(settings, secret=b"test-secret"),
    )


@pytest.fixture
def api(db_app: FastAPI, admin_conn: psycopg.Connection) -> TestClient:
    """Klien untuk aplikasi lengkap dengan database tes."""
    return TestClient(db_app, raise_server_exceptions=False)


def auth(user: TestUser) -> dict[str, str]:
    return {"Authorization": f"Bearer {user.token}"}


def _add_test_routes(application: FastAPI) -> None:
    router = APIRouter(prefix="/_test")

    @router.get("/app-error")
    def app_error() -> None:
        raise AppError(404, "document_not_found", "Dokumen tidak ditemukan.")

    @router.get("/crash")
    def crash() -> None:
        raise RuntimeError("rahasia-internal-yang-tidak-boleh-bocor")

    @router.get("/items/{item_id}")
    def item(item_id: int) -> dict[str, int]:
        return {"item_id": item_id}

    application.include_router(router)


def db_scalar(conn: psycopg.Connection, sql: str, *params: object) -> object:
    row = conn.execute(sql, params).fetchone()  # type: ignore[arg-type]
    return row[0] if row else None


__all__ = ["TestUser", "add_member", "auth", "db_scalar", "text"]
