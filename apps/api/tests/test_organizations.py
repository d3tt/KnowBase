import psycopg
from fastapi.testclient import TestClient

from tests.conftest import auth


def test_signup_trigger_creates_profile_org_and_default_collection(api, make_user, admin_conn):  # type: ignore[no-untyped-def]
    user = make_user("Siti")
    res = api.get("/me", headers=auth(user))
    assert res.status_code == 200
    body = res.json()
    assert body["user"]["full_name"] == "Siti"
    assert body["user"]["email"] == user.email
    assert len(body["organizations"]) == 1
    org = body["organizations"][0]
    assert org["role"] == "owner"
    assert org["name"] == "Siti Workspace"
    count = admin_conn.execute(
        "select count(*) from collections where organization_id = %s", (user.org_id,)
    ).fetchone()
    assert count == (1,)


def test_me_requires_login(api: TestClient) -> None:
    res = api.get("/me")
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "unauthenticated"


def test_invalid_token_rejected(api: TestClient) -> None:
    res = api.get("/me", headers={"Authorization": "Bearer palsu"})
    assert res.status_code == 401
    assert res.json()["error"]["code"] == "invalid_token"


def test_member_can_read_own_org(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    res = api.get(f"/orgs/{user.org_id}", headers=auth(user))
    assert res.status_code == 200
    assert res.json()["role"] == "owner"


def test_user_cannot_access_other_org(api, make_user):  # type: ignore[no-untyped-def]
    alice, bob = make_user("Alice"), make_user("Bob")
    for path in (f"/orgs/{bob.org_id}", f"/orgs/{bob.org_id}/members"):
        res = api.get(path, headers=auth(alice))
        assert res.status_code == 404, path
        assert res.json()["error"]["code"] == "organization_not_found"
    res = api.patch(f"/orgs/{bob.org_id}", json={"name": "Dibajak"}, headers=auth(alice))
    assert res.status_code == 404


def test_non_admin_member_cannot_rename_org(api, make_user, admin_conn):  # type: ignore[no-untyped-def]
    owner, member = make_user("Owner"), make_user("Member")
    admin_conn.execute(
        "insert into organization_members (organization_id, user_id, role) values (%s, %s, 'member')",
        (owner.org_id, member.id),
    )
    assert api.get(f"/orgs/{owner.org_id}", headers=auth(member)).json()["role"] == "member"
    res = api.patch(f"/orgs/{owner.org_id}", json={"name": "Baru"}, headers=auth(member))
    assert res.status_code == 403
    res = api.patch(f"/orgs/{owner.org_id}", json={"name": "Baru"}, headers=auth(owner))
    assert res.status_code == 200
    assert res.json()["name"] == "Baru"
    members = api.get(f"/orgs/{owner.org_id}/members", headers=auth(member)).json()
    assert {m["role"] for m in members} == {"owner", "member"}


def test_rename_validation(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    res = api.patch(f"/orgs/{user.org_id}", json={"name": ""}, headers=auth(user))
    assert res.status_code == 422


def test_invalid_org_id_is_validation_error(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user()
    assert api.get("/orgs/bukan-uuid", headers=auth(user)).status_code == 422


def test_readiness_reports_database_ok(api: TestClient) -> None:
    assert api.get("/health/ready").json() == {"status": "ok", "database": "ok"}


def test_frontend_roles_cannot_read_tables_directly(
    admin_conn: psycopg.Connection, make_user
) -> None:  # type: ignore[no-untyped-def]
    """Walau anon/publishable key bocor, tabel aplikasi tidak bisa dibaca langsung."""
    make_user()
    for role in ("anon", "authenticated"):
        for table in ("organizations", "documents", "document_chunks", "messages"):
            try:
                with admin_conn.transaction():
                    admin_conn.execute(f"set local role {role}")
                    admin_conn.execute(f"select count(*) from public.{table}")
                raise AssertionError(f"{role} seharusnya tidak bisa membaca {table}")
            except psycopg.errors.InsufficientPrivilege:
                pass


def test_authenticated_can_only_see_own_profile(admin_conn, make_user):  # type: ignore[no-untyped-def]
    alice, bob = make_user("Alice"), make_user("Bob")
    with admin_conn.transaction():
        admin_conn.execute("set local role authenticated")
        admin_conn.execute("select set_config('request.jwt.claim.sub', %s, true)", (str(alice.id),))
        rows = admin_conn.execute("select id from public.profiles").fetchall()
    assert [r[0] for r in rows] == [alice.id]
    assert bob.id not in [r[0] for r in rows]


def test_api_role_cannot_read_auth_schema(database) -> None:  # type: ignore[no-untyped-def]
    from sqlalchemy import text
    from sqlalchemy.exc import ProgrammingError

    with database.engine.connect() as conn:
        try:
            conn.execute(text("select * from auth.users"))
            raise AssertionError("knowbase_api seharusnya tidak bisa membaca auth.users")
        except ProgrammingError as exc:
            assert "permission denied" in str(exc)
