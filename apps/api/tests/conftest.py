import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.errors import AppError
from app.main import create_app


@pytest.fixture
def settings() -> Settings:
    # _env_file=None: tes tidak membaca file .env milik developer.
    return Settings(_env_file=None, app_env="test", cors_origins=["http://localhost:3000"])


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    application = create_app(settings)

    # Route khusus tes untuk memicu berbagai jenis error.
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
    return application


@pytest.fixture
def client(app: FastAPI) -> TestClient:
    # raise_server_exceptions=False: tes melihat respons 500 seperti klien sungguhan.
    return TestClient(app, raise_server_exceptions=False)
