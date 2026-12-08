import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=10000)
    conversation_id: uuid.UUID | None = None
    # Hanya dipakai saat membuat percakapan baru; percakapan lama memakai collection-nya sendiri.
    collection_id: uuid.UUID | None = None


class CitationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    source_number: int
    document_id: uuid.UUID | None
    document_title: str
    page_number: int
    snippet: str
    similarity: float | None


class MessageOut(BaseModel):
    id: uuid.UUID
    role: Literal["user", "assistant"]
    content: str
    status: Literal["complete", "error"]
    outcome: str | None = None
    created_at: datetime
    citations: list[CitationOut] = []


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    collection_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


class ConversationList(BaseModel):
    items: list[ConversationOut]


class ConversationDetail(ConversationOut):
    messages: list[MessageOut]


class ConversationUpdate(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class SearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    collection_id: uuid.UUID | None = None
    top_k: int = Field(default=8, ge=1, le=30)


class SearchHit(BaseModel):
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    document_title: str
    page_number: int
    chunk_index: int
    content: str
    similarity: float
    above_threshold: bool


class SearchResponse(BaseModel):
    min_similarity: float
    hits: list[SearchHit]
