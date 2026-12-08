import uuid

from fastapi import APIRouter, Response, status
from sqlalchemy import delete, func, select

from app.core.deps import ROLE_RANK, CurrentUser, DbSession, OrgAdmin, OrgMember, OrgOwner
from app.core.errors import AppError
from app.db.models import Conversation, Organization, OrganizationMember, Profile
from app.modules.organizations.schemas import (
    MemberOut,
    MemberRoleUpdate,
    MeResponse,
    OrganizationDetail,
    OrganizationSummary,
    OrganizationUpdate,
    UserInfo,
)

router = APIRouter(tags=["organizations"])


@router.get("/me", response_model=MeResponse, summary="Profil user & organisasinya")
def me(user: CurrentUser, db: DbSession) -> MeResponse:
    profile = db.get(Profile, user.id)
    if profile is None:
        # Profil dibuat otomatis oleh trigger saat user mendaftar.
        raise AppError(403, "profile_missing", "Akun Anda belum siap. Coba login ulang.")
    rows = db.execute(
        select(Organization, OrganizationMember.role)
        .join(OrganizationMember, OrganizationMember.organization_id == Organization.id)
        .where(OrganizationMember.user_id == user.id)
        .order_by(Organization.created_at)
    ).all()
    return MeResponse(
        user=UserInfo(id=profile.id, email=profile.email, full_name=profile.full_name),
        organizations=[
            OrganizationSummary(id=org.id, name=org.name, slug=org.slug, role=role)
            for org, role in rows
        ],
    )


def _detail(db: DbSession, membership: OrgMember) -> OrganizationDetail:
    org = db.get(Organization, membership.organization_id)
    assert org is not None
    return OrganizationDetail(
        id=org.id, name=org.name, slug=org.slug, created_at=org.created_at, role=membership.role
    )


@router.get("/orgs/{org_id}", response_model=OrganizationDetail)
def get_organization(membership: OrgMember, db: DbSession) -> OrganizationDetail:
    return _detail(db, membership)


@router.patch("/orgs/{org_id}", response_model=OrganizationDetail)
def update_organization(
    payload: OrganizationUpdate, membership: OrgAdmin, db: DbSession
) -> OrganizationDetail:
    org = db.get(Organization, membership.organization_id)
    assert org is not None
    org.name = payload.name.strip()
    db.commit()
    return _detail(db, membership)


@router.get("/orgs/{org_id}/members", response_model=list[MemberOut])
def list_members(membership: OrgMember, db: DbSession) -> list[MemberOut]:
    rows = db.execute(
        select(OrganizationMember, Profile)
        .join(Profile, Profile.id == OrganizationMember.user_id)
        .where(OrganizationMember.organization_id == membership.organization_id)
        .order_by(OrganizationMember.created_at)
    ).all()
    return [
        MemberOut(
            user_id=m.user_id,
            email=p.email,
            full_name=p.full_name,
            role=m.role,
            joined_at=m.created_at,
        )
        for m, p in rows
    ]


def _member(db: DbSession, org_id: uuid.UUID, user_id: uuid.UUID) -> OrganizationMember:
    member = db.scalar(
        select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id, OrganizationMember.user_id == user_id
        )
    )
    if member is None:
        raise AppError(404, "member_not_found", "Anggota tidak ditemukan.")
    return member


def _owner_count(db: DbSession, org_id: uuid.UUID) -> int:
    return (
        db.scalar(
            select(func.count()).where(
                OrganizationMember.organization_id == org_id, OrganizationMember.role == "owner"
            )
        )
        or 0
    )


def _member_out(db: DbSession, member: OrganizationMember) -> MemberOut:
    profile = db.get(Profile, member.user_id)
    return MemberOut(
        user_id=member.user_id,
        email=profile.email if profile else None,
        full_name=profile.full_name if profile else None,
        role=member.role,
        joined_at=member.created_at,
    )


@router.patch("/orgs/{org_id}/members/{user_id}", response_model=MemberOut)
def update_member_role(
    user_id: uuid.UUID, body: MemberRoleUpdate, membership: OrgOwner, db: DbSession
) -> MemberOut:
    """Hanya pemilik (owner) yang boleh mengubah peran. Organisasi selalu punya minimal 1 owner."""
    member = _member(db, membership.organization_id, user_id)
    if (
        member.role == "owner"
        and body.role != "owner"
        and _owner_count(db, membership.organization_id) <= 1
    ):
        raise AppError(409, "last_owner", "Organisasi harus memiliki minimal satu pemilik (owner).")
    member.role = body.role
    db.commit()
    return _member_out(db, member)


@router.delete("/orgs/{org_id}/members/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_member(user_id: uuid.UUID, membership: OrgMember, db: DbSession) -> Response:
    """Keluarkan anggota (atau keluar sendiri). Admin hanya boleh mengeluarkan anggota biasa;
    owner boleh mengeluarkan siapa pun selama masih ada owner lain."""
    org_id = membership.organization_id
    member = _member(db, org_id, user_id)
    is_self = user_id == membership.user_id
    if not is_self:
        if not membership.has_role("admin"):
            raise AppError(403, "forbidden", "Anda tidak memiliki izin untuk tindakan ini.")
        if ROLE_RANK[member.role] >= ROLE_RANK["admin"] and membership.role != "owner":
            raise AppError(403, "forbidden", "Hanya pemilik yang dapat mengeluarkan admin/pemilik.")
    if member.role == "owner" and _owner_count(db, org_id) <= 1:
        raise AppError(409, "last_owner", "Organisasi harus memiliki minimal satu pemilik (owner).")
    # Percakapan bersifat pribadi: hapus percakapan anggota tersebut di organisasi ini.
    db.execute(
        delete(Conversation).where(
            Conversation.organization_id == org_id, Conversation.user_id == user_id
        )
    )
    db.delete(member)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
