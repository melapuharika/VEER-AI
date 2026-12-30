"""Rate limiting abstraction with an in-memory sliding-window backend.

Single-instance Phase 1 uses an in-memory sliding window protected by a lock.
Multi-instance deployments should inject a shared Redis-backed RateLimiter
implementing the same protocol without changing route handlers.
"""

from __future__ import annotations

import math
import threading
import time
from collections import deque
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class RateLimitResult:
    allowed: bool
    limit: int
    remaining: int
    retry_after_seconds: int


class RateLimiter(Protocol):
    """Protocol for rate limit enforcement backends."""

    def check(self, key: str, *, limit: int, window_seconds: int) -> RateLimitResult: ...

    def reset(self) -> None: ...


class InMemorySlidingWindowRateLimiter:
    """Thread-safe sliding window rate limiter with bounded stale-key pruning."""

    def __init__(self, max_keys: int = 10_000) -> None:
        self._lock = threading.Lock()
        self._events: dict[str, deque[float]] = {}
        self._max_keys = max_keys
        self._last_prune = time.monotonic()

    def check(self, key: str, *, limit: int, window_seconds: int) -> RateLimitResult:
        now = time.monotonic()
        cutoff = now - window_seconds

        with self._lock:
            # Periodically prune expired buckets to avoid unbounded memory growth.
            if len(self._events) >= self._max_keys or now - self._last_prune > 60.0:
                self._prune(now, max_window=max(window_seconds, 60))

            bucket = self._events.get(key)
            if bucket is None:
                bucket = deque()
                self._events[key] = bucket

            while bucket and bucket[0] <= cutoff:
                bucket.popleft()

            if len(bucket) >= limit:
                retry_after = max(1, math.ceil(window_seconds - (now - bucket[0])))
                return RateLimitResult(
                    allowed=False,
                    limit=limit,
                    remaining=0,
                    retry_after_seconds=retry_after,
                )

            bucket.append(now)
            remaining = max(0, limit - len(bucket))
            return RateLimitResult(
                allowed=True,
                limit=limit,
                remaining=remaining,
                retry_after_seconds=0,
            )

    def _prune(self, now: float, *, max_window: int) -> None:
        cutoff = now - max_window
        stale_keys = [
            key for key, bucket in self._events.items() if not bucket or bucket[-1] <= cutoff
        ]
        for key in stale_keys:
            del self._events[key]
        self._last_prune = now

    def reset(self) -> None:
        with self._lock:
            self._events.clear()
            self._last_prune = time.monotonic()
