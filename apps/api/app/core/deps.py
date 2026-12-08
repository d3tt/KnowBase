"""Dependency FastAPI yang dipakai bersama oleh banyak endpoint."""

import uuid
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Annotated, Literal

from fastapi import Depends, Path, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.auth import AuthenticatedUser, AuthError, TokenVerifier
from app.core.config import Settings
from app.core.errors import AppError
from app.db.models import OrganizationMember
from app.db.session import Database

Role = Literal["owner", "admin", "member"]
ROLE_RANK: dict[str, int] = {"member": 1, "admin": 2, "owner": 3}


def get_app_settings(request: Request) -> Settings:
    """Settings milik aplikasi yang sedang berjalan (bisa diganti saat tes)."""
    settings: Settings = request.app.state.settings
    return settings


SettingsDep = Annotated[Settings, Depends(get_app_settings)]


def get_db(request: Request) -> Iterator[Session]:
    database: Database | None = request.app.state.db
    if database is None:
        raise AppError(503, "database_unavailable", "Database belum dikonfigurasi.")
    yield from database.session()


DbSession = Annotated[Session, Depends(get_db)]

_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> AuthenticatedUser:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(401, "unauthenticated", "Silakan login terlebih dahulu.")
    verifier: TokenVerifier | None = request.app.state.token_verifier
    if verifier is None:
        raise AppError(503, "auth_unavailable", "Layanan login belum dikonfigurasi.")
    try:
        return verifier.verify(credentials.credentials)
    except AuthError as exc:
        raise AppError(401, "invalid_token", str(exc)) from exc


CurrentUser = Annotated[AuthenticatedUser, Depends(get_current_user)]


@dataclass(frozen=True)
class Membership:
    organization_id: uuid.UUID
    user_id: uuid.UUID
    role: Role

    def has_role(self, minimum: Role) -> bool:
        return ROLE_RANK[self.role] >= ROLE_RANK[minimum]


def get_membership(
    org_id: Annotated[uuid.UUID, Path(description="ID organisasi")],
    user: CurrentUser,
    db: DbSession,
) -> Membership:
    """Pastikan user adalah anggota organisasi. Jika bukan, balas 404 (bukan 403)
    supaya keberadaan organisasi lain tidak bocor."""
    role = db.scalar(
        select(OrganizationMember.role).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user.id,
        )
    )
    if role is None:
        raise AppError(404, "organization_not_found", "Organisasi tidak ditemukan.")
    return Membership(organization_id=org_id, user_id=user.id, role=role)  # type: ignore[arg-type]


OrgMember = Annotated[Membership, Depends(get_membership)]


def require_role(minimum: Role):  # type: ignore[no-untyped-def]
    """Dependency: minimal peran tertentu di organisasi (member < admin < owner)."""

    def checker(membership: OrgMember) -> Membership:
        if not membership.has_role(minimum):
            raise AppError(403, "forbidden", "Anda tidak memiliki izin untuk tindakan ini.")
        return membership

    return checker


OrgAdmin = Annotated[Membership, Depends(require_role("admin"))]
OrgOwner = Annotated[Membership, Depends(require_role("owner"))]
