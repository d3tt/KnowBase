"""Memilih penyedia AI berdasarkan konfigurasi (`AI_PROVIDER`)."""

from app.ai.fake import FakeChat, FakeEmbeddings
from app.ai.providers import ChatProvider, EmbeddingProvider
from app.core.config import Settings


def build_providers(settings: Settings) -> tuple[EmbeddingProvider, ChatProvider] | None:
    """Kembalikan (embedding, chat), atau None bila AI belum dikonfigurasi (mis. key kosong)."""
    if settings.ai_provider == "fake":
        return FakeEmbeddings(), FakeChat()
    if settings.openai_api_key is None:
        return None
    from app.ai.openai_provider import OpenAIChat, OpenAIEmbeddings

    return OpenAIEmbeddings(settings), OpenAIChat(settings)
