import uuid
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class CollectionOut(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    document_count: int
    created_at: datetime


def _clean(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = " ".join(value.split())
    return cleaned or None


class CollectionCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("name")
    @classmethod
    def _name(cls, v: str) -> str:
        cleaned = _clean(v)
        if not cleaned:
            raise ValueError("Nama koleksi wajib diisi.")
        return cleaned

    @field_validator("description")
    @classmethod
    def _desc(cls, v: str | None) -> str | None:
        return v.strip() or None if v is not None else None


class CollectionUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=1000)

    @field_validator("name")
    @classmethod
    def _name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        cleaned = _clean(v)
        if not cleaned:
            raise ValueError("Nama koleksi wajib diisi.")
        return cleaned
