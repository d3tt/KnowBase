"""Verifikasi token login (JWT) dari Supabase Auth.

Alur: user login di frontend lewat Supabase Auth -> mendapat access token (JWT) ->
frontend mengirim `Authorization: Bearer <token>` -> backend memverifikasi token di sini.

Supabase bisa menandatangani token dengan dua cara:
1. Kunci asimetris (ES256/RS256): diverifikasi LOKAL dengan kunci publik dari endpoint JWKS.
   Cepat dan tidak butuh rahasia apa pun.
2. Secret bersama lama (HS256): diverifikasi lokal bila SUPABASE_JWT_SECRET diisi; jika tidak,
   backend menanyakan langsung ke Supabase Auth (`GET /auth/v1/user`) dan menyimpan hasilnya
   sebentar di cache.
"""

import hashlib
import logging
import threading
import time
import uuid
from dataclasses import dataclass
from typing import Any, Protocol

import httpx
import jwt
from jwt.types import Options

from app.core.config import Settings

logger = logging.getLogger("knowbase.auth")

ASYMMETRIC_ALGORITHMS = ("ES256", "RS256", "EdDSA")
AUDIENCE = "authenticated"


class AuthError(Exception):
    """Token tidak valid. Pesan aman untuk ditampilkan."""


@dataclass(frozen=True)
class AuthenticatedUser:
    id: uuid.UUID
    email: str | None


class TokenVerifier(Protocol):
    def verify(self, token: str) -> AuthenticatedUser: ...


def _user_from_claims(claims: dict[str, Any]) -> AuthenticatedUser:
    if claims.get("role") != "authenticated":
        raise AuthError("Token bukan milik user yang login.")
    try:
        user_id = uuid.UUID(str(claims["sub"]))
    except (KeyError, ValueError) as exc:
        raise AuthError("Token tidak memiliki identitas user yang valid.") from exc
    email = claims.get("email")
    return AuthenticatedUser(id=user_id, email=email if isinstance(email, str) else None)


class SupabaseTokenVerifier:
    def __init__(
        self,
        settings: Settings,
        *,
        jwk_client: jwt.PyJWKClient | None = None,
        http_client: httpx.Client | None = None,
        cache_ttl_seconds: float = 60.0,
    ) -> None:
        if not settings.supabase_url:
            raise RuntimeError("SUPABASE_URL belum diatur.")
        self._issuer = settings.supabase_issuer
        self._settings = settings
        self._jwk_client = jwk_client or jwt.PyJWKClient(
            f"{self._issuer}/.well-known/jwks.json", cache_keys=True, lifespan=600, timeout=5
        )
        self._http = http_client or httpx.Client(timeout=5.0)
        self._cache_ttl = cache_ttl_seconds
        self._cache: dict[str, tuple[float, AuthenticatedUser]] = {}
        self._lock = threading.Lock()

    def verify(self, token: str) -> AuthenticatedUser:
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as exc:
            raise AuthError("Token tidak valid.") from exc

        alg = header.get("alg")
        if alg in ASYMMETRIC_ALGORITHMS:
            return self._verify_asymmetric(token, alg)
        if alg == "HS256":
            if self._settings.supabase_jwt_secret is not None:
                return self._verify_hs256(token)
            return self._verify_remote(token)
        raise AuthError("Algoritma token tidak didukung.")

    def _decode_options(self) -> Options:
        return {"require": ["exp", "sub", "aud", "iss"]}

    def _verify_asymmetric(self, token: str, alg: str) -> AuthenticatedUser:
        try:
            signing_key = self._jwk_client.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                signing_key.key,
                algorithms=[alg],
                audience=AUDIENCE,
                issuer=self._issuer,
                options=self._decode_options(),
                leeway=10,
            )
        except jwt.ExpiredSignatureError as exc:
            raise AuthError("Sesi login sudah kedaluwarsa. Silakan login ulang.") from exc
        except jwt.PyJWTError as exc:
            raise AuthError("Token tidak valid.") from exc
        return _user_from_claims(claims)

    def _verify_hs256(self, token: str) -> AuthenticatedUser:
        assert self._settings.supabase_jwt_secret is not None
        try:
            claims = jwt.decode(
                token,
                self._settings.supabase_jwt_secret.get_secret_value(),
                algorithms=["HS256"],
                audience=AUDIENCE,
                issuer=self._issuer,
                options=self._decode_options(),
                leeway=10,
            )
        except jwt.ExpiredSignatureError as exc:
            raise AuthError("Sesi login sudah kedaluwarsa. Silakan login ulang.") from exc
        except jwt.PyJWTError as exc:
            raise AuthError("Token tidak valid.") from exc
        return _user_from_claims(claims)

    def _verify_remote(self, token: str) -> AuthenticatedUser:
        key = hashlib.sha256(token.encode()).hexdigest()
        now = time.monotonic()
        with self._lock:
            cached = self._cache.get(key)
            if cached and cached[0] > now:
                return cached[1]

        # Cek kedaluwarsa lokal dulu (tanpa verifikasi tanda tangan) supaya tidak perlu request.
        try:
            unverified = jwt.decode(token, options={"verify_signature": False})
        except jwt.PyJWTError as exc:
            raise AuthError("Token tidak valid.") from exc
        if float(unverified.get("exp", 0)) < time.time():
            raise AuthError("Sesi login sudah kedaluwarsa. Silakan login ulang.")

        headers = {"Authorization": f"Bearer {token}"}
        if self._settings.supabase_publishable_key:
            headers["apikey"] = self._settings.supabase_publishable_key
        try:
            res = self._http.get(f"{self._issuer}/user", headers=headers)
        except httpx.HTTPError as exc:
            logger.warning("Supabase Auth tidak dapat dihubungi: %s", exc)
            raise AuthError("Layanan login sedang tidak tersedia. Coba lagi.") from exc
        if res.status_code != 200:
            raise AuthError("Token tidak valid.")
        data = res.json()
        user = AuthenticatedUser(id=uuid.UUID(data["id"]), email=data.get("email"))
        if str(user.id) != str(unverified.get("sub")):
            raise AuthError("Token tidak valid.")

        with self._lock:
            if len(self._cache) > 10_000:
                self._cache.clear()
            self._cache[key] = (now + self._cache_ttl, user)
        return user
