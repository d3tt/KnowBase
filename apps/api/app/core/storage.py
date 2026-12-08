"""Penyimpanan file dokumen.

Dua implementasi dengan antarmuka yang sama:
* `SupabaseStorage`  : produksi. Memanggil Supabase Storage API dengan secret key
  (hanya di backend).
* `LocalStorage`     : development & tes. File disimpan di disk, tautan unduh ditandatangani HMAC.
"""

import base64
import hashlib
import hmac
import json
import time
from pathlib import Path
from typing import Protocol
from urllib.parse import quote

import httpx

from app.core.config import Settings


class StorageError(Exception):
    pass


class StorageBackend(Protocol):
    def upload(self, path: str, data: bytes, content_type: str) -> None: ...
    def download(self, path: str) -> bytes: ...
    def delete(self, paths: list[str]) -> None: ...
    def signed_url(self, path: str, expires_in: int, download_name: str | None = None) -> str: ...


def _safe_path(path: str) -> str:
    if not path or path.startswith("/") or ".." in path.split("/"):
        raise StorageError("Path penyimpanan tidak valid.")
    return path


class SupabaseStorage:
    def __init__(self, settings: Settings, client: httpx.Client | None = None) -> None:
        if not settings.supabase_url or settings.supabase_secret_key is None:
            raise RuntimeError("SUPABASE_URL dan SUPABASE_SECRET_KEY wajib untuk Supabase Storage.")
        key = settings.supabase_secret_key.get_secret_value()
        self._base = f"{settings.supabase_url}/storage/v1"
        self._bucket = settings.storage_bucket
        self._http = client or httpx.Client(
            timeout=60.0, headers={"Authorization": f"Bearer {key}", "apikey": key}
        )

    def _object_url(self, path: str) -> str:
        return f"{self._base}/object/{self._bucket}/{quote(_safe_path(path))}"

    def upload(self, path: str, data: bytes, content_type: str) -> None:
        res = self._http.post(
            self._object_url(path),
            content=data,
            headers={"Content-Type": content_type, "x-upsert": "false"},
        )
        if res.status_code >= 300:
            raise StorageError(f"Upload gagal (HTTP {res.status_code}).")

    def download(self, path: str) -> bytes:
        res = self._http.get(self._object_url(path))
        if res.status_code != 200:
            raise StorageError(f"Unduh gagal (HTTP {res.status_code}).")
        return res.content

    def delete(self, paths: list[str]) -> None:
        if not paths:
            return
        res = self._http.request(
            "DELETE",
            f"{self._base}/object/{self._bucket}",
            json={"prefixes": [_safe_path(p) for p in paths]},
        )
        if res.status_code >= 300:
            raise StorageError(f"Hapus file gagal (HTTP {res.status_code}).")

    def signed_url(self, path: str, expires_in: int, download_name: str | None = None) -> str:
        res = self._http.post(
            f"{self._base}/object/sign/{self._bucket}/{quote(_safe_path(path))}",
            json={"expiresIn": expires_in},
        )
        if res.status_code != 200:
            raise StorageError(f"Gagal membuat tautan (HTTP {res.status_code}).")
        signed = res.json().get("signedURL") or res.json().get("signedUrl")
        if not signed:
            raise StorageError("Respons tautan tidak valid.")
        url = f"{self._base}{signed}"
        if download_name:
            url += f"&download={quote(download_name)}"
        return url


class LocalStorage:
    """Untuk development/tes. JANGAN dipakai di produksi (dicegah oleh Settings)."""

    def __init__(self, settings: Settings, secret: bytes) -> None:
        self._root = Path(settings.local_storage_dir).resolve()
        self._root.mkdir(parents=True, exist_ok=True)
        self._public_api_url = settings.public_api_url.rstrip("/")
        self._secret = secret

    def _file(self, path: str) -> Path:
        target = (self._root / _safe_path(path)).resolve()
        if self._root not in target.parents:
            raise StorageError("Path penyimpanan tidak valid.")
        return target

    def upload(self, path: str, data: bytes, content_type: str) -> None:
        target = self._file(path)
        if target.exists():
            raise StorageError("File sudah ada.")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def download(self, path: str) -> bytes:
        target = self._file(path)
        if not target.exists():
            raise StorageError("File tidak ditemukan.")
        return target.read_bytes()

    def delete(self, paths: list[str]) -> None:
        for path in paths:
            self._file(path).unlink(missing_ok=True)

    def _sign(self, payload: bytes) -> str:
        return hmac.new(self._secret, payload, hashlib.sha256).hexdigest()

    def signed_url(self, path: str, expires_in: int, download_name: str | None = None) -> str:
        payload = json.dumps({"p": _safe_path(path), "e": int(time.time()) + expires_in}).encode()
        token = base64.urlsafe_b64encode(payload).decode().rstrip("=")
        return f"{self._public_api_url}/dev-files/{token}.{self._sign(payload)}"

    def resolve_token(self, token: str) -> Path:
        try:
            encoded, signature = token.rsplit(".", 1)
            payload = base64.urlsafe_b64decode(encoded + "=" * (-len(encoded) % 4))
        except ValueError as exc:
            raise StorageError("Tautan tidak valid.") from exc
        if not hmac.compare_digest(self._sign(payload), signature):
            raise StorageError("Tautan tidak valid.")
        data = json.loads(payload)
        if int(data["e"]) < time.time():
            raise StorageError("Tautan sudah kedaluwarsa.")
        return self._file(str(data["p"]))
