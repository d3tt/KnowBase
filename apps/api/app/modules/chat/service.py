"""Penyimpanan percakapan, pesan, dan sitasi.

Percakapan bersifat pribadi: hanya pembuatnya (di organisasi yang sama) yang bisa melihatnya.
Akses ke percakapan orang lain dijawab 404, sama seperti data organisasi lain.
"""

import uuid
from typing import Any

from sqlalchemy import delete, func, insert, select, update
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.db.models import Collection, Conversation, Message, MessageCitation
from app.modules.chat.prompt import HistoryTurn, Source
from app.modules.chat.schemas import CitationOut, MessageOut

SNIPPET_CHARS = 1200
HISTORY_MESSAGES = 4


def _not_found() -> AppError:
    return AppError(404, "conversation_not_found", "Percakapan tidak ditemukan.")


def list_conversations(
    db: Session, org_id: uuid.UUID, user_id: uuid.UUID, limit: int = 50
) -> list[Conversation]:
    return list(
        db.scalars(
            select(Conversation)
            .where(Conversation.organization_id == org_id, Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
            .limit(limit)
        )
    )


def get_conversation(
    db: Session, org_id: uuid.UUID, user_id: uuid.UUID, conversation_id: uuid.UUID
) -> Conversation:
    conversation = db.scalars(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.organization_id == org_id,
            Conversation.user_id == user_id,
        )
    ).first()
    if conversation is None:
        raise _not_found()
    return conversation


def ensure_collection(db: Session, org_id: uuid.UUID, collection_id: uuid.UUID) -> None:
    found = db.scalar(
        select(Collection.id).where(
            Collection.id == collection_id, Collection.organization_id == org_id
        )
    )
    if found is None:
        raise AppError(404, "collection_not_found", "Collection tidak ditemukan.")


def create_conversation(
    db: Session,
    org_id: uuid.UUID,
    user_id: uuid.UUID,
    *,
    title: str,
    collection_id: uuid.UUID | None,
) -> Conversation:
    if collection_id is not None:
        ensure_collection(db, org_id, collection_id)
    conversation = Conversation(
        organization_id=org_id,
        user_id=user_id,
        collection_id=collection_id,
        title=make_title(title),
    )
    db.add(conversation)
    db.flush()
    return conversation


def make_title(question: str) -> str:
    title = " ".join(question.split())
    return title if len(title) <= 80 else title[:77].rstrip() + "..."


def rename_conversation(db: Session, conversation: Conversation, title: str) -> Conversation:
    conversation.title = " ".join(title.split())[:200] or conversation.title
    db.commit()
    db.refresh(conversation)
    return conversation


def delete_conversation(db: Session, conversation: Conversation) -> None:
    db.execute(delete(Conversation).where(Conversation.id == conversation.id))
    db.commit()


def touch(db: Session, conversation_id: uuid.UUID) -> None:
    db.execute(
        update(Conversation).where(Conversation.id == conversation_id).values(updated_at=func.now())
    )


def recent_history(db: Session, conversation_id: uuid.UUID) -> list[HistoryTurn]:
    rows = db.execute(
        select(Message.role, Message.content)
        .where(Message.conversation_id == conversation_id, Message.status == "complete")
        .order_by(Message.created_at.desc())
        .limit(HISTORY_MESSAGES)
    ).all()
    return [HistoryTurn(role, content) for role, content in reversed(rows)]


def add_message(
    db: Session,
    *,
    conversation_id: uuid.UUID,
    org_id: uuid.UUID,
    role: str,
    content: str,
    status: str = "complete",
    model: str | None = None,
    retrieval_meta: dict[str, Any] | None = None,
    citations: list[Source] | None = None,
) -> Message:
    message = Message(
        conversation_id=conversation_id,
        organization_id=org_id,
        role=role,
        content=content,
        status=status,
        model=model,
        retrieval_meta=retrieval_meta,
    )
    db.add(message)
    db.flush()
    if citations:
        db.execute(
            insert(MessageCitation),
            [
                {
                    "message_id": message.id,
                    "chunk_id": s.chunk.chunk_id,
                    "document_id": s.chunk.document_id,
                    "source_number": s.number,
                    "document_title": s.chunk.document_title,
                    "page_number": s.chunk.page_number,
                    "snippet": s.chunk.content[:SNIPPET_CHARS],
                    "similarity": round(s.chunk.similarity, 4),
                }
                for s in citations
            ],
        )
    touch(db, conversation_id)
    return message


def message_out(message: Message, citations: list[MessageCitation]) -> MessageOut:
    meta = message.retrieval_meta or {}
    return MessageOut(
        id=message.id,
        role=message.role,
        content=message.content,
        status=message.status,
        outcome=meta.get("outcome"),
        created_at=message.created_at,
        citations=[CitationOut.model_validate(c) for c in citations],
    )


def list_messages(db: Session, conversation_id: uuid.UUID) -> list[MessageOut]:
    messages = list(
        db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at, Message.role.desc())
        )
    )
    by_message: dict[uuid.UUID, list[MessageCitation]] = {}
    if messages:
        for citation in db.scalars(
            select(MessageCitation)
            .where(MessageCitation.message_id.in_([m.id for m in messages]))
            .order_by(MessageCitation.source_number)
        ):
            by_message.setdefault(citation.message_id, []).append(citation)
    return [message_out(m, by_message.get(m.id, [])) for m in messages]


def citations_for(db: Session, message_id: uuid.UUID) -> list[MessageCitation]:
    return list(
        db.scalars(
            select(MessageCitation)
            .where(MessageCitation.message_id == message_id)
            .order_by(MessageCitation.source_number)
        )
    )
