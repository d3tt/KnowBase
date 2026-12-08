"""Server Supabase Auth TIRUAN untuk development & tes end-to-end LOKAL.

Bukan untuk produksi. Meniru endpoint Auth yang dipakai supabase-js (signup, login password,
refresh, user, logout, JWKS) dan menandatangani token dengan kunci ES256, persis seperti
proyek Supabase yang memakai signing key asimetris. User baru juga dimasukkan ke tabel
`auth.users` di Postgres lokal sehingga trigger pembuat organisasi ikut berjalan.

    DATABASE_ADMIN_URL=postgresql://postgres:postgres@localhost:54322/knowbase \\
      uv run uvicorn devtools.mock_supabase_auth:app --port 54321
    # lalu di apps/web/.env.local: NEXT_PUBLIC_SUPABASE_URL=http://localhost:54321
    # dan di apps/api/.env:        SUPABASE_URL=http://localhost:54321
"""

import json
import os
import secrets
import time
import uuid
from datetime import UTC, datetime
from typing import Any

import jwt
import psycopg
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response

BASE_URL = os.environ.get("MOCK_SUPABASE_URL", "http://localhost:54321")
ISSUER = f"{BASE_URL}/auth/v1"
DB_URL = os.environ.get(
    "DATABASE_ADMIN_URL", "postgresql://postgres:postgres@localhost:54322/knowbase"
)
TOKEN_TTL = int(os.environ.get("MOCK_TOKEN_TTL", "3600"))

_private_key = ec.generate_private_key(ec.SECP256R1())
_kid = uuid.uuid4().hex
_users: dict[str, dict[str, Any]] = {}  # email -> user
_passwords: dict[str, str] = {}
_refresh_tokens: dict[str, str] = {}  # refresh -> email

app = FastAPI(title="Mock Supabase Auth (dev only)")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _session(user: dict[str, Any]) -> dict[str, Any]:
    now = int(time.time())
    claims = {
        "sub": user["id"],
        "email": user["email"],
        "role": "authenticated",
        "aud": "authenticated",
        "iss": ISSUER,
        "iat": now,
        "exp": now + TOKEN_TTL,
        "session_id": uuid.uuid4().hex,
        "user_metadata": user["user_metadata"],
    }
    token = jwt.encode(claims, _private_key, algorithm="ES256", headers={"kid": _kid})
    refresh = secrets.token_urlsafe(24)
    _refresh_tokens[refresh] = user["email"]
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": TOKEN_TTL,
        "expires_at": now + TOKEN_TTL,
        "refresh_token": refresh,
        "user": user,
    }


def _error(status: int, code: str, msg: str) -> JSONResponse:
    return JSONResponse(
        status_code=status, content={"code": status, "error_code": code, "msg": msg}
    )


@app.get("/auth/v1/.well-known/jwks.json")
def jwks() -> dict[str, Any]:
    jwk = jwt.algorithms.ECAlgorithm.to_jwk(_private_key.public_key(), as_dict=True)
    return {"keys": [{**jwk, "kid": _kid, "alg": "ES256", "use": "sig"}]}


@app.post("/auth/v1/signup")
async def signup(request: Request) -> Any:
    body = await request.json()
    email = str(body.get("email", "")).lower()
    password = str(body.get("password", ""))
    if email in _users:
        return _error(422, "user_already_exists", "User already registered")
    if len(password) < 6:
        return _error(422, "weak_password", "Password should be at least 6 characters.")
    meta = body.get("data") or {}
    user = {
        "id": str(uuid.uuid4()),
        "aud": "authenticated",
        "role": "authenticated",
        "email": email,
        "email_confirmed_at": _now_iso(),
        "app_metadata": {"provider": "email", "providers": ["email"]},
        "user_metadata": meta,
        "identities": [],
        "created_at": _now_iso(),
        "updated_at": _now_iso(),
    }
    with psycopg.connect(DB_URL, autocommit=True) as conn:
        conn.execute(
            "insert into auth.users (id, email, raw_user_meta_data) values (%s, %s, %s::jsonb)",
            (user["id"], email, json.dumps(meta)),
        )
    _users[email] = user
    _passwords[email] = password
    return _session(user)


@app.post("/auth/v1/token")
async def token(request: Request, grant_type: str) -> Any:
    body = await request.json()
    if grant_type == "password":
        email = str(body.get("email", "")).lower()
        if _passwords.get(email) != body.get("password"):
            return _error(400, "invalid_credentials", "Invalid login credentials")
        return _session(_users[email])
    if grant_type == "refresh_token":
        email = _refresh_tokens.pop(str(body.get("refresh_token")), None)
        if email is None:
            return _error(400, "refresh_token_not_found", "Invalid Refresh Token")
        return _session(_users[email])
    return _error(400, "unsupported_grant_type", "unsupported grant type")


@app.get("/auth/v1/user")
def user(authorization: str = Header(default="")) -> Any:
    raw = authorization.removeprefix("Bearer ")
    try:
        claims = jwt.decode(
            raw, _private_key.public_key(), algorithms=["ES256"], audience="authenticated"
        )
    except jwt.PyJWTError as exc:
        raise HTTPException(401, "invalid token") from exc
    return _users[claims["email"]]


@app.post("/auth/v1/logout")
def logout() -> Response:
    return Response(status_code=204)
