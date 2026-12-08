from fastapi.testclient import TestClient


def test_health_returns_ok(client: TestClient) -> None:
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {
        "status": "ok",
        "service": "knowbase-api",
        "version": "0.1.0",
        "environment": "test",
    }


def test_every_response_has_request_id(client: TestClient) -> None:
    res = client.get("/health")
    assert len(res.headers["X-Request-ID"]) == 32


def test_valid_incoming_request_id_is_kept(client: TestClient) -> None:
    res = client.get("/health", headers={"X-Request-ID": "abc-123"})
    assert res.headers["X-Request-ID"] == "abc-123"


def test_malicious_request_id_is_replaced(client: TestClient) -> None:
    res = client.get("/health", headers={"X-Request-ID": "x" * 200})
    assert res.headers["X-Request-ID"] != "x" * 200
