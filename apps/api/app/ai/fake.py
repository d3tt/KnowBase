"""Penyedia AI PALSU untuk development & tes tanpa internet. Dilarang di production.

* `FakeEmbeddings`: vektor "bag of words" yang di-hash (deterministik). Teks dengan kata-kata
  yang mirip menghasilkan vektor yang mirip, cukup untuk menguji alur pencarian.
* `FakeChat`: menjawab secara ekstraktif dari sumber paling relevan, lengkap dengan [n].
"""

import hashlib
import math
import re
from collections.abc import Iterator

from app.ai.providers import EMBEDDING_DIMENSIONS, ChatStream, ChatUsage

_WORD = re.compile(r"[a-z0-9]+")
_STOP = {
    "yang",
    "dan",
    "di",
    "ke",
    "dari",
    "untuk",
    "dengan",
    "atau",
    "pada",
    "adalah",
    "ini",
    "itu",
    "apa",
    "berapa",
    "bagaimana",
    "kapan",
    "siapa",
    "the",
    "a",
    "of",
    "to",
    "is",
    "per",
    "dalam",
    "oleh",
    "akan",
    "dapat",
    "harus",
    "wajib",
    "saya",
    "kami",
    "perusahaan",
}


def _tokens(text: str) -> list[str]:
    words = [w for w in _WORD.findall(text.lower()) if w not in _STOP and len(w) > 1]
    # Normalisasi imbuhan sederhana agar "cutinya"/"cuti" dianggap sama.
    return [re.sub(r"(nya|kah|lah)$", "", w) or w for w in words]


class FakeEmbeddings:
    model = "fake-embedding"

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * EMBEDDING_DIMENSIONS
        for token in _tokens(text):
            h = int(hashlib.md5(token.encode(), usedforsecurity=False).hexdigest(), 16)
            vec[h % EMBEDDING_DIMENSIONS] += 1.0 if (h >> 20) & 1 else -1.0
        norm = math.sqrt(sum(v * v for v in vec)) or 1.0
        return [v / norm for v in vec]


_SOURCE = re.compile(r'<sumber nomor="(\d+)"[^>]*>(.*?)</sumber>', re.S)


class FakeChat:
    model = "fake-chat"

    def stream(self, *, instructions: str, prompt: str) -> ChatStream:
        head, _, question = prompt.rpartition("PERTANYAAN:")
        q_tokens = set(_tokens(question))
        best: tuple[int, int, str] | None = None
        for match in _SOURCE.finditer(head):
            number, body = int(match.group(1)), match.group(2)
            for sentence in re.split(r"(?<=[.!?])\s+", body):
                score = len(q_tokens & set(_tokens(sentence)))
                if score and (best is None or score > best[0]):
                    best = (score, number, sentence.strip())
        if best is None or best[0] < 2:
            answer = "TIDAK_CUKUP_INFORMASI"
        else:
            answer = f"Berdasarkan dokumen, {best[2]} [{best[1]}]"

        def deltas() -> Iterator[str]:
            for i in range(0, len(answer), 12):
                yield answer[i : i + 12]

        return ChatStream(deltas=deltas(), usage=ChatUsage(len(prompt) // 4, len(answer) // 4))
