"""Endpoint chat (RAG) dan percakapan.

`POST /orgs/{org}/chat` mengalirkan jawaban dengan Server-Sent Events (SSE):
  event: meta   -> {conversation_id, user_message_id, conversation}
  event: delta  -> {text}            (potongan jawaban, tampilkan langsung)
  event: done   -> {message}         (jawaban FINAL yang sitasinya sudah divalidasi + daftar sumber)
  event: error  -> {code, message}
Frontend sebaiknya mengganti teks hasil `delta` dengan `done.message.content`.
"""

import json
import logging
import uuid
from collections.abc import Iterator
from typing import Any

from fastapi import APIRouter, Request, status
from fastapi.responses import Response, StreamingResponse

from app.ai.providers import AIProviderError
from app.core.deps import CurrentUser, DbSession, OrgMember, SettingsDep
from app.core.errors import AppError
from app.core.ratelimit import RateLimiter
from app.db.session import Database
from app.modules.chat import service
from app.modules.chat.rag import Delta, RagEngine, RagResult
from app.modules.chat.schemas import (
    ChatRequest,
    ConversationDetail,
    ConversationList,
    ConversationOut,
    ConversationUpdate,
    SearchHit,
    SearchRequest,
    SearchResponse,
)

logger = logging.getLogger("knowbase.chat")
router = APIRouter(tags=["chat"])


def _engine(request: Request) -> RagEngine:
    engine: RagEngine | None = request.app.state.rag
    if engine is None:
        raise AppError(503, "ai_unavailable", "Layanan AI belum dikonfigurasi.")
    return engine


def _limit(request: Request, user_id: uuid.UUID, limit: int) -> None:
    limiter: RateLimiter = request.app.state.rate_limiter
    limiter.check(f"chat:{user_id}", limit)


def _sse(event: str, data: Any) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False, default=str)}\n\n"


@router.post("/orgs/{org_id}/chat", summary="Tanya dokumen (streaming SSE)")
def chat(
    request: Request,
    body: ChatRequest,
    membership: OrgMember,
    db: DbSession,
    settings: SettingsDep,
) -> StreamingResponse:
    engine = _engine(request)
    question = body.question.strip()
    if not question:
        raise AppError(422, "validation_error", "Pertanyaan tidak boleh kosong.")
    if len(question) > settings.max_question_chars:
        raise AppError(
            422,
            "question_too_long",
            f"Pertanyaan maksimal {settings.max_question_chars} karakter.",
        )
    _limit(request, membership.user_id, settings.chat_rate_limit_per_minute)
    org_id, user_id = membership.organization_id, membership.user_id

    if body.conversation_id:
        conversation = service.get_conversation(db, org_id, user_id, body.conversation_id)
    else:
        conversation = service.create_conversation(
            db, org_id, user_id, title=question, collection_id=body.collection_id
        )
    history = service.recent_history(db, conversation.id)
    user_message = service.add_message(
        db, conversation_id=conversation.id, org_id=org_id, role="user", content=question
    )
    db.commit()
    db.refresh(conversation)
    conversation_out = ConversationOut.model_validate(conversation).model_dump(mode="json")
    conversation_id, collection_id = conversation.id, conversation.collection_id
    user_message_id = user_message.id
    database: Database = request.app.state.db

    def events() -> Iterator[str]:
        yield _sse(
            "meta",
            {
                "conversation_id": str(conversation_id),
                "user_message_id": str(user_message_id),
                "conversation": conversation_out,
            },
        )
        # Session sendiri: stream berjalan setelah dependency request selesai.
        with database.session_factory() as s:
            streamed: list[str] = []
            try:
                result: RagResult | None = None
                for item in engine.answer_stream(
                    s,
                    organization_id=org_id,
                    question=question,
                    collection_id=collection_id,
                    history=history,
                ):
                    if isinstance(item, Delta):
                        streamed.append(item.text)
                        yield _sse("delta", {"text": item.text})
                    else:
                        result = item
                assert result is not None
                message = service.add_message(
                    s,
                    conversation_id=conversation_id,
                    org_id=org_id,
                    role="assistant",
                    content=result.answer,
                    model=result.model,
                    retrieval_meta=result.meta,
                    citations=result.citations,
                )
                s.commit()
                s.refresh(message)
                out = service.message_out(message, service.citations_for(s, message.id))
                yield _sse("done", {"message": out.model_dump(mode="json")})
            except Exception as exc:
                s.rollback()
                if isinstance(exc, AIProviderError):
                    logger.warning("Gagal memanggil AI: %s", exc)
                    code, text = "ai_error", "Layanan AI sedang bermasalah. Coba lagi sebentar."
                else:
                    logger.exception("Error tak terduga saat menjawab")
                    code, text = "internal_error", "Terjadi kesalahan saat menyusun jawaban."
                service.add_message(
                    s,
                    conversation_id=conversation_id,
                    org_id=org_id,
                    role="assistant",
                    content="".join(streamed) or text,
                    status="error",
                    retrieval_meta={"outcome": "error", "error": code},
                )
                s.commit()
                yield _sse("error", {"code": code, "message": text})

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/orgs/{org_id}/conversations", response_model=ConversationList)
def list_conversations(membership: OrgMember, db: DbSession) -> ConversationList:
    items = service.list_conversations(db, membership.organization_id, membership.user_id)
    return ConversationList(items=[ConversationOut.model_validate(c) for c in items])


@router.get("/orgs/{org_id}/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(
    conversation_id: uuid.UUID, membership: OrgMember, db: DbSession
) -> ConversationDetail:
    conversation = service.get_conversation(
        db, membership.organization_id, membership.user_id, conversation_id
    )
    return ConversationDetail(
        **ConversationOut.model_validate(conversation).model_dump(),
        messages=service.list_messages(db, conversation.id),
    )


@router.patch("/orgs/{org_id}/conversations/{conversation_id}", response_model=ConversationOut)
def rename_conversation(
    conversation_id: uuid.UUID, body: ConversationUpdate, membership: OrgMember, db: DbSession
) -> ConversationOut:
    conversation = service.get_conversation(
        db, membership.organization_id, membership.user_id, conversation_id
    )
    return ConversationOut.model_validate(service.rename_conversation(db, conversation, body.title))


@router.delete(
    "/orgs/{org_id}/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_conversation(
    conversation_id: uuid.UUID, membership: OrgMember, db: DbSession
) -> Response:
    conversation = service.get_conversation(
        db, membership.organization_id, membership.user_id, conversation_id
    )
    service.delete_conversation(db, conversation)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/orgs/{org_id}/search", response_model=SearchResponse, summary="Pencarian semantik")
def search(
    request: Request,
    body: SearchRequest,
    membership: OrgMember,
    user: CurrentUser,
    db: DbSession,
    settings: SettingsDep,
) -> SearchResponse:
    """Menampilkan chunk paling mirip beserta skornya (untuk debugging & kalibrasi threshold)."""
    engine = _engine(request)
    _limit(request, user.id, settings.chat_rate_limit_per_minute)
    if body.collection_id:
        service.ensure_collection(db, membership.organization_id, body.collection_id)
    chunks = engine.retrieve(
        db,
        organization_id=membership.organization_id,
        query=body.query,
        collection_id=body.collection_id,
        top_k=body.top_k,
        min_similarity=0.0,
    )
    threshold = settings.rag_min_similarity
    return SearchResponse(
        min_similarity=threshold,
        hits=[
            SearchHit(
                chunk_id=c.chunk_id,
                document_id=c.document_id,
                document_title=c.document_title,
                page_number=c.page_number,
                chunk_index=c.chunk_index,
                content=c.content,
                similarity=round(c.similarity, 4),
                above_threshold=c.similarity >= threshold,
            )
            for c in chunks
        ],
    )
