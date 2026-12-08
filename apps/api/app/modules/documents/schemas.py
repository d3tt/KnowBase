import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

DocumentStatus = Literal["pending", "processing", "ready", "failed"]


class DocumentOut(BaseModel):
    id: uuid.UUID
    title: str
    original_filename: str
    collection_id: uuid.UUID
    collection_name: str
    status: DocumentStatus
    error_message: str | None
    page_count: int | None
    size_bytes: int
    uploaded_by_name: str | None
    created_at: datetime
    updated_at: datetime
    processed_at: datetime | None


class DocumentList(BaseModel):
    items: list[DocumentOut]
    total: int


class SignedUrlOut(BaseModel):
    url: str
    expires_in: int


class DocumentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    collection_id: uuid.UUID | None = None
