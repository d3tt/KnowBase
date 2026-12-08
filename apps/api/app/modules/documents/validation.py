"""Validasi file PDF yang diunggah, sebelum disimpan."""

import hashlib
from dataclasses import dataclass

import pymupdf

from app.core.errors import AppError

PDF_MAGIC = b"%PDF-"


@dataclass(frozen=True)
class ValidatedPdf:
    data: bytes
    sha256: str
    page_count: int


def validate_pdf(data: bytes, *, filename: str, max_bytes: int, max_pages: int) -> ValidatedPdf:
    if not filename.lower().endswith(".pdf"):
        raise AppError(415, "unsupported_file_type", "Saat ini hanya file PDF yang didukung.")
    if len(data) == 0:
        raise AppError(400, "empty_file", "File kosong.")
    if len(data) > max_bytes:
        raise AppError(
            413, "file_too_large", f"Ukuran file melebihi batas {max_bytes // (1024 * 1024)} MB."
        )
    # Cek "magic bytes": isi file benar-benar PDF, bukan file lain yang diganti namanya.
    if not data[:1024].lstrip().startswith(PDF_MAGIC):
        raise AppError(415, "invalid_pdf", "File bukan PDF yang valid.")
    try:
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            if doc.needs_pass:
                raise AppError(
                    422,
                    "encrypted_pdf",
                    "PDF dilindungi password. Hapus proteksinya lalu unggah ulang.",
                )
            page_count = doc.page_count
    except AppError:
        raise
    except Exception as exc:
        raise AppError(415, "invalid_pdf", "File PDF rusak atau tidak bisa dibaca.") from exc
    if page_count == 0:
        raise AppError(422, "empty_pdf", "PDF tidak memiliki halaman.")
    if page_count > max_pages:
        raise AppError(422, "too_many_pages", f"PDF melebihi batas {max_pages} halaman.")
    return ValidatedPdf(data=data, sha256=hashlib.sha256(data).hexdigest(), page_count=page_count)


def clean_title(filename: str) -> str:
    base = filename.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    if base.lower().endswith(".pdf"):
        base = base[:-4]
    title = " ".join(base.replace("_", " ").split())
    return (title or "Dokumen tanpa judul")[:255]


def safe_filename(filename: str) -> str:
    base = filename.rsplit("/", 1)[-1].rsplit("\\", 1)[-1].strip()
    cleaned = "".join(ch for ch in base if ch.isprintable() and ch not in '<>:"|?*')
    return (cleaned or "dokumen.pdf")[:255]
