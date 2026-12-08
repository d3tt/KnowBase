"""Tes Fase 6: koleksi, edit/pindah dokumen, peran anggota, dan undangan."""

from typing import Any

from tests.conftest import add_member, auth
from tests.test_rag_api import CUTI_PDF, IT_PDF, ask, process_all, upload

# --- koleksi ------------------------------------------------------------------------------


def test_collection_crud_and_rules(api, make_user, admin_conn):  # type: ignore[no-untyped-def]
    owner, outsider, member = make_user("Ani"), make_user("Budi"), make_user("Citra")
    add_member(admin_conn, owner.org_id, member.id, "member")
    base = f"/orgs/{owner.org_id}/collections"

    res = api.post(
        base, headers=auth(owner), json={"name": "  Sumber   Daya Manusia ", "description": "HR"}
    )
    assert res.status_code == 201
    hr = res.json()
    assert hr["name"] == "Sumber Daya Manusia" and hr["document_count"] == 0

    assert (
        api.post(base, headers=auth(owner), json={"name": "Sumber Daya Manusia"}).status_code == 409
    )
    assert api.post(base, headers=auth(member), json={"name": "IT"}).status_code == 403
    assert api.post(base, headers=auth(outsider), json={"name": "IT"}).status_code == 404
    assert api.post(base, headers=auth(owner), json={"name": "   "}).status_code == 422

    res = api.patch(
        f"{base}/{hr['id']}", headers=auth(owner), json={"name": "HR", "description": None}
    )
    assert res.json()["name"] == "HR" and res.json()["description"] is None
    assert (
        api.patch(
            f"{base}/{owner.collection_id}", headers=auth(owner), json={"name": "HR"}
        ).status_code
        == 409
    )

    names = [c["name"] for c in api.get(base, headers=auth(member)).json()]
    assert sorted(names) == ["HR", "Umum"]

    assert api.delete(f"{base}/{hr['id']}", headers=auth(outsider)).status_code == 404
    assert api.delete(f"{base}/{hr['id']}", headers=auth(owner)).status_code == 204
    # koleksi terakhir tidak boleh dihapus
    res = api.delete(f"{base}/{owner.collection_id}", headers=auth(owner))
    assert res.status_code == 409 and res.json()["error"]["code"] == "last_collection"


def test_cannot_delete_collection_with_documents(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    base = f"/orgs/{user.org_id}/collections"
    other = api.post(base, headers=auth(user), json={"name": "IT"}).json()
    upload(api, user, IT_PDF, "it.pdf", collection_id=other["id"])
    res = api.delete(f"{base}/{other['id']}", headers=auth(user))
    assert res.status_code == 409 and res.json()["error"]["code"] == "collection_not_empty"


# --- edit & pindah dokumen ----------------------------------------------------------------


def test_rename_and_move_document_moves_chunks(api, make_user, database, settings, admin_conn):  # type: ignore[no-untyped-def]
    user, outsider, member = make_user("Ani"), make_user("Budi"), make_user("Citra")
    add_member(admin_conn, user.org_id, member.id, "member")
    it = api.post(
        f"/orgs/{user.org_id}/collections", headers=auth(user), json={"name": "IT"}
    ).json()
    doc = upload(api, user, CUTI_PDF, "cuti.pdf")
    process_all(database, settings)
    path = f"/orgs/{user.org_id}/documents/{doc['id']}"

    assert api.patch(path, headers=auth(member), json={"title": "x"}).status_code == 403
    assert (
        api.patch(
            path, headers=auth(user), json={"collection_id": str(outsider.collection_id)}
        ).status_code
        == 404
    )

    res = api.patch(
        path,
        headers=auth(user),
        json={"title": "  Kebijakan  Cuti 2026 ", "collection_id": it["id"]},
    )
    assert res.status_code == 200
    assert res.json()["title"] == "Kebijakan Cuti 2026"
    assert res.json()["collection_id"] == it["id"]

    moved = admin_conn.execute(
        "select distinct collection_id from document_chunks where document_id = %s", (doc["id"],)
    ).fetchall()
    assert [str(r[0]) for r in moved] == [it["id"]]
    search = api.post(
        f"/orgs/{user.org_id}/search",
        headers=auth(user),
        json={"query": "cuti tahunan", "collection_id": it["id"]},
    ).json()["hits"]
    assert search and search[0]["document_title"] == "Kebijakan Cuti 2026"


# --- anggota & peran ----------------------------------------------------------------------


def _members(api: Any, user: Any, org_id: Any = None) -> dict[str, str]:
    rows = api.get(f"/orgs/{org_id or user.org_id}/members", headers=auth(user)).json()
    return {r["user_id"]: r["role"] for r in rows}


def test_only_owner_changes_roles_and_last_owner_is_protected(api, make_user, admin_conn):  # type: ignore[no-untyped-def]
    owner, admin, member = make_user("Ani"), make_user("Budi"), make_user("Citra")
    add_member(admin_conn, owner.org_id, admin.id, "admin")
    add_member(admin_conn, owner.org_id, member.id, "member")
    base = f"/orgs/{owner.org_id}/members"

    assert (
        api.patch(f"{base}/{member.id}", headers=auth(admin), json={"role": "admin"}).status_code
        == 403
    )
    res = api.patch(f"{base}/{member.id}", headers=auth(owner), json={"role": "admin"})
    assert res.status_code == 200 and res.json()["role"] == "admin"
    assert (
        api.patch(f"{base}/{member.id}", headers=auth(owner), json={"role": "raja"}).status_code
        == 422
    )

    res = api.patch(f"{base}/{owner.id}", headers=auth(owner), json={"role": "member"})
    assert res.status_code == 409 and res.json()["error"]["code"] == "last_owner"
    # Setelah ada owner kedua, owner pertama boleh turun peran.
    api.patch(f"{base}/{admin.id}", headers=auth(owner), json={"role": "owner"})
    assert (
        api.patch(f"{base}/{owner.id}", headers=auth(owner), json={"role": "admin"}).status_code
        == 200
    )
    assert _members(api, admin, owner.org_id)[str(owner.id)] == "admin"


def test_member_removal_rules(api, make_user, admin_conn, database, settings):  # type: ignore[no-untyped-def]
    owner, admin, member, other = (
        make_user("Ani"),
        make_user("Budi"),
        make_user("Citra"),
        make_user("Dodi"),
    )
    add_member(admin_conn, owner.org_id, admin.id, "admin")
    add_member(admin_conn, owner.org_id, member.id, "member")
    add_member(admin_conn, owner.org_id, other.id, "member")
    base = f"/orgs/{owner.org_id}/members"

    assert api.delete(f"{base}/{admin.id}", headers=auth(member)).status_code == 403
    assert api.delete(f"{base}/{owner.id}", headers=auth(admin)).status_code == 403
    res = api.delete(f"{base}/{owner.id}", headers=auth(owner))  # owner terakhir keluar
    assert res.status_code == 409

    # Anggota keluar sendiri: percakapannya di org ini ikut dihapus.
    ask(api, member, "halo", org_id=owner.org_id)
    assert api.delete(f"{base}/{member.id}", headers=auth(member)).status_code == 204
    left = admin_conn.execute(
        "select count(*) from conversations where user_id = %s and organization_id = %s",
        (member.id, owner.org_id),
    ).fetchone()[0]
    assert left == 0
    assert api.get(f"/orgs/{owner.org_id}/documents", headers=auth(member)).status_code == 404

    assert api.delete(f"{base}/{other.id}", headers=auth(admin)).status_code == 204
    assert api.delete(f"{base}/{admin.id}", headers=auth(owner)).status_code == 204
    assert set(_members(api, owner)) == {str(owner.id)}


# --- undangan -----------------------------------------------------------------------------


def test_invitation_flow(api, make_user, admin_conn):  # type: ignore[no-untyped-def]
    owner, admin, invitee, stranger = (
        make_user("Ani"),
        make_user("Budi"),
        make_user("Eka"),
        make_user("Fajar"),
    )
    add_member(admin_conn, owner.org_id, admin.id, "admin")
    base = f"/orgs/{owner.org_id}/invitations"

    # Admin tidak boleh mengundang admin; boleh mengundang member.
    assert (
        api.post(
            base, headers=auth(admin), json={"email": invitee.email, "role": "admin"}
        ).status_code
        == 403
    )
    res = api.post(
        base, headers=auth(admin), json={"email": invitee.email.upper(), "role": "member"}
    )
    assert res.status_code == 201
    created = res.json()
    token = created["token"]
    assert created["email"] == invitee.email and len(token) >= 40

    # Token asli tidak pernah disimpan di database, hanya hash-nya.
    stored = admin_conn.execute("select token_hash from organization_invitations").fetchall()
    assert all(token not in row[0] for row in stored)

    listed = api.get(base, headers=auth(owner)).json()
    assert [i["email"] for i in listed] == [invitee.email]
    assert "token" not in listed[0]
    assert api.get(base, headers=auth(invitee)).status_code == 404  # bukan anggota

    preview = api.post("/invitations/preview", headers=auth(stranger), json={"token": token}).json()
    assert preview["status"] == "valid" and preview["email_matches"] is False
    res = api.post("/invitations/accept", headers=auth(stranger), json={"token": token})
    assert res.status_code == 403 and res.json()["error"]["code"] == "invitation_email_mismatch"

    preview = api.post("/invitations/preview", headers=auth(invitee), json={"token": token}).json()
    assert preview["email_matches"] is True and preview["organization_name"].startswith("Ani")
    res = api.post("/invitations/accept", headers=auth(invitee), json={"token": token})
    assert res.status_code == 200 and res.json()["organization_id"] == str(owner.org_id)
    assert _members(api, owner)[str(invitee.id)] == "member"
    me = api.get("/me", headers=auth(invitee)).json()
    assert {o["id"] for o in me["organizations"]} == {str(invitee.org_id), str(owner.org_id)}

    assert (
        api.post("/invitations/accept", headers=auth(invitee), json={"token": token}).status_code
        == 409
    )
    assert api.get(base, headers=auth(owner)).json() == []
    # sudah anggota -> tidak bisa diundang lagi
    assert api.post(base, headers=auth(owner), json={"email": invitee.email}).status_code == 409


def test_invitation_expiry_revoke_and_bad_tokens(api, make_user, admin_conn):  # type: ignore[no-untyped-def]
    owner, invitee = make_user("Ani"), make_user("Eka")
    base = f"/orgs/{owner.org_id}/invitations"
    first = api.post(
        base, headers=auth(owner), json={"email": invitee.email, "role": "admin"}
    ).json()
    # Mengundang ulang email yang sama mengganti undangan lama.
    second = api.post(base, headers=auth(owner), json={"email": invitee.email}).json()
    assert (
        api.post(
            "/invitations/preview", headers=auth(invitee), json={"token": first["token"]}
        ).status_code
        == 404
    )

    admin_conn.execute(
        "update organization_invitations set expires_at = now() - interval '1 minute' where id = %s",
        (second["id"],),
    )
    preview = api.post(
        "/invitations/preview", headers=auth(invitee), json={"token": second["token"]}
    )
    assert preview.json()["status"] == "expired"
    res = api.post("/invitations/accept", headers=auth(invitee), json={"token": second["token"]})
    assert res.status_code == 410

    assert api.delete(f"{base}/{second['id']}", headers=auth(owner)).status_code == 204
    assert api.delete(f"{base}/{second['id']}", headers=auth(owner)).status_code == 404
    assert (
        api.post("/invitations/accept", headers=auth(invitee), json={"token": "palsu"}).status_code
        == 404
    )
    assert api.post("/invitations/accept", json={"token": second["token"]}).status_code == 401
    assert api.post(base, headers=auth(owner), json={"email": "bukan-email"}).status_code == 422
