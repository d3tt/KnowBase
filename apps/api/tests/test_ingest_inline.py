"""Mode ingestion inline (untuk Vercel/serverless): dokumen diproses sebagai background task."""

from fastapi.testclient import TestClient

from app.core.storage import LocalStorage
from app.main import create_app
from tests.conftest import auth
from tests.test_rag_api import CUTI_PDF, upload


def _inline_client(settings, database, verifier) -> TestClient:  # type: ignore[no-untyped-def]
    inline = settings.model_copy(update={"ingest_mode": "inline", "run_worker": True})
    application = create_app(
        inline,
        database=database,
        token_verifier=verifier,
        storage=LocalStorage(inline, secret=b"test-secret"),
    )
    return TestClient(application, raise_server_exceptions=False)


def test_upload_is_processed_after_response_in_inline_mode(  # type: ignore[no-untyped-def]
    settings, database, verifier, make_user, admin_conn
):
    with _inline_client(settings, database, verifier) as api:
        assert api.app.state.ingestion_worker is None  # type: ignore[attr-defined]
        user = make_user("Inline")
        doc = upload(api, user, CUTI_PDF, "cuti.pdf")
        # Respons dikirim dulu (status pending), lalu background task memprosesnya.
        assert doc["status"] == "pending"
        got = api.get(f"/orgs/{user.org_id}/documents/{doc['id']}", headers=auth(user)).json()
        assert got["status"] == "ready"


def test_listing_picks_up_documents_left_pending(  # type: ignore[no-untyped-def]
    settings, database, verifier, make_user, admin_conn, api
):
    user = make_user("Sisa")
    doc = upload(api, user, CUTI_PDF, "cuti.pdf")  # app biasa: tidak diproses
    with _inline_client(settings, database, verifier) as inline_api:
        listed = inline_api.get(f"/orgs/{user.org_id}/documents", headers=auth(user)).json()
        assert listed["items"][0]["status"] == "pending"
        got = inline_api.get(
            f"/orgs/{user.org_id}/documents/{doc['id']}", headers=auth(user)
        ).json()
        assert got["status"] == "ready"
