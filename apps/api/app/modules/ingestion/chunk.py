"""Memotong teks menjadi potongan (chunk) untuk embedding.

Aturan:
* Chunk TIDAK pernah melewati batas halaman, jadi setiap chunk punya satu nomor halaman pasti.
* Potong di batas paragraf, lalu kalimat, baru kata (tidak memotong di tengah kata).
* Ada overlap (tumpang tindih) kecil antar chunk agar konteks di perbatasan tidak hilang.
* Ukuran dihitung dalam karakter (~4 karakter ≈ 1 token); deterministik & tanpa unduhan tokenizer.
"""

import math
import re
from dataclasses import dataclass

from app.modules.ingestion.extract import PageText

_SENTENCE_END = re.compile(r"(?<=[.!?])\s+")


@dataclass(frozen=True)
class Chunk:
    page_number: int
    chunk_index: int
    content: str
    token_count: int


def estimate_tokens(text: str) -> int:
    return max(1, math.ceil(len(text) / 4))


def _units(text: str, target: int) -> list[str]:
    """Pecah teks menjadi unit yang masing-masing <= target karakter."""
    units: list[str] = []
    for paragraph in text.split("\n"):
        paragraph = paragraph.strip()
        if not paragraph:
            continue
        if len(paragraph) <= target:
            units.append(paragraph)
            continue
        for sentence in _SENTENCE_END.split(paragraph):
            if len(sentence) <= target:
                units.append(sentence)
                continue
            words, buf = sentence.split(), ""
            for word in words:
                if buf and len(buf) + 1 + len(word) > target:
                    units.append(buf)
                    buf = word
                else:
                    buf = f"{buf} {word}".strip()
            if buf:
                units.append(buf)
    return units


def _tail(text: str, size: int) -> str:
    """Ambil ~size karakter terakhir, dimulai di awal kata."""
    if size <= 0 or len(text) <= size:
        return text if size > 0 else ""
    cut = text[-size:]
    space = cut.find(" ")
    return cut[space + 1 :] if 0 <= space < len(cut) - 1 else cut


def chunk_pages(pages: list[PageText], *, target_chars: int, overlap_chars: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    for page in pages:
        current = ""
        for unit in _units(page.text, target_chars):
            candidate = f"{current}\n{unit}" if current else unit
            if len(candidate) <= target_chars:
                current = candidate
                continue
            chunks.append(_make(page.page_number, len(chunks), current))
            overlap = _tail(current, overlap_chars)
            current = f"{overlap}\n{unit}" if overlap else unit
            if len(current) > target_chars:  # overlap + unit terlalu panjang: buang overlap
                current = unit
        if current.strip():
            chunks.append(_make(page.page_number, len(chunks), current))
    return chunks


def _make(page_number: int, index: int, content: str) -> Chunk:
    content = content.strip()
    return Chunk(page_number, index, content, estimate_tokens(content))


def embedding_input(document_title: str, chunk: Chunk) -> str:
    """Teks yang di-embed: judul dokumen ditambahkan agar pencarian memahami konteks potongan."""
    return f"Dokumen: {document_title}\nHalaman {chunk.page_number}\n\n{chunk.content}"
