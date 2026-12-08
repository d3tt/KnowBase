"""Pembersihan teks hasil ekstraksi PDF.

1. Normalisasi Unicode (NFKC) & spasi.
2. Hapus header/footer yang berulang di banyak halaman (mis. "Dokumen X - Halaman 3").
3. Sambung kata yang terpotong tanda hubung di akhir baris ("karya-\\nwan" -> "karyawan").
4. Gabungkan baris-baris dalam satu paragraf, tetapi pertahankan judul & butir daftar.
"""

import re
import unicodedata
from collections import Counter

from app.modules.ingestion.extract import PageText

_DIGITS = re.compile(r"\d+")
_LIST_START = re.compile("^(\\d+[.)]|[a-zA-Z][.)]|[-\u2022*\u25aa\u25cf\u2013])\\s+")
_PAGE_NUMBER = re.compile(r"(halaman|page|hal\.?)?\s*\d+(\s*(/|dari|of)\s*\d+)?", re.I)
_SPACES = re.compile("[ \\t\u00a0]+")


def _normalize_line(line: str) -> str:
    return _SPACES.sub(" ", line).strip()


def _signature(line: str) -> str:
    """Bentuk baris untuk mendeteksi pengulangan (angka diabaikan: nomor halaman berbeda)."""
    return _DIGITS.sub("#", line.lower())


def _repeated_edge_lines(pages: list[list[str]], edge: int = 3) -> set[str]:
    if len(pages) < 2:
        return set()
    counts: Counter[str] = Counter()
    for lines in pages:
        candidates = {_signature(ln) for ln in lines[:edge] + lines[-edge:] if ln}
        counts.update(candidates)
    threshold = max(2, int(len(pages) * 0.6 + 0.5))
    return {sig for sig, n in counts.items() if n >= threshold}


def _is_heading(line: str) -> bool:
    return (
        len(line) <= 80
        and not line.endswith((".", ",", ";", ":"))
        and (line.isupper() or bool(re.match(r"^\d+(\.\d+)*\.?\s+\S", line)))
    )


def _merge_lines(lines: list[str]) -> str:
    paragraphs: list[str] = []
    current = ""
    for line in lines:
        if not line:
            if current:
                paragraphs.append(current)
                current = ""
            continue
        if _LIST_START.match(line) or _is_heading(line):
            if current:
                paragraphs.append(current)
            current = line
            if _is_heading(line):
                paragraphs.append(current)
                current = ""
            continue
        if current.endswith("-") and line[:1].islower():
            current = current[:-1] + line
        elif current:
            current = f"{current} {line}"
        else:
            current = line
    if current:
        paragraphs.append(current)
    return "\n".join(paragraphs)


def clean_pages(pages: list[PageText]) -> list[PageText]:
    split = [
        [_normalize_line(ln) for ln in unicodedata.normalize("NFKC", p.text).splitlines()]
        for p in pages
    ]
    repeated = _repeated_edge_lines([[ln for ln in lines if ln] for lines in split])
    cleaned: list[PageText] = []
    for page, lines in zip(pages, split, strict=True):
        kept = [ln for ln in lines if not (ln and _signature(ln) in repeated)]
        # baris yang hanya berisi nomor halaman
        kept = [ln for ln in kept if not _PAGE_NUMBER.fullmatch(ln)]
        text = _merge_lines(kept).strip()
        cleaned.append(PageText(page_number=page.page_number, text=text))
    return cleaned
