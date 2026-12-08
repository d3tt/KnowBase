"""Tes SupabaseStorage (HTTP tiruan, tanpa jaringan) dan worker latar belakang."""

import json
import time

import httpx
import pytest

from app.ai.fake import FakeEmbeddings
from app.core.config import Settings
from app.core.storage import LocalStorage, StorageError, SupabaseStorage
from app.modules.ingestion.worker import IngestionWorker
from tests.conftest import auth
from tests.test_rag_api import CUTI_PDF, upload

SETTINGS = Settings(
    _env_file=None,
    supabase_url="https://proj.supabase.co",
    supabase_secret_key="sb_secret_test",
)


def make_storage(handler):  # type: ignore[no-untyped-def]
    seen: list[httpx.Request] = []

    def record(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return handler(request)

    client = httpx.Client(
        transport=httpx.MockTransport(record), headers={"apikey": "sb_secret_test"}
    )
    return SupabaseStorage(SETTINGS, client=client), seen


def test_supabase_storage_requests() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.startswith("/storage/v1/object/sign/"):
            return httpx.Response(
                200, json={"signedURL": "/object/sign/documents/org/a.pdf?token=t"}
            )
        if request.method == "GET":
            return httpx.Response(200, content=b"%PDF-1.7")
        return httpx.Response(200, json={})

    storage, seen = make_storage(handler)
    storage.upload("org/1/doc/a.pdf", b"%PDF", "application/pdf")
    assert storage.download("org/1/doc/a.pdf") == b"%PDF-1.7"
    url = storage.signed_url("org/1/doc/a.pdf", 300, download_name="Kebijakan Cuti.pdf")
    storage.delete(["org/1/doc/a.pdf"])

    upload_req, get_req, sign_req, delete_req = seen
    assert upload_req.method == "POST"
    assert upload_req.url.path == "/storage/v1/object/documents/org/1/doc/a.pdf"
    assert upload_req.headers["x-upsert"] == "false"
    assert get_req.url.path == upload_req.url.path
    assert json.loads(sign_req.content) == {"expiresIn": 300}
    assert url == (
        "https://proj.supabase.co/storage/v1/object/sign/documents/org/a.pdf?token=t"
        "&download=Kebijakan%20Cuti.pdf"
    )
    assert delete_req.method == "DELETE"
    assert json.loads(delete_req.content) == {"prefixes": ["org/1/doc/a.pdf"]}


def test_supabase_storage_errors_do_not_leak_details() -> None:
    storage, _ = make_storage(lambda r: httpx.Response(500, text="internal secret"))
    for call in (
        lambda: storage.upload("a.pdf", b"x", "application/pdf"),
        lambda: storage.download("a.pdf"),
        lambda: storage.signed_url("a.pdf", 60),
        lambda: storage.delete(["a.pdf"]),
    ):
        with pytest.raises(StorageError) as info:
            call()
        assert "secret" not in str(info.value)


@pytest.mark.parametrize("bad", ["../etc/passwd", "/abs/path.pdf", "a/../../b.pdf", ""])
def test_storage_rejects_path_traversal(bad: str, tmp_path) -> None:  # type: ignore[no-untyped-def]
    storage, seen = make_storage(lambda r: httpx.Response(200))
    with pytest.raises(StorageError):
        storage.download(bad)
    assert seen == []
    local = LocalStorage(Settings(_env_file=None, local_storage_dir=str(tmp_path)), secret=b"s")
    with pytest.raises(StorageError):
        local.download(bad)


def test_background_worker_processes_uploads(api, make_user, database, settings):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    doc = upload(api, user, CUTI_PDF, "cuti.pdf")
    worker = IngestionWorker(
        database, LocalStorage(settings, secret=b"test-secret"), FakeEmbeddings(), settings
    )
    worker.start()
    try:
        worker.wake()
        deadline = time.monotonic() + 15
        status = "pending"
        while time.monotonic() < deadline and status != "ready":
            time.sleep(0.2)
            status = api.get(
                f"/orgs/{user.org_id}/documents/{doc['id']}", headers=auth(user)
            ).json()["status"]
        assert status == "ready"
    finally:
        worker.stop()
