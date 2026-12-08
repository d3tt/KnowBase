"""Pencarian semantik (vector search) dengan pgvector.

Isolasi data: filter `organization_id` (dan collection) ada DI DALAM query SQL, sehingga chunk
milik organisasi lain tidak pernah keluar dari database, bahkan sebagai kandidat.
"""

import uuid
from dataclasses import dataclass

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.models import Document, DocumentChunk


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    document_title: str
    page_number: int
    chunk_index: int
    content: str
    similarity: float


def search_chunks(
    db: Session,
    *,
    organization_id: uuid.UUID,
    query_vector: list[float],
    top_k: int,
    min_similarity: float = 0.0,
    collection_id: uuid.UUID | None = None,
) -> list[RetrievedChunk]:
    # Dengan filter, indeks HNSW bisa mengembalikan terlalu sedikit hasil. "Iterative scan"
    # (pgvector >= 0.8) membuat indeks terus mencari sampai cukup baris yang lolos filter.
    # SET LOCAL hanya berlaku untuk transaksi ini.
    db.execute(text("set local hnsw.iterative_scan = relaxed_order"))
    db.execute(text("set local hnsw.ef_search = 100"))

    distance = DocumentChunk.embedding.cosine_distance(query_vector)
    stmt = (
        select(
            DocumentChunk.id,
            DocumentChunk.document_id,
            Document.title,
            DocumentChunk.page_number,
            DocumentChunk.chunk_index,
            DocumentChunk.content,
            (1 - distance).label("similarity"),
        )
        .join(
            Document,
            (Document.id == DocumentChunk.document_id)
            & (Document.organization_id == DocumentChunk.organization_id),
        )
        .where(DocumentChunk.organization_id == organization_id, Document.status == "ready")
        .order_by(distance)
        .limit(top_k)
    )
    if collection_id is not None:
        stmt = stmt.where(DocumentChunk.collection_id == collection_id)

    results = [
        RetrievedChunk(
            chunk_id=row[0],
            document_id=row[1],
            document_title=row[2],
            page_number=row[3],
            chunk_index=row[4],
            content=row[5],
            similarity=float(row[6]),
        )
        for row in db.execute(stmt)
    ]
    # relaxed_order bisa sedikit tidak urut; urutkan ulang lalu buang yang terlalu jauh.
    results.sort(key=lambda r: r.similarity, reverse=True)
    return [r for r in results if r.similarity >= min_similarity]
