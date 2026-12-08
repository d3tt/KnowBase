"""Antarmuka penyedia AI. Kode RAG hanya bergantung pada antarmuka ini, sehingga
penyedia bisa diganti (OpenAI di produksi, versi palsu di tes) tanpa mengubah logika."""

from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Protocol

EMBEDDING_DIMENSIONS = 1536


class AIProviderError(Exception):
    """Gagal memanggil penyedia AI. `retryable` = boleh dicoba lagi (mis. rate limit, timeout)."""

    def __init__(self, message: str, *, retryable: bool = False) -> None:
        super().__init__(message)
        self.retryable = retryable


class EmbeddingProvider(Protocol):
    model: str

    def embed(self, texts: list[str]) -> list[list[float]]: ...


@dataclass
class ChatUsage:
    input_tokens: int = 0
    output_tokens: int = 0


@dataclass
class ChatStream:
    """Hasil streaming: iterasi `deltas` untuk potongan teks; `usage` terisi setelah selesai."""

    deltas: Iterator[str]
    usage: ChatUsage = field(default_factory=ChatUsage)


class ChatProvider(Protocol):
    model: str

    def stream(self, *, instructions: str, prompt: str) -> ChatStream: ...
