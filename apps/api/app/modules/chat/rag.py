"""Mesin RAG: cari sumber -> susun prompt -> stream jawaban -> validasi sitasi.

`answer_stream` adalah generator: ia menghasilkan `Delta` (potongan teks untuk ditampilkan
langsung) dan terakhir satu `RagResult` (jawaban final yang sudah divalidasi).
"""

import logging
import time
import uuid
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any, Literal

from sqlalchemy.orm import Session

from app.ai.providers import ChatProvider, EmbeddingProvider
from app.core.config import Settings
from app.modules.chat.citations import validate_citations
from app.modules.chat.prompt import (
    INSTRUCTIONS,
    INSUFFICIENT_SENTINEL,
    HistoryTurn,
    Source,
    build_prompt,
    select_sources,
)
from app.modules.retrieval.search import RetrievedChunk, search_chunks

logger = logging.getLogger("knowbase.rag")

INSUFFICIENT_ANSWER = (
    "Maaf, dokumen yang tersedia tidak memuat informasi yang cukup untuk menjawab pertanyaan ini."
)
FOLLOW_UP_MAX_WORDS = 8

Outcome = Literal["answered", "insufficient", "no_sources"]


@dataclass(frozen=True)
class Delta:
    text: str


@dataclass
class RagResult:
    answer: str
    outcome: Outcome
    citations: list[Source]
    model: str | None
    meta: dict[str, Any] = field(default_factory=dict)


def retrieval_query(question: str, history: list[HistoryTurn]) -> str:
    """Pertanyaan lanjutan yang pendek ("kalau karyawan kontrak?") digabung dengan pertanyaan
    sebelumnya supaya pencarian tetap punya konteks, tanpa panggilan LLM tambahan."""
    previous = next((t.content for t in reversed(history) if t.role == "user"), None)
    if previous and len(question.split()) <= FOLLOW_UP_MAX_WORDS:
        return f"{previous}\n{question}"
    return question


class RagEngine:
    def __init__(
        self, embeddings: EmbeddingProvider, chat: ChatProvider, settings: Settings
    ) -> None:
        self.embeddings = embeddings
        self.chat = chat
        self.settings = settings

    def retrieve(
        self,
        db: Session,
        *,
        organization_id: uuid.UUID,
        query: str,
        collection_id: uuid.UUID | None = None,
        top_k: int | None = None,
        min_similarity: float | None = None,
    ) -> list[RetrievedChunk]:
        [vector] = self.embeddings.embed([query])
        return search_chunks(
            db,
            organization_id=organization_id,
            query_vector=vector,
            top_k=top_k or self.settings.rag_top_k,
            min_similarity=(
                self.settings.rag_min_similarity if min_similarity is None else min_similarity
            ),
            collection_id=collection_id,
        )

    def answer_stream(
        self,
        db: Session,
        *,
        organization_id: uuid.UUID,
        question: str,
        collection_id: uuid.UUID | None = None,
        history: list[HistoryTurn] | None = None,
    ) -> Iterator[Delta | RagResult]:
        history = history or []
        started = time.perf_counter()
        chunks = self.retrieve(
            db,
            organization_id=organization_id,
            query=retrieval_query(question, history),
            collection_id=collection_id,
        )
        # Selesaikan transaksi baca sebelum menunggu LLM agar koneksi tidak "idle in transaction".
        db.commit()
        retrieval_ms = round((time.perf_counter() - started) * 1000)
        meta: dict[str, Any] = {
            "top_k": self.settings.rag_top_k,
            "min_similarity": self.settings.rag_min_similarity,
            "retrieved": len(chunks),
            "best_similarity": round(chunks[0].similarity, 4) if chunks else None,
            "embedding_model": self.embeddings.model,
            "retrieval_ms": retrieval_ms,
        }

        if not chunks:
            # Tidak ada sumber relevan: jangan panggil LLM sama sekali (hemat & tidak mengarang).
            meta["outcome"] = "no_sources"
            yield Delta(INSUFFICIENT_ANSWER)
            yield RagResult(INSUFFICIENT_ANSWER, "no_sources", [], None, meta)
            return

        sources = select_sources(chunks, self.settings.rag_max_context_chars)
        prompt = build_prompt(question, sources, history)
        stream = self.chat.stream(instructions=INSTRUCTIONS, prompt=prompt)

        # Tahan beberapa karakter pertama: jika model menjawab dengan sentinel "tidak cukup
        # informasi", sentinel itu tidak boleh sempat tampil ke pengguna.
        raw: list[str] = []
        pending = ""
        decided = False
        insufficient = False
        for piece in stream.deltas:
            raw.append(piece)
            if insufficient:
                continue
            if not decided:
                pending += piece
                stripped = pending.lstrip()
                if len(stripped) < len(INSUFFICIENT_SENTINEL) and INSUFFICIENT_SENTINEL.startswith(
                    stripped
                ):
                    continue
                decided = True
                if stripped.startswith(INSUFFICIENT_SENTINEL):
                    insufficient = True
                    continue
                yield Delta(stripped)
                continue
            yield Delta(piece)
        if not decided and pending.strip():
            yield Delta(pending.lstrip())

        full = "".join(raw).strip()
        meta.update(
            {
                "sources_sent": len(sources),
                "chat_model": self.chat.model,
                "input_tokens": stream.usage.input_tokens,
                "output_tokens": stream.usage.output_tokens,
                "total_ms": round((time.perf_counter() - started) * 1000),
            }
        )
        if insufficient or not full or INSUFFICIENT_SENTINEL in full:
            meta["outcome"] = "insufficient"
            yield RagResult(INSUFFICIENT_ANSWER, "insufficient", [], self.chat.model, meta)
            return

        check = validate_citations(full, {s.number for s in sources})
        by_number = {s.number: s for s in sources}
        meta["invalid_citations"] = check.invalid
        meta["outcome"] = "answered"
        yield RagResult(
            check.text, "answered", [by_number[n] for n in check.cited], self.chat.model, meta
        )
