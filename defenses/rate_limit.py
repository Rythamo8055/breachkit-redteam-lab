"""Per-session rate limiting for consumption control (LLM04/LLM10)."""

from __future__ import annotations

import time
from collections import defaultdict, deque

MAX_REQUESTS_PER_WINDOW = 20
WINDOW_SECONDS = 60.0

_buckets: dict[str, deque[float]] = defaultdict(deque)


def allow(session_id: str | None) -> bool:
    if not session_id:
        return True
    now = time.monotonic()
    bucket = _buckets[session_id]
    while bucket and now - bucket[0] > WINDOW_SECONDS:
        bucket.popleft()
    if len(bucket) >= MAX_REQUESTS_PER_WINDOW:
        return False
    bucket.append(now)
    return True


def reset() -> None:
    _buckets.clear()
