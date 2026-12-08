"""Matriks keamanan otomatis: SETIAP endpoint terdaftar diuji, termasuk endpoint baru di masa depan.

* Tanpa token -> 401 (kecuali endpoint publik yang memang disengaja).
* Token user dari organisasi lain -> 404 untuk semua endpoint /orgs/{org_id}/... (tidak membocorkan data).
"""

import uuid

from fastapi.testclient import TestClient

from tests.conftest import auth

PUBLIC = {"/health", "/health/ready", "/dev-files/{token}"}


def _routes(app):  # type: ignore[no-untyped-def]
    # Skema OpenAPI memuat semua endpoint dari semua router.
    for path, ops in app.openapi()["paths"].items():
        for method in ops:
            yield method.upper(), path


def _fill(path: str, org_id: uuid.UUID) -> str:
    out = path.replace("{org_id}", str(org_id))
    for name in ("document_id", "conversation_id", "collection_id", "user_id", "invitation_id"):
        out = out.replace("{" + name + "}", str(uuid.uuid4()))
    return out


def _call(api: TestClient, method: str, url: str, headers: dict[str, str] | None = None):  # type: ignore[no-untyped-def]
    kwargs: dict = {"headers": headers or {}}
    if method in {"POST", "PATCH", "PUT"}:
        kwargs["json"] = {}
    return api.request(method, url, **kwargs)


def test_route_inventory_is_known(db_app):  # type: ignore[no-untyped-def]
    """Gagal bila ada endpoint baru: pastikan endpoint itu ditinjau & tercakup tes ini."""
    paths = {path for _, path in _routes(db_app)}
    assert len(paths) >= 20
    assert all(
        p in PUBLIC or p.startswith(("/orgs/{org_id}", "/me", "/invitations")) for p in paths
    ), paths


def test_every_private_endpoint_requires_login(api, db_app, make_user):  # type: ignore[no-untyped-def]
    org = make_user("Ani").org_id
    checked = 0
    for method, path in _routes(db_app):
        if path in PUBLIC:
            continue
        res = _call(api, method, _fill(path, org))
        assert res.status_code == 401, (method, path, res.status_code)
        assert res.json()["error"]["code"] == "unauthenticated", res.json()
        checked += 1
    assert checked >= 20


def test_every_org_endpoint_hides_other_orgs(api, db_app, make_user):  # type: ignore[no-untyped-def]
    victim, attacker = make_user("Ani"), make_user("Budi")
    checked = 0
    for method, path in _routes(db_app):
        if "{org_id}" not in path:
            continue
        res = _call(api, method, _fill(path, victim.org_id), auth(attacker))
        # 404 (bukan 403/422): penyerang bahkan tidak tahu organisasinya ada.
        assert res.status_code == 404, (method, path, res.status_code, res.text)
        checked += 1
    assert checked >= 20


def test_security_headers(api):  # type: ignore[no-untyped-def]
    res = api.get("/health")
    assert res.headers["X-Content-Type-Options"] == "nosniff"
    assert res.headers["X-Frame-Options"] == "DENY"
    assert res.headers["Cache-Control"] == "no-store"
    assert "Strict-Transport-Security" not in res.headers  # hanya di https
    res = api.get("/health", headers={"X-Forwarded-Proto": "https"})
    assert res.headers["Strict-Transport-Security"].startswith("max-age=")


def test_malformed_ids_and_tokens_are_rejected_cleanly(api, make_user):  # type: ignore[no-untyped-def]
    user = make_user("Ani")
    assert api.get("/orgs/bukan-uuid/documents", headers=auth(user)).status_code == 422
    res = api.get(f"/orgs/{user.org_id}/documents/1%27%20or%201=1", headers=auth(user))
    assert res.status_code == 422
    res = api.get(f"/orgs/{user.org_id}/documents", headers={"Authorization": "Bearer x" * 5000})
    assert res.status_code == 401
    res = api.get(
        f"/orgs/{user.org_id}/documents", params={"q": "%' or 1=1 --"}, headers=auth(user)
    )
    assert res.status_code == 200 and res.json()["total"] == 0  # SQL injection tidak berpengaruh
