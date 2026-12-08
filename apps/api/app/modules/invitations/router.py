"""Undangan anggota.

Alur: admin membuat undangan untuk sebuah email -> backend membuat token acak dan hanya menyimpan
hash-nya -> admin menyalin tautan `/invite?token=...` dan membagikannya -> penerima login/daftar
dengan email yang SAMA -> menerima undangan -> menjadi anggota.
(MVP belum mengirim email otomatis.)
"""

import hashlib
import secrets
import uuid
from datetime import UTC, datetime, timedelta
from typing import Literal

from fastapi import APIRouter, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core.deps import CurrentUser, DbSession, OrgAdmin
from app.core.errors import AppError
from app.core.ratelimit import RateLimiter
from app.db.models import Organization, OrganizationInvitation, OrganizationMember, Profile

router = APIRouter(tags=["invitations"])

INVITE_TTL = timedelta(days=7)
INVITES_PER_MINUTE = 20


class InvitationCreate(BaseModel):
    email: EmailStr = Field(max_length=320)
    role: Literal["admin", "member"] = "member"


class InvitationOut(BaseModel):
    id: uuid.UUID
    email: str
    role: str
    created_at: datetime
    expires_at: datetime
    expired: bool
    invited_by_name: str | None = None


class InvitationCreated(InvitationOut):
    token: str  # hanya dikembalikan SEKALI, saat dibuat


class InvitationPreview(BaseModel):
    organization_name: str
    role: str
    email: str
    invited_by_name: str | None
    expires_at: datetime
    status: Literal["valid", "expired", "accepted"]
    email_matches: bool
    already_member: bool


class InvitationAccepted(BaseModel):
    organization_id: uuid.UUID


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _now() -> datetime:
    return datetime.now(UTC)


def _out(inv: OrganizationInvitation, inviter: str | None = None) -> InvitationOut:
    return InvitationOut(
        id=inv.id,
        email=inv.email,
        role=inv.role,
        created_at=inv.created_at,
        expires_at=inv.expires_at,
        expired=inv.expires_at <= _now(),
        invited_by_name=inviter,
    )


def _is_member(db: Session, org_id: uuid.UUID, email: str) -> bool:
    return (
        db.scalar(
            select(OrganizationMember.user_id)
            .join(Profile, Profile.id == OrganizationMember.user_id)
            .where(OrganizationMember.organization_id == org_id, Profile.email.ilike(email))
        )
        is not None
    )


@router.post(
    "/orgs/{org_id}/invitations",
    response_model=InvitationCreated,
    status_code=status.HTTP_201_CREATED,
)
def create_invitation(
    request: Request, body: InvitationCreate, membership: OrgAdmin, db: DbSession
) -> InvitationCreated:
    limiter: RateLimiter = request.app.state.rate_limiter
    limiter.check(f"invite:{membership.user_id}", INVITES_PER_MINUTE)
    if body.role == "admin" and membership.role != "owner":
        raise AppError(403, "forbidden", "Hanya pemilik yang dapat mengundang admin.")
    email = body.email.lower()
    org_id = membership.organization_id
    if _is_member(db, org_id, email):
        raise AppError(409, "already_member", "Email tersebut sudah menjadi anggota.")
    # Undangan lama yang belum diterima untuk email ini diganti dengan yang baru.
    db.execute(
        delete(OrganizationInvitation).where(
            OrganizationInvitation.organization_id == org_id,
            OrganizationInvitation.email == email,
            OrganizationInvitation.accepted_at.is_(None),
        )
    )
    token = secrets.token_urlsafe(32)
    invitation = OrganizationInvitation(
        organization_id=org_id,
        email=email,
        role=body.role,
        token_hash=_hash(token),
        invited_by=membership.user_id,
        expires_at=_now() + INVITE_TTL,
    )
    db.add(invitation)
    db.commit()
    db.refresh(invitation)
    return InvitationCreated(**_out(invitation).model_dump(), token=token)


@router.get("/orgs/{org_id}/invitations", response_model=list[InvitationOut])
def list_invitations(membership: OrgAdmin, db: DbSession) -> list[InvitationOut]:
    rows = db.execute(
        select(OrganizationInvitation, Profile.full_name)
        .outerjoin(Profile, Profile.id == OrganizationInvitation.invited_by)
        .where(
            OrganizationInvitation.organization_id == membership.organization_id,
            OrganizationInvitation.accepted_at.is_(None),
        )
        .order_by(OrganizationInvitation.created_at.desc())
    ).all()
    return [_out(inv, name) for inv, name in rows]


@router.delete("/orgs/{org_id}/invitations/{invitation_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_invitation(invitation_id: uuid.UUID, membership: OrgAdmin, db: DbSession) -> Response:
    result = db.execute(
        delete(OrganizationInvitation).where(
            OrganizationInvitation.id == invitation_id,
            OrganizationInvitation.organization_id == membership.organization_id,
            OrganizationInvitation.accepted_at.is_(None),
        )
    )
    if result.rowcount == 0:  # type: ignore[attr-defined]
        raise AppError(404, "invitation_not_found", "Undangan tidak ditemukan.")
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _by_token(db: Session, token: str) -> OrganizationInvitation:
    if not token or len(token) > 200:
        raise AppError(404, "invitation_not_found", "Undangan tidak ditemukan.")
    invitation = db.scalar(
        select(OrganizationInvitation).where(OrganizationInvitation.token_hash == _hash(token))
    )
    if invitation is None:
        raise AppError(
            404, "invitation_not_found", "Undangan tidak ditemukan atau sudah dibatalkan."
        )
    return invitation


def _user_email(db: Session, user: CurrentUser) -> str:
    profile = db.get(Profile, user.id)
    return ((profile.email if profile else None) or user.email or "").lower()


class TokenBody(BaseModel):
    token: str = Field(min_length=1, max_length=200)


@router.post("/invitations/preview", response_model=InvitationPreview)
def preview_invitation(body: TokenBody, user: CurrentUser, db: DbSession) -> InvitationPreview:
    """Token dikirim di body (bukan URL) supaya tidak tercatat di log akses server."""
    inv = _by_token(db, body.token)
    org = db.get(Organization, inv.organization_id)
    inviter = db.get(Profile, inv.invited_by) if inv.invited_by else None
    assert org is not None
    state: Literal["valid", "expired", "accepted"] = (
        "accepted" if inv.accepted_at else "expired" if inv.expires_at <= _now() else "valid"
    )
    member = db.scalar(
        select(OrganizationMember.user_id).where(
            OrganizationMember.organization_id == org.id, OrganizationMember.user_id == user.id
        )
    )
    return InvitationPreview(
        organization_name=org.name,
        role=inv.role,
        email=inv.email,
        invited_by_name=inviter.full_name if inviter else None,
        expires_at=inv.expires_at,
        status=state,
        email_matches=_user_email(db, user) == inv.email,
        already_member=member is not None,
    )


@router.post("/invitations/accept", response_model=InvitationAccepted)
def accept_invitation(body: TokenBody, user: CurrentUser, db: DbSession) -> InvitationAccepted:
    inv = _by_token(db, body.token)
    if inv.accepted_at is not None:
        raise AppError(409, "invitation_used", "Undangan ini sudah dipakai.")
    if inv.expires_at <= _now():
        raise AppError(
            410, "invitation_expired", "Undangan sudah kedaluwarsa. Minta undangan baru."
        )
    if _user_email(db, user) != inv.email:
        raise AppError(
            403,
            "invitation_email_mismatch",
            f"Undangan ini untuk {inv.email}. Masuk dengan email tersebut untuk menerimanya.",
        )
    existing = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == inv.organization_id,
            OrganizationMember.user_id == user.id,
        )
    )
    if existing is None:
        db.add(
            OrganizationMember(organization_id=inv.organization_id, user_id=user.id, role=inv.role)
        )
    inv.accepted_at = _now()
    inv.accepted_by = user.id
    db.commit()
    return InvitationAccepted(organization_id=inv.organization_id)
