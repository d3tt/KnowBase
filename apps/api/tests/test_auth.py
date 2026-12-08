"""Tes verifikasi JWT Supabase (asimetris ES256, HS256 lokal, dan verifikasi remote)."""

import time
import uuid
from typing import Any

import httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec

from app.core.auth import AuthError, SupabaseTokenVerifier
from app.core.config import Settings

SUPABASE_URL = "https://proj.supabase.co"
ISSUER = f"{SUPABASE_URL}/auth/v1"
USER_ID = uuid.uuid4()


def _claims(**overrides: Any) -> dict[str, Any]:
    now = int(time.time())
    base = {
        "sub": str(USER_ID),
        "email": "budi@contoh.id",
        "role": "authenticated",
        "aud": "authenticated",
        "iss": ISSUER,
        "iat": now,
        "exp": now + 3600,
    }
    base.update(overrides)
    return base


class StaticJwkClient:
    def __init__(self, public_key: Any) -> None:
        self.key = jwt.PyJWK.from_dict(
            {**jwt.algorithms.ECAlgorithm.to_jwk(public_key, as_dict=True), "alg": "ES256"}
        )

    def get_signing_key_from_jwt(self, token: str) -> jwt.PyJWK:
        return self.key


@pytest.fixture
def ec_key() -> ec.EllipticCurvePrivateKey:
    return ec.generate_private_key(ec.SECP256R1())


def _verifier(key: ec.EllipticCurvePrivateKey, **settings_kw: Any) -> SupabaseTokenVerifier:
    settings = Settings(_env_file=None, supabase_url=SUPABASE_URL, **settings_kw)
    return SupabaseTokenVerifier(settings, jwk_client=StaticJwkClient(key.public_key()))  # type: ignore[arg-type]


def test_valid_es256_token(ec_key: ec.EllipticCurvePrivateKey) -> None:
    token = jwt.encode(_claims(), ec_key, algorithm="ES256")
    user = _verifier(ec_key).verify(token)
    assert user.id == USER_ID
    assert user.email == "budi@contoh.id"


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"exp": int(time.time()) - 60}, "kedaluwarsa"),
        ({"aud": "lain"}, "tidak valid"),
        ({"iss": "https://evil.supabase.co/auth/v1"}, "tidak valid"),
        ({"role": "anon"}, "bukan milik user"),
        ({"sub": "bukan-uuid"}, "identitas"),
    ],
)
def test_rejects_bad_claims(
    ec_key: ec.EllipticCurvePrivateKey, overrides: dict[str, Any], message: str
) -> None:
    token = jwt.encode(_claims(**overrides), ec_key, algorithm="ES256")
    with pytest.raises(AuthError, match=message):
        _verifier(ec_key).verify(token)


def test_rejects_token_signed_by_other_key(ec_key: ec.EllipticCurvePrivateKey) -> None:
    other = ec.generate_private_key(ec.SECP256R1())
    token = jwt.encode(_claims(), other, algorithm="ES256")
    with pytest.raises(AuthError):
        _verifier(ec_key).verify(token)


def test_rejects_alg_none(ec_key: ec.EllipticCurvePrivateKey) -> None:
    token = jwt.encode(_claims(), None, algorithm="none")
    with pytest.raises(AuthError):
        _verifier(ec_key).verify(token)


def test_rejects_garbage(ec_key: ec.EllipticCurvePrivateKey) -> None:
    with pytest.raises(AuthError):
        _verifier(ec_key).verify("bukan.jwt")


def test_hs256_with_local_secret(ec_key: ec.EllipticCurvePrivateKey) -> None:
    secret = "super-secret-jwt-key-yang-panjang-sekali-32b"
    token = jwt.encode(_claims(), secret, algorithm="HS256")
    assert _verifier(ec_key, supabase_jwt_secret=secret).verify(token).id == USER_ID
    forged = jwt.encode(_claims(), "kunci-lain-yang-panjangnya-juga-32-byte!", algorithm="HS256")
    with pytest.raises(AuthError):
        _verifier(ec_key, supabase_jwt_secret=secret).verify(forged)


def test_hs256_without_secret_uses_supabase_and_caches(ec_key: ec.EllipticCurvePrivateKey) -> None:
    calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.headers["Authorization"] == "Bearer " + good:
            return httpx.Response(200, json={"id": str(USER_ID), "email": "budi@contoh.id"})
        return httpx.Response(401, json={"msg": "invalid"})

    good = jwt.encode(_claims(), "unknown-secret-unknown-secret-unknown!!", algorithm="HS256")
    settings = Settings(
        _env_file=None, supabase_url=SUPABASE_URL, supabase_publishable_key="sb_publishable_x"
    )
    verifier = SupabaseTokenVerifier(
        settings,
        jwk_client=StaticJwkClient(ec_key.public_key()),  # type: ignore[arg-type]
        http_client=httpx.Client(transport=httpx.MockTransport(handler)),
    )
    assert verifier.verify(good).id == USER_ID
    assert verifier.verify(good).id == USER_ID
    assert len(calls) == 1  # hasil kedua diambil dari cache
    assert str(calls[0].url) == f"{ISSUER}/user"
    assert calls[0].headers["apikey"] == "sb_publishable_x"

    bad = jwt.encode(_claims(sub=str(uuid.uuid4())), "x" * 40, algorithm="HS256")
    with pytest.raises(AuthError):
        verifier.verify(bad)

    expired = jwt.encode(_claims(exp=int(time.time()) - 5), "x" * 40, algorithm="HS256")
    with pytest.raises(AuthError, match="kedaluwarsa"):
        verifier.verify(expired)
    assert len(calls) == 2  # token kedaluwarsa tidak dikirim ke Supabase
