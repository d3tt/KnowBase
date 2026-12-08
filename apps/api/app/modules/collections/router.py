from fastapi import APIRouter
from sqlalchemy import func, select

from app.core.deps import DbSession, OrgMember
from app.db.models import Collection, Document
from app.modules.collections.schemas import CollectionOut

router = APIRouter(tags=["collections"])


@router.get("/orgs/{org_id}/collections", response_model=list[CollectionOut])
def list_collections(membership: OrgMember, db: DbSession) -> list[CollectionOut]:
    doc_count = (
        select(Document.collection_id, func.count().label("n"))
        .where(Document.organization_id == membership.organization_id)
        .group_by(Document.collection_id)
        .subquery()
    )
    rows = db.execute(
        select(Collection, func.coalesce(doc_count.c.n, 0))
        .outerjoin(doc_count, doc_count.c.collection_id == Collection.id)
        .where(Collection.organization_id == membership.organization_id)
        .order_by(Collection.name)
    ).all()
    return [
        CollectionOut(
            id=c.id,
            name=c.name,
            description=c.description,
            document_count=n,
            created_at=c.created_at,
        )
        for c, n in rows
    ]
