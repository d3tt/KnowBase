import uuid

from fastapi.testclient import TestClient

from tests.conftest import add_member, auth
from tests.pdfs import make_pdf

PDF = make_pdf(["Kebijakan Cuti\nKaryawan berhak atas 12 hari cuti tahunan."])


def upload(api: TestClient, user, data: bytes = PDF, name: str = "Kebijakan_Cuti.pdf", **form):  # type: ignore[no-untyped-def]
    return api.post(
        f"/orgs/{user.org_id}/documents",
        headers=auth(user),
        files={"file": (name, data, "application/pdf")},
        data=form,
    )


def test_upload_lists_and_gets_document(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    res = upload(api, user)
    assert res.status_code == 201, res.text
    doc = res.json()
    assert doc["title"] == "Kebijakan Cuti"
    assert doc["status"] == "pending"
    assert doc["page_count"] == 1
    assert doc["collection_name"] == "Umum"
    assert doc["uploaded_by_name"] == "Budi"

    listing = api.get(f"/orgs/{user.org_id}/documents", headers=auth(user)).json()
    assert listing["total"] == 1
    assert listing["items"][0]["id"] == doc["id"]
    detail = api.get(f"/orgs/{user.org_id}/documents/{doc['id']}", headers=auth(user))
    assert detail.status_code == 200


def test_custom_title_and_search(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    upload(api, user, title="SOP IT")
    upload(api, user, data=make_pdf(["lain"]), name="handbook.pdf")
    res = api.get(f"/orgs/{user.org_id}/documents?q=sop", headers=auth(user)).json()
    assert [d["title"] for d in res["items"]] == ["SOP IT"]
    res = api.get(f"/orgs/{user.org_id}/documents?q=%25", headers=auth(user)).json()
    assert res["total"] == 0  # karakter wildcard di-escape


def test_rejects_non_pdf_content_even_with_pdf_extension(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    res = upload(api, user, data=b"MZ\x90\x00 bukan pdf", name="virus.pdf")
    assert res.status_code == 415
    assert res.json()["error"]["code"] == "invalid_pdf"


def test_rejects_wrong_extension(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    res = upload(api, user, name="catatan.docx")
    assert res.status_code == 415
    assert res.json()["error"]["code"] == "unsupported_file_type"


def test_rejects_too_large_file(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    big = PDF + b"%" + b"0" * (2 * 1024 * 1024)
    res = upload(api, user, data=big)
    assert res.status_code == 413
    assert res.json()["error"]["code"] == "file_too_large"


def test_rejects_corrupt_and_encrypted_pdf(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    res = upload(api, user, data=b"%PDF-1.7\n rusak total")
    assert res.status_code == 415
    res = upload(api, user, data=make_pdf(["rahasia"], password="abc123"), name="kunci.pdf")
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "encrypted_pdf"


def test_rejects_too_many_pages(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    res = upload(api, user, data=make_pdf(["x"] * 51), name="tebal.pdf")
    assert res.status_code == 422
    assert res.json()["error"]["code"] == "too_many_pages"


def test_rejects_empty_file(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    assert upload(api, user, data=b"").status_code == 400


def test_duplicate_upload_is_conflict(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    assert upload(api, user).status_code == 201
    res = upload(api, user, name="salinan.pdf")
    assert res.status_code == 409
    assert res.json()["error"]["code"] == "duplicate_document"


def test_same_file_allowed_in_different_orgs(api, make_user):  # type: ignore[no-untyped-def]
    assert upload(api, make_user("A")).status_code == 201
    assert upload(api, make_user("B")).status_code == 201


def test_member_can_read_but_not_upload_or_delete(api, make_user, admin_conn):  # type: ignore[no-untyped-def]
    owner, member = make_user("Owner"), make_user("Member")
    add_member(admin_conn, owner.org_id, member.id, "member")
    doc = upload(api, owner).json()
    member_view = api.get(f"/orgs/{owner.org_id}/documents", headers=auth(member)).json()
    assert member_view["total"] == 1
    member.org_id = owner.org_id
    assert upload(api, member, data=make_pdf(["x"])).status_code == 403
    res = api.delete(f"/orgs/{owner.org_id}/documents/{doc['id']}", headers=auth(member))
    assert res.status_code == 403


def test_cross_org_access_is_blocked(api, make_user):  # type: ignore[no-untyped-def]
    alice, bob = make_user("Alice"), make_user("Bob")
    doc = upload(api, bob).json()
    # Alice memakai org-nya sendiri tetapi ID dokumen milik Bob -> tidak ditemukan.
    for method, path in [
        ("get", f"/orgs/{alice.org_id}/documents/{doc['id']}"),
        ("get", f"/orgs/{alice.org_id}/documents/{doc['id']}/url"),
        ("delete", f"/orgs/{alice.org_id}/documents/{doc['id']}"),
        ("post", f"/orgs/{alice.org_id}/documents/{doc['id']}/reprocess"),
    ]:
        res = api.request(method, path, headers=auth(alice))
        assert res.status_code == 404, (method, path, res.text)
    # Alice memakai org Bob -> bukan anggota.
    assert api.get(f"/orgs/{bob.org_id}/documents", headers=auth(alice)).status_code == 404
    assert api.get(f"/orgs/{alice.org_id}/documents", headers=auth(alice)).json()["total"] == 0


def test_upload_into_other_orgs_collection_is_rejected(api, make_user):  # type: ignore[no-untyped-def]
    alice, bob = make_user("Alice"), make_user("Bob")
    res = upload(api, alice, collection_id=str(bob.collection_id))
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "collection_not_found"


def test_signed_url_downloads_file_and_expires_securely(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    doc = upload(api, user).json()
    res = api.get(f"/orgs/{user.org_id}/documents/{doc['id']}/url", headers=auth(user))
    assert res.status_code == 200
    url = res.json()["url"]
    file_res = api.get(url.replace("http://testserver", ""))
    assert file_res.status_code == 200
    assert file_res.content == PDF
    tampered = url[:-4] + ("0000" if not url.endswith("0000") else "1111")
    assert api.get(tampered.replace("http://testserver", "")).status_code == 403


def test_delete_removes_row_and_file(api, make_user, settings):  # type: ignore[no-untyped-def]
    import pathlib

    user = make_user()
    doc = upload(api, user).json()
    stored = list(pathlib.Path(settings.local_storage_dir).rglob("*.pdf"))
    assert len(stored) == 1
    res = api.delete(f"/orgs/{user.org_id}/documents/{doc['id']}", headers=auth(user))
    assert res.status_code == 204
    assert (
        api.get(f"/orgs/{user.org_id}/documents/{doc['id']}", headers=auth(user)).status_code == 404
    )
    assert list(pathlib.Path(settings.local_storage_dir).rglob("*.pdf")) == []
    # Setelah dihapus, file yang sama boleh diunggah lagi.
    assert upload(api, user).status_code == 201


def test_reprocess_requires_finished_state(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    doc = upload(api, user).json()
    res = api.post(f"/orgs/{user.org_id}/documents/{doc['id']}/reprocess", headers=auth(user))
    assert res.status_code == 409


def test_collections_list_counts_documents(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    upload(api, user)
    cols = api.get(f"/orgs/{user.org_id}/collections", headers=auth(user)).json()
    assert cols == [
        {
            "id": str(user.collection_id),
            "name": "Umum",
            "description": "Collection bawaan untuk dokumen organisasi.",
            "document_count": 1,
            "created_at": cols[0]["created_at"],
        }
    ]


def test_unknown_document_id(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    res = api.get(f"/orgs/{user.org_id}/documents/{uuid.uuid4()}", headers=auth(user))
    assert res.status_code == 404
