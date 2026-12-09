import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.core.config import Settings


def test_cors_allows_configured_origin(client: TestClient) -> None:
    res = client.options(
        "/health",
        headers={"Origin": "http://localhost:3000", "Access-Control-Request-Method": "GET"},
    )
    assert res.status_code == 200
    assert res.headers["access-control-allow-origin"] == "http://localhost:3000"


def test_cors_blocks_unknown_origin(client: TestClient) -> None:
    res = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in res.headers


def test_cors_origins_parsed_from_comma_string(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "https://a.example/, https://b.example")
    s = Settings(_env_file=None)
    assert s.cors_origins == ["https://a.example", "https://b.example"]


def test_production_rejects_wildcard_cors() -> None:
    with pytest.raises(ValidationError, match="CORS_ORIGINS"):
        Settings(_env_file=None, app_env="production", cors_origins=["*"])


def test_secrets_are_masked_and_empty_values_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test-rahasia")
    monkeypatch.setenv("DATABASE_URL", "")
    s = Settings(_env_file=None)
    assert "sk-test-rahasia" not in repr(s)
    assert s.openai_api_key is not None
    assert s.openai_api_key.get_secret_value() == "sk-test-rahasia"
    assert s.database_url is None


def test_docs_hidden_in_production() -> None:
    from app.main import create_app

    prod = create_app(
        Settings(_env_file=None, app_env="production", cors_origins=["https://app.example"])
    )
    c = TestClient(prod)
    assert c.get("/docs").status_code == 404
    assert c.get("/openapi.json").status_code == 404


VERCEL_REGEX = r"^https://knowbase-[a-z0-9]{9}-det13\.vercel\.app$"


def test_cors_origin_regex_allows_matching_deployment() -> None:
    from app.main import create_app

    app = create_app(
        Settings(
            _env_file=None,
            cors_origins=["https://knowbase-lemon.vercel.app"],
            cors_origin_regex=VERCEL_REGEX,
        )
    )
    c = TestClient(app)
    ok = c.get("/health", headers={"Origin": "https://knowbase-or8dxvu6s-det13.vercel.app"})
    assert (
        ok.headers["access-control-allow-origin"] == "https://knowbase-or8dxvu6s-det13.vercel.app"
    )
    bad = c.get("/health", headers={"Origin": "https://knowbase-or8dxvu6s-evil.vercel.app"})
    assert "access-control-allow-origin" not in bad.headers


@pytest.mark.parametrize("pattern", ["https://x.example", "^https://.*$"])
def test_cors_origin_regex_must_be_strict(pattern: str) -> None:
    with pytest.raises(ValidationError, match="CORS_ORIGIN_REGEX"):
        Settings(_env_file=None, cors_origin_regex=pattern)
