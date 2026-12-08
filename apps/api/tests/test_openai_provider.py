"""Tes adaptor OpenAI dengan klien tiruan (tanpa jaringan): batching, urutan, dimensi, streaming,
pemetaan error. Panggilan API sungguhan diuji saat deploy (lihat TESTING.md)."""

from types import SimpleNamespace
from typing import Any

import httpx
import openai
import pytest

from app.ai.openai_provider import EMBED_BATCH, OpenAIChat, OpenAIEmbeddings
from app.ai.providers import AIProviderError
from app.core.config import Settings

SETTINGS = Settings(_env_file=None, openai_api_key="sk-test", chat_reasoning_effort="low")


class FakeEmbeddingsAPI:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def create(self, **kwargs: Any) -> Any:
        self.calls.append(kwargs)
        n = len(kwargs["input"])
        # Kembalikan dalam urutan TERBALIK untuk memastikan kode mengurutkan berdasarkan index.
        data = [SimpleNamespace(index=i, embedding=[float(i)] * 3) for i in reversed(range(n))]
        return SimpleNamespace(data=data)


def test_embeddings_are_batched_ordered_and_use_1536_dimensions() -> None:
    api = FakeEmbeddingsAPI()
    provider = OpenAIEmbeddings(SETTINGS, client=SimpleNamespace(embeddings=api))  # type: ignore[arg-type]
    texts = [f"teks {i}" for i in range(EMBED_BATCH + 5)]
    vectors = provider.embed(texts)
    assert len(vectors) == len(texts)
    assert [len(c["input"]) for c in api.calls] == [EMBED_BATCH, 5]
    assert all(
        c["dimensions"] == 1536 and c["model"] == "text-embedding-3-small" for c in api.calls
    )
    assert vectors[0] == [0.0] * 3 and vectors[EMBED_BATCH + 1] == [1.0] * 3


def _error(cls: type[openai.APIStatusError], status: int) -> openai.APIStatusError:
    request = httpx.Request("POST", "https://api.openai.com/v1/x")
    return cls("boom", response=httpx.Response(status, request=request), body=None)


@pytest.mark.parametrize(
    ("exc", "retryable"),
    [
        (_error(openai.RateLimitError, 429), True),
        (_error(openai.InternalServerError, 500), True),
        (_error(openai.AuthenticationError, 401), False),
        (_error(openai.BadRequestError, 400), False),
    ],
)
def test_errors_are_wrapped_without_leaking_details(exc: Exception, retryable: bool) -> None:
    def create(**_: Any) -> Any:
        raise exc

    provider = OpenAIEmbeddings(
        SETTINGS, client=SimpleNamespace(embeddings=SimpleNamespace(create=create))
    )  # type: ignore[arg-type]
    with pytest.raises(AIProviderError) as info:
        provider.embed(["x"])
    assert info.value.retryable is retryable
    assert "boom" not in str(info.value)


def _event(type_: str, **kw: Any) -> Any:
    return SimpleNamespace(type=type_, **kw)


def test_chat_stream_yields_text_and_usage_and_sends_safe_options() -> None:
    calls: list[dict[str, Any]] = []

    def create(**kwargs: Any) -> Any:
        calls.append(kwargs)
        return iter(
            [
                _event("response.created"),
                _event("response.output_text.delta", delta="Cuti "),
                _event("response.output_text.delta", delta="14 hari [1]."),
                _event(
                    "response.completed",
                    response=SimpleNamespace(
                        usage=SimpleNamespace(input_tokens=120, output_tokens=8)
                    ),
                ),
            ]
        )

    chat = OpenAIChat(SETTINGS, client=SimpleNamespace(responses=SimpleNamespace(create=create)))  # type: ignore[arg-type]
    stream = chat.stream(instructions="aturan", prompt="pertanyaan")
    assert "".join(stream.deltas) == "Cuti 14 hari [1]."
    assert (stream.usage.input_tokens, stream.usage.output_tokens) == (120, 8)
    [call] = calls
    assert call["model"] == "gpt-6.2-sol"
    assert call["store"] is False and call["stream"] is True
    assert call["reasoning"] == {"effort": "low"}
    assert call["instructions"] == "aturan" and call["input"] == "pertanyaan"


def test_chat_stream_failure_event_raises() -> None:
    def create(**_: Any) -> Any:
        return iter([_event("response.output_text.delta", delta="Seb"), _event("response.failed")])

    chat = OpenAIChat(SETTINGS, client=SimpleNamespace(responses=SimpleNamespace(create=create)))  # type: ignore[arg-type]
    stream = chat.stream(instructions="", prompt="")
    with pytest.raises(AIProviderError):
        list(stream.deltas)


def test_reasoning_is_omitted_when_not_configured() -> None:
    calls: list[dict[str, Any]] = []

    def create(**kwargs: Any) -> Any:
        calls.append(kwargs)
        return iter([])

    settings = Settings(_env_file=None, openai_api_key="sk-test")
    chat = OpenAIChat(settings, client=SimpleNamespace(responses=SimpleNamespace(create=create)))  # type: ignore[arg-type]
    list(chat.stream(instructions="", prompt="").deltas)
    assert calls[0]["reasoning"] is openai.omit


def test_model_names_come_from_settings() -> None:
    settings = Settings(
        _env_file=None, chat_model="gpt-6-luna", embedding_model="text-embedding-3-large"
    )
    assert (
        settings.chat_model == "gpt-6-luna" and settings.embedding_model == "text-embedding-3-large"
    )
