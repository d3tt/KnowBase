"""Tes integrasi Fase 4: pemrosesan dokumen, pencarian vektor, dan chat RAG (penyedia AI palsu)."""

import json
import uuid
from typing import Any

from fastapi.testclient import TestClient

from app.ai.fake import FakeEmbeddings
from app.ai.providers import AIProviderError
from app.core.config import Settings
from app.core.storage import LocalStorage
from app.db.session import Database
from app.main import create_app
from app.modules.ingestion.pipeline import count_chunks, process_next
from tests.conftest import add_member, auth
from tests.pdfs import make_pdf

CUTI_PDF = make_pdf(
    [
        "Kebijakan Cuti Karyawan\nBab 1. Ketentuan umum cuti karyawan.",
        "Cuti Tahunan\nKaryawan tetap berhak atas cuti tahunan sebanyak 14 hari kerja per tahun.\n"
        "Karyawan kontrak berhak atas cuti tahunan sebanyak 12 hari kerja per tahun.",
        "Cuti Sakit\nCuti sakit lebih dari dua hari wajib disertai surat keterangan dokter.",
    ]
)
IT_PDF = make_pdf(
    ["Panduan IT\nPassword laptop wajib diganti setiap 90 hari dan minimal 12 karakter."]
)


def upload(api: TestClient, user: Any, data: bytes, name: str, **form: Any) -> dict[str, Any]:
    res = api.post(
        f"/orgs/{user.org_id}/documents",
        headers=auth(user),
        files={"file": (name, data, "application/pdf")},
        data=form,
    )
    assert res.status_code == 201, res.text
    return res.json()  # type: ignore[no-any-return]


def process_all(database: Database, settings: Settings, embeddings: Any = None) -> list[str]:
    storage = LocalStorage(settings, secret=b"test-secret")
    statuses = []
    with database.session_factory() as db:
        while (
            result := process_next(
                db, storage=storage, embeddings=embeddings or FakeEmbeddings(), settings=settings
            )
        ) is not None:
            statuses.append(result.status)
    return statuses


def sse(res: Any) -> list[tuple[str, dict[str, Any]]]:
    events = []
    for block in res.text.strip().split("\n\n"):
        lines = dict(line.split(": ", 1) for line in block.splitlines())
        events.append((lines["event"], json.loads(lines["data"])))
    return events


def ask(
    api: TestClient, user: Any, question: str, org_id: Any = None, **extra: Any
) -> list[tuple[str, dict[str, Any]]]:
    res = api.post(
        f"/orgs/{org_id or user.org_id}/chat",
        headers=auth(user),
        json={"question": question, **extra},
    )
    assert res.status_code == 200, res.text
    assert res.headers["content-type"].startswith("text/event-stream")
    return sse(res)


def final(events: list[tuple[str, dict[str, Any]]]) -> dict[str, Any]:
    kind, data = events[-1]
    assert kind == "done", events
    return data["message"]  # type: ignore[no-any-return]


# --- ingestion ----------------------------------------------------------------------------


def test_upload_is_processed_into_page_bounded_chunks(api, make_user, database, settings):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    doc = upload(api, user, CUTI_PDF, "cuti.pdf")
    assert doc["status"] == "pending"
    assert process_all(database, settings) == ["ready"]

    got = api.get(f"/orgs/{user.org_id}/documents/{doc['id']}", headers=auth(user)).json()
    assert got["status"] == "ready" and got["page_count"] == 3
    with database.session_factory() as db:
        assert count_chunks(db, uuid.UUID(doc["id"])) == 3  # halaman pendek -> 1 chunk/halaman


def test_pdf_without_text_fails_with_clear_message(api, make_user, database, settings):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    doc = upload(api, user, make_pdf(["", ""]), "scan.pdf")
    assert process_all(database, settings) == ["failed"]
    got = api.get(f"/orgs/{user.org_id}/documents/{doc['id']}", headers=auth(user)).json()
    assert got["status"] == "failed"
    assert "OCR" in got["error_message"]


class FlakyEmbeddings(FakeEmbeddings):
    def embed(self, texts: list[str]) -> list[list[float]]:
        raise AIProviderError("rate limit", retryable=True)


def test_temporary_ai_errors_are_retried_then_marked_failed(api, make_user, database, settings):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    doc = upload(api, user, CUTI_PDF, "cuti.pdf")
    # Percobaan 1 & 2 -> kembali ke antrian; percobaan 3 (batas) -> gagal.
    assert process_all(database, settings, FlakyEmbeddings())[:1] == ["pending"]
    got = api.get(f"/orgs/{user.org_id}/documents/{doc['id']}", headers=auth(user)).json()
    assert got["status"] == "failed"
    # Proses ulang lalu berhasil dengan penyedia normal.
    api.post(f"/orgs/{user.org_id}/documents/{doc['id']}/reprocess", headers=auth(user))
    assert process_all(database, settings) == ["ready"]


# --- pencarian & isolasi -------------------------------------------------------------------


def test_search_only_returns_own_org_chunks(api, make_user, database, settings):  # type: ignore[no-untyped-def]
    a, b = make_user("Ani"), make_user("Budi")
    upload(api, a, CUTI_PDF, "cuti.pdf")
    upload(api, b, make_pdf(["Rahasia org B: cuti tahunan karyawan tetap 30 hari kerja."]), "b.pdf")
    process_all(database, settings)

    res = api.post(
        f"/orgs/{a.org_id}/search", headers=auth(a), json={"query": "cuti tahunan karyawan tetap"}
    )
    assert res.status_code == 200
    hits = res.json()["hits"]
    assert hits and all("Rahasia org B" not in h["content"] for h in hits)
    assert hits[0]["page_number"] == 2
    assert hits == sorted(hits, key=lambda h: h["similarity"], reverse=True)

    # org lain tidak bisa mencari di org A
    assert (
        api.post(f"/orgs/{a.org_id}/search", headers=auth(b), json={"query": "cuti"}).status_code
        == 404
    )


def test_pending_documents_are_not_searchable(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    upload(api, user, CUTI_PDF, "cuti.pdf")  # belum diproses
    events = ask(api, user, "Berapa cuti tahunan karyawan tetap?")
    assert final(events)["outcome"] == "no_sources"


def test_collection_filter(api, make_user, database, settings, admin_conn):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    other = admin_conn.execute(
        "insert into collections (organization_id, name) values (%s, 'IT') returning id",
        (user.org_id,),
    ).fetchone()[0]
    upload(api, user, CUTI_PDF, "cuti.pdf")
    upload(api, user, IT_PDF, "it.pdf", collection_id=str(other))
    process_all(database, settings)
    res = api.post(
        f"/orgs/{user.org_id}/search",
        headers=auth(user),
        json={"query": "password laptop cuti", "collection_id": str(other)},
    )
    assert {h["document_title"] for h in res.json()["hits"]} == {"it"}


# --- chat ---------------------------------------------------------------------------------


def test_chat_streams_grounded_answer_with_valid_citation(api, make_user, database, settings):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    doc = upload(api, user, CUTI_PDF, "Kebijakan Cuti.pdf")
    process_all(database, settings)

    events = ask(api, user, "Berapa hari cuti tahunan untuk karyawan tetap?")
    kinds = [k for k, _ in events]
    assert kinds[0] == "meta" and "delta" in kinds and kinds[-1] == "done"
    message = final(events)
    assert "14 hari" in message["content"]
    assert message["outcome"] == "answered"
    [citation] = message["citations"]
    assert citation["document_id"] == doc["id"]
    assert citation["page_number"] == 2
    assert citation["document_title"] == "Kebijakan Cuti"
    assert "14 hari" in citation["snippet"]
    assert f"[{citation['source_number']}]" in message["content"]

    # Percakapan tersimpan beserta sitasinya.
    conv_id = events[0][1]["conversation_id"]
    convs = api.get(f"/orgs/{user.org_id}/conversations", headers=auth(user)).json()["items"]
    assert [c["id"] for c in convs] == [conv_id]
    assert convs[0]["title"].startswith("Berapa hari cuti")
    detail = api.get(f"/orgs/{user.org_id}/conversations/{conv_id}", headers=auth(user)).json()
    assert [m["role"] for m in detail["messages"]] == ["user", "assistant"]
    assert detail["messages"][1]["citations"][0]["page_number"] == 2


def test_follow_up_question_uses_conversation_context(api, make_user, database, settings):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    upload(api, user, CUTI_PDF, "cuti.pdf")
    process_all(database, settings)
    first = ask(api, user, "Berapa hari cuti tahunan karyawan tetap?")
    conv_id = first[0][1]["conversation_id"]
    follow = ask(api, user, "Kalau karyawan kontrak?", conversation_id=conv_id)
    assert follow[0][1]["conversation_id"] == conv_id
    assert final(follow)["outcome"] == "answered"
    detail = api.get(f"/orgs/{user.org_id}/conversations/{conv_id}", headers=auth(user)).json()
    assert len(detail["messages"]) == 4


def test_unrelated_question_gets_insufficient_answer_without_citations(
    api, make_user, database, settings
):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    upload(api, user, CUTI_PDF, "cuti.pdf")
    process_all(database, settings)
    message = final(ask(api, user, "Siapa pemenang piala dunia sepak bola 1998?"))
    assert message["outcome"] in {"no_sources", "insufficient"}
    assert message["citations"] == []
    assert "tidak memuat informasi yang cukup" in message["content"]


def test_conversations_are_private_to_their_owner(api, make_user, admin_conn, database, settings):  # type: ignore[no-untyped-def]
    owner, outsider = make_user("Ani"), make_user("Budi")
    colleague = make_user("Citra")
    add_member(admin_conn, owner.org_id, colleague.id, "member")
    upload(api, owner, CUTI_PDF, "cuti.pdf")
    process_all(database, settings)
    conv_id = ask(api, owner, "Berapa hari cuti tahunan karyawan tetap?")[0][1]["conversation_id"]

    path = f"/orgs/{owner.org_id}/conversations/{conv_id}"
    assert api.get(path, headers=auth(colleague)).status_code == 404  # anggota lain
    assert api.get(path, headers=auth(outsider)).status_code == 404  # org lain
    res = api.post(
        f"/orgs/{owner.org_id}/chat",
        headers=auth(colleague),
        json={"question": "lanjut", "conversation_id": conv_id},
    )
    assert res.status_code == 404
    # Rekan satu org tetap bisa bertanya di percakapannya sendiri.
    mine = ask(api, colleague, "Berapa hari cuti tahunan karyawan tetap?", org_id=owner.org_id)
    assert final(mine)["citations"]


def test_rename_and_delete_conversation(api, make_user, database, settings):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    conv_id = ask(api, user, "Halo?")[0][1]["conversation_id"]
    path = f"/orgs/{user.org_id}/conversations/{conv_id}"
    assert (
        api.patch(path, headers=auth(user), json={"title": "  Judul  baru "}).json()["title"]
        == "Judul baru"
    )
    assert api.delete(path, headers=auth(user)).status_code == 204
    assert api.get(path, headers=auth(user)).status_code == 404


def test_deleting_document_keeps_old_answers_readable(api, make_user, database, settings):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    doc = upload(api, user, CUTI_PDF, "cuti.pdf")
    process_all(database, settings)
    conv_id = ask(api, user, "Berapa hari cuti tahunan karyawan tetap?")[0][1]["conversation_id"]
    assert (
        api.delete(f"/orgs/{user.org_id}/documents/{doc['id']}", headers=auth(user)).status_code
        == 204
    )
    detail = api.get(f"/orgs/{user.org_id}/conversations/{conv_id}", headers=auth(user)).json()
    citation = detail["messages"][1]["citations"][0]
    assert citation["document_id"] is None and citation["page_number"] == 2


def test_question_validation(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    url = f"/orgs/{user.org_id}/chat"
    assert api.post(url, headers=auth(user), json={"question": "   "}).status_code == 422
    assert api.post(url, headers=auth(user), json={"question": "x" * 2001}).status_code == 422
    assert api.post(url, json={"question": "halo"}).status_code == 401
    foreign = {"question": "halo", "collection_id": str(uuid.uuid4())}
    assert api.post(url, headers=auth(user), json=foreign).status_code == 404


def test_chat_rate_limit(settings, database, verifier, make_user, admin_conn):  # type: ignore[no-untyped-def]
    limited = settings.model_copy(update={"chat_rate_limit_per_minute": 2})
    client = TestClient(create_app(limited, database=database, token_verifier=verifier))
    user = make_user("Ani")
    for _ in range(2):
        assert (
            client.post(
                f"/orgs/{user.org_id}/chat", headers=auth(user), json={"question": "a"}
            ).status_code
            == 200
        )
    res = client.post(f"/orgs/{user.org_id}/chat", headers=auth(user), json={"question": "a"})
    assert res.status_code == 429
    assert res.json()["error"]["code"] == "rate_limited"


def test_chat_returns_503_when_ai_not_configured(
    settings, database, verifier, make_user, admin_conn
):  # type: ignore[no-untyped-def]
    no_ai = settings.model_copy(update={"ai_provider": "openai", "openai_api_key": None})
    client = TestClient(create_app(no_ai, database=database, token_verifier=verifier))
    user = make_user("Ani")
    res = client.post(f"/orgs/{user.org_id}/chat", headers=auth(user), json={"question": "halo"})
    assert res.status_code == 503
    assert res.json()["error"]["code"] == "ai_unavailable"


class BrokenChat:
    model = "broken"

    def stream(self, *, instructions: str, prompt: str):  # type: ignore[no-untyped-def]
        raise AIProviderError("down", retryable=True)


def test_ai_failure_is_reported_as_error_event(settings, database, verifier, make_user, admin_conn):  # type: ignore[no-untyped-def]
    client = TestClient(
        create_app(
            settings,
            database=database,
            token_verifier=verifier,
            storage=LocalStorage(settings, secret=b"test-secret"),
            ai=(FakeEmbeddings(), BrokenChat()),
        )
    )
    user = make_user("Ani")
    upload(client, user, CUTI_PDF, "cuti.pdf")
    process_all(database, settings)
    events = ask(client, user, "Berapa hari cuti tahunan karyawan tetap?")
    assert events[-1][0] == "error"
    assert events[-1][1]["code"] == "ai_error"
    conv_id = events[0][1]["conversation_id"]
    detail = client.get(f"/orgs/{user.org_id}/conversations/{conv_id}", headers=auth(user)).json()
    assert detail["messages"][1]["status"] == "error"
