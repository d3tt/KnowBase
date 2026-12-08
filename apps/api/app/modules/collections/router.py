"""Koleksi = kategori dokumen (mis. "HR", "IT"). Chat bisa dibatasi ke satu koleksi."""

import uuid

from fastapi import APIRouter, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.core.deps import DbSession, OrgAdmin, OrgMember
from app.core.errors import AppError
from app.db.models import Collection, Document
from app.modules.collections.schemas import CollectionCreate, CollectionOut, CollectionUpdate

router = APIRouter(tags=["collections"])


def _count(db: DbSession, collection_id: uuid.UUID) -> int:
    return db.scalar(select(func.count()).where(Document.collection_id == collection_id)) or 0


def _out(db: DbSession, c: Collection) -> CollectionOut:
    return CollectionOut(
        id=c.id,
        name=c.name,
        description=c.description,
        document_count=_count(db, c.id),
        created_at=c.created_at,
    )


def _get(db: DbSession, org_id: uuid.UUID, collection_id: uuid.UUID) -> Collection:
    c = db.scalar(
        select(Collection).where(
            Collection.id == collection_id, Collection.organization_id == org_id
        )
    )
    if c is None:
        raise AppError(404, "collection_not_found", "Koleksi tidak ditemukan.")
    return c


def _duplicate() -> AppError:
    return AppError(409, "collection_exists", "Koleksi dengan nama itu sudah ada.")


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


@router.post(
    "/orgs/{org_id}/collections", response_model=CollectionOut, status_code=status.HTTP_201_CREATED
)
def create_collection(body: CollectionCreate, membership: OrgAdmin, db: DbSession) -> CollectionOut:
    collection = Collection(
        organization_id=membership.organization_id,
        name=body.name,
        description=body.description,
        created_by=membership.user_id,
    )
    db.add(collection)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _duplicate() from exc
    db.refresh(collection)
    return _out(db, collection)


@router.patch("/orgs/{org_id}/collections/{collection_id}", response_model=CollectionOut)
def update_collection(
    collection_id: uuid.UUID, body: CollectionUpdate, membership: OrgAdmin, db: DbSession
) -> CollectionOut:
    collection = _get(db, membership.organization_id, collection_id)
    if body.name is not None:
        collection.name = body.name
    if "description" in body.model_fields_set:
        collection.description = (body.description or "").strip() or None
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise _duplicate() from exc
    db.refresh(collection)
    return _out(db, collection)


@router.delete("/orgs/{org_id}/collections/{collection_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_collection(collection_id: uuid.UUID, membership: OrgAdmin, db: DbSession) -> Response:
    collection = _get(db, membership.organization_id, collection_id)
    if _count(db, collection.id):
        raise AppError(
            409,
            "collection_not_empty",
            "Koleksi masih berisi dokumen. Pindahkan atau hapus dokumennya terlebih dahulu.",
        )
    total = db.scalar(
        select(func.count()).where(Collection.organization_id == membership.organization_id)
    )
    if (total or 0) <= 1:
        raise AppError(409, "last_collection", "Organisasi harus memiliki minimal satu koleksi.")
    db.delete(collection)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
