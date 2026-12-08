"""Validasi sitasi: hanya nomor sumber yang BENAR-BENAR dikirim ke model yang boleh muncul.

Model bisa saja menulis [7] padahal hanya ada 5 sumber. Nomor seperti itu dihapus dari jawaban
dan tidak disimpan, jadi sitasi yang tampil ke pengguna tidak mungkin dikarang.
"""

import logging
import re
from dataclasses import dataclass

logger = logging.getLogger("knowbase.citations")

_MARKER = re.compile(r"\[(\d+(?:\s*,\s*\d+)*)\]")


@dataclass(frozen=True)
class CitationCheck:
    text: str
    cited: list[int]  # nomor valid, urut kemunculan pertama
    invalid: list[int]


def validate_citations(answer: str, valid_numbers: set[int]) -> CitationCheck:
    cited: list[int] = []
    invalid: list[int] = []

    def replace(match: re.Match[str]) -> str:
        kept: list[int] = []
        for raw in match.group(1).split(","):
            n = int(raw.strip())
            if n in valid_numbers:
                if n not in kept:
                    kept.append(n)
                if n not in cited:
                    cited.append(n)
            elif n not in invalid:
                invalid.append(n)
        return "".join(f"[{n}]" for n in kept)

    text = _MARKER.sub(replace, answer)
    text = re.sub(r"[ \t]+([.,;:!?])", r"\1", text)  # rapikan spasi sisa penanda yang dibuang
    text = re.sub(r"[ \t]{2,}", " ", text).strip()
    if invalid:
        logger.warning("Sitasi tidak valid dibuang: %s (valid: %s)", invalid, sorted(valid_numbers))
    return CitationCheck(text=text, cited=cited, invalid=invalid)
