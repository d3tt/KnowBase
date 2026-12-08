from fastapi.testclient import TestClient


def test_unknown_route_returns_standard_404(client: TestClient) -> None:
    res = client.get("/tidak-ada")
    assert res.status_code == 404
    body = res.json()["error"]
    assert body["code"] == "not_found"
    assert body["request_id"] == res.headers["X-Request-ID"]


def test_app_error_uses_its_code_and_message(client: TestClient) -> None:
    res = client.get("/_test/app-error")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "document_not_found"
    assert res.json()["error"]["message"] == "Dokumen tidak ditemukan."


def test_validation_error_does_not_echo_input(client: TestClient) -> None:
    res = client.get("/_test/items/bukan-angka")
    assert res.status_code == 422
    body = res.json()["error"]
    assert body["code"] == "validation_error"
    assert body["details"][0]["loc"] == ["path", "item_id"]
    assert "bukan-angka" not in res.text


def test_unhandled_error_hides_internal_details(client: TestClient) -> None:
    res = client.get("/_test/crash")
    assert res.status_code == 500
    body = res.json()["error"]
    assert body["code"] == "internal_error"
    assert "rahasia-internal" not in res.text
    assert body["request_id"]


def test_method_not_allowed(client: TestClient) -> None:
    res = client.delete("/health")
    assert res.status_code == 405
    assert res.json()["error"]["code"] == "method_not_allowed"
