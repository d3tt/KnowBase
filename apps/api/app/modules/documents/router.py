import uuid
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, File, Form, Query, Request, UploadFile, status
from fastapi.responses import Response

from app.core.deps import CurrentUser, DbSession, OrgAdmin, OrgMember, SettingsDep
from app.core.errors import AppError
from app.core.storage import StorageBackend, StorageError
from app.modules.documents import service
from app.modules.documents.schemas import (
    DocumentList,
    DocumentOut,
    DocumentStatus,
    DocumentUpdate,
    SignedUrlOut,
)
from app.modules.documents.validation import validate_pdf
from app.modules.ingestion.inline import kick_ingestion

router = APIRouter(tags=["documents"])


def _storage(request: Request) -> StorageBackend:
    storage: StorageBackend | None = request.app.state.storage
    if storage is None:
        raise AppError(503, "storage_unavailable", "Penyimpanan file belum dikonfigurasi.")
    return storage


@router.get("/orgs/{org_id}/documents", response_model=DocumentList)
def list_documents(
    request: Request,
    background_tasks: BackgroundTasks,
    membership: OrgMember,
    db: DbSession,
    collection_id: uuid.UUID | None = None,
    status_filter: Annotated[DocumentStatus | None, Query(alias="status")] = None,
    q: Annotated[str | None, Query(max_length=200)] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DocumentList:
    items, total = service.list_documents(
        db,
        membership.organization_id,
        collection_id=collection_id,
        status=status_filter,
        search=q.strip() if q else None,
        limit=limit,
        offset=offset,
    )
    # Mode inline: dokumen yang masih menunggu diproses lagi saat daftar dibuka.
    if any(d.status in ("pending", "processing") for d in items):
        kick_ingestion(request, background_tasks)
    return DocumentList(items=items, total=total)


@router.post(
    "/orgs/{org_id}/documents",
    response_model=DocumentOut,
    status_code=status.HTTP_201_CREATED,
    summary="Unggah dokumen PDF",
)
async def upload_document(
    request: Request,
    background_tasks: BackgroundTasks,
    membership: OrgAdmin,
    user: CurrentUser,
    db: DbSession,
    settings: SettingsDep,
    file: Annotated[UploadFile, File(description="File PDF")],
    collection_id: Annotated[uuid.UUID | None, Form()] = None,
    title: Annotated[str | None, Form(max_length=255)] = None,
) -> DocumentOut:
    request.app.state.rate_limiter.check(f"upload:{user.id}", settings.upload_rate_limit_per_minute)
    # Baca maksimal batas + 1 byte: cukup untuk tahu file terlalu besar tanpa memuat semuanya.
    data = await file.read(settings.max_upload_bytes + 1)
    pdf = validate_pdf(
        data,
        filename=file.filename or "",
        max_bytes=settings.max_upload_bytes,
        max_pages=settings.max_pdf_pages,
    )
    collection = service.resolve_collection(db, membership.organization_id, collection_id)
    document = service.create_document(
        db,
        _storage(request),
        org_id=membership.organization_id,
        user_id=user.id,
        collection=collection,
        pdf=pdf,
        filename=file.filename or "dokumen.pdf",
        title=title,
    )
    kick_ingestion(request, background_tasks)
    return document


@router.get("/orgs/{org_id}/documents/{document_id}", response_model=DocumentOut)
def get_document(document_id: uuid.UUID, membership: OrgMember, db: DbSession) -> DocumentOut:
    return service.get_document(db, membership.organization_id, document_id)


@router.patch("/orgs/{org_id}/documents/{document_id}", response_model=DocumentOut)
def update_document(
    document_id: uuid.UUID, body: DocumentUpdate, membership: OrgAdmin, db: DbSession
) -> DocumentOut:
    """Ganti judul dan/atau pindahkan dokumen ke koleksi lain (chunk ikut dipindah)."""
    doc = service.get_document_row(db, membership.organization_id, document_id)
    if body.title is not None:
        title = " ".join(body.title.split())
        if not title:
            raise AppError(422, "validation_error", "Judul tidak boleh kosong.")
        doc.title = title
    if body.collection_id is not None and body.collection_id != doc.collection_id:
        collection = service.resolve_collection(db, membership.organization_id, body.collection_id)
        service.move_document(db, doc, collection.id)
    db.commit()
    return service.get_document(db, membership.organization_id, document_id)


@router.delete("/orgs/{org_id}/documents/{document_id}", status_code=204)
def delete_document(
    request: Request, document_id: uuid.UUID, membership: OrgAdmin, db: DbSession
) -> Response:
    service.delete_document(db, _storage(request), membership.organization_id, document_id)
    return Response(status_code=204)


@router.post("/orgs/{org_id}/documents/{document_id}/reprocess", response_model=DocumentOut)
def reprocess_document(
    request: Request,
    background_tasks: BackgroundTasks,
    document_id: uuid.UUID,
    membership: OrgAdmin,
    db: DbSession,
) -> DocumentOut:
    doc = service.get_document_row(db, membership.organization_id, document_id)
    if doc.status not in ("failed", "ready"):
        raise AppError(409, "document_busy", "Dokumen sedang diproses.")
    doc.status = "pending"
    doc.error_message = None
    doc.attempts = 0
    db.commit()
    kick_ingestion(request, background_tasks)
    return service.get_document(db, membership.organization_id, document_id)


@router.get("/orgs/{org_id}/documents/{document_id}/url", response_model=SignedUrlOut)
def document_url(
    request: Request,
    document_id: uuid.UUID,
    membership: OrgMember,
    db: DbSession,
    settings: SettingsDep,
    download: bool = False,
) -> SignedUrlOut:
    doc = service.get_document_row(db, membership.organization_id, document_id)
    try:
        url = _storage(request).signed_url(
            doc.storage_path,
            settings.signed_url_ttl_seconds,
            download_name=doc.original_filename if download else None,
        )
    except StorageError as exc:
        raise AppError(502, "storage_error", "Gagal membuat tautan dokumen.") from exc
    return SignedUrlOut(url=url, expires_in=settings.signed_url_ttl_seconds)
