"""Penyaji file untuk LocalStorage (hanya development/tes, tidak aktif di produksi)."""

from fastapi import APIRouter, Request
from fastapi.responses import FileResponse

from app.core.errors import AppError
from app.core.storage import LocalStorage, StorageError

router = APIRouter(include_in_schema=False)


@router.get("/dev-files/{token}")
def dev_file(token: str, request: Request) -> FileResponse:
    storage = request.app.state.storage
    if not isinstance(storage, LocalStorage):
        raise AppError(404, "not_found", "Not Found")
    try:
        path = storage.resolve_token(token)
    except StorageError as exc:
        raise AppError(403, "invalid_link", str(exc)) from exc
    if not path.exists():
        raise AppError(404, "not_found", "File tidak ditemukan.")
    return FileResponse(path, media_type="application/pdf")
