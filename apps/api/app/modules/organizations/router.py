from fastapi import APIRouter
from sqlalchemy import select

from app.core.deps import CurrentUser, DbSession, OrgAdmin, OrgMember
from app.core.errors import AppError
from app.db.models import Organization, OrganizationMember, Profile
from app.modules.organizations.schemas import (
    MemberOut,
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
