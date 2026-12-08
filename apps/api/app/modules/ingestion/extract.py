"""Ekstraksi teks per halaman dari PDF (PyMuPDF), menjaga nomor halaman."""

from dataclasses import dataclass

import pymupdf


@dataclass(frozen=True)
class PageText:
    page_number: int  # mulai dari 1
    text: str


def extract_pages(data: bytes) -> list[PageText]:
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        # sort=True: urutkan blok teks dari atas ke bawah, kiri ke kanan (urutan baca alami).
        return [
            PageText(page_number=i + 1, text=page.get_text("text", sort=True))
            for i, page in enumerate(doc)
        ]
