import logging
from collections.abc import Iterator
from typing import Any

import openai
from openai import OpenAI

from app.ai.providers import EMBEDDING_DIMENSIONS, AIProviderError, ChatStream, ChatUsage
from app.core.config import Settings

logger = logging.getLogger("knowbase.ai")

EMBED_BATCH = 96


def _client(settings: Settings) -> OpenAI:
    if settings.openai_api_key is None:
        raise RuntimeError("OPENAI_API_KEY belum diatur.")
    return OpenAI(
        api_key=settings.openai_api_key.get_secret_value(),
        timeout=settings.openai_timeout_seconds,
        max_retries=2,  # SDK otomatis mengulang untuk 429/5xx dengan backoff
    )


def _wrap(exc: Exception) -> AIProviderError:
    retryable = isinstance(
        exc,
        openai.RateLimitError
        | openai.APITimeoutError
        | openai.APIConnectionError
        | openai.InternalServerError,
    )
    logger.warning("OpenAI error (%s): %s", type(exc).__name__, exc)
    return AIProviderError("Layanan AI sedang bermasalah. Coba lagi.", retryable=retryable)


class OpenAIEmbeddings:
    def __init__(self, settings: Settings, client: OpenAI | None = None) -> None:
        self.model = settings.embedding_model
        self._client = client or _client(settings)

    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for start in range(0, len(texts), EMBED_BATCH):
            batch = texts[start : start + EMBED_BATCH]
            try:
                res = self._client.embeddings.create(
                    model=self.model, input=batch, dimensions=EMBEDDING_DIMENSIONS
                )
            except openai.OpenAIError as exc:
                raise _wrap(exc) from exc
            ordered = sorted(res.data, key=lambda d: d.index)
            vectors.extend(list(d.embedding) for d in ordered)
        return vectors


class OpenAIChat:
    def __init__(self, settings: Settings, client: OpenAI | None = None) -> None:
        self.model = settings.chat_model
        self._settings = settings
        self._client = client or _client(settings)

    def stream(self, *, instructions: str, prompt: str) -> ChatStream:
        usage = ChatUsage()
        effort = self._settings.chat_reasoning_effort
        reasoning: Any = {"effort": effort} if effort else openai.omit
        try:
            events = self._client.responses.create(
                model=self.model,
                instructions=instructions,
                input=prompt,
                max_output_tokens=self._settings.chat_max_output_tokens,
                store=False,  # jangan simpan percakapan di sisi OpenAI
                stream=True,
                reasoning=reasoning,
            )
        except openai.OpenAIError as exc:
            raise _wrap(exc) from exc

        def deltas() -> Iterator[str]:
            try:
                for event in events:
                    if event.type == "response.output_text.delta":
                        yield event.delta
                    elif event.type == "response.completed" and event.response.usage:
                        usage.input_tokens = event.response.usage.input_tokens
                        usage.output_tokens = event.response.usage.output_tokens
                    elif event.type in ("response.failed", "error"):
                        raise AIProviderError("Model gagal menghasilkan jawaban.", retryable=True)
            except openai.OpenAIError as exc:
                raise _wrap(exc) from exc

        return ChatStream(deltas=deltas(), usage=usage)
