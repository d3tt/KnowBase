"""Pembatas laju sederhana (sliding window) di memori proses.

Cukup untuk MVP dengan satu instance API. Bila nanti API dijalankan di beberapa instance,
pindahkan penghitung ke Redis/Postgres supaya batasnya berlaku bersama.
"""

import threading
import time
from collections import defaultdict, deque

from app.core.errors import AppError


class RateLimiter:
    def __init__(self) -> None:
        self._hits: defaultdict[str, deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, key: str, limit: int, window_seconds: float = 60.0) -> None:
        now = time.monotonic()
        with self._lock:
            hits = self._hits[key]
            while hits and hits[0] <= now - window_seconds:
                hits.popleft()
            if len(hits) >= limit:
                retry = max(1, round(hits[0] + window_seconds - now))
                raise AppError(
                    429,
                    "rate_limited",
                    f"Terlalu banyak permintaan. Coba lagi dalam {retry} detik.",
                )
            hits.append(now)
