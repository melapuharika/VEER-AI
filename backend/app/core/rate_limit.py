"""Rate limiting abstraction with in-memory and optional Redis backends.

Single-instance deployments default to InMemorySlidingWindowRateLimiter.
Multi-instance deployments can set RATE_LIMIT_BACKEND=redis and REDIS_URL to use
an atomic Lua sliding-window counter with optional safe fallback to memory.
"""

from __future__ import annotations

import importlib
import math
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass
from typing import Any, Protocol

from app.core.config import Settings
from app.core.logging import get_logger

logger = get_logger(__name__)

_SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now_ms = tonumber(ARGV[1])
local window_ms = tonumber(ARGV[2])
local limit = tonumber(ARGV[3])
local member = ARGV[4]

redis.call('ZREMRANGEBYSCORE', key, '-inf', now_ms - window_ms)
local count = redis.call('ZCARD', key)
if count >= limit then
    local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
    local retry_ms = window_ms
    if #oldest >= 2 then
        retry_ms = math.max(1, window_ms - (now_ms - tonumber(oldest[2])))
    end
    return {0, 0, retry_ms}
end

redis.call('ZADD', key, now_ms, member)
redis.call('PEXPIRE', key, window_ms + 1000)
return {1, math.max(0, limit - (count + 1)), 0}
"""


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


class RedisEvalClient(Protocol):
    """Minimal protocol satisfied by redis.Redis clients."""

    def eval(self, script: str, numkeys: int, *keys_and_args: Any) -> Any: ...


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


class RedisSlidingWindowRateLimiter:
    """Atomic Redis Lua sliding-window rate limiter with safe error handling."""

    def __init__(
        self,
        client: RedisEvalClient,
        *,
        key_prefix: str = "veer:rl",
        fallback: RateLimiter | None = None,
    ) -> None:
        self._client = client
        self._key_prefix = key_prefix
        self._fallback = fallback

    def check(self, key: str, *, limit: int, window_seconds: int) -> RateLimitResult:
        now_ms = int(time.time() * 1000)
        window_ms = window_seconds * 1000
        namespaced_key = f"{self._key_prefix}:{key}"
        member = f"{now_ms}:{uuid.uuid4().hex}"

        try:
            raw = self._client.eval(
                _SLIDING_WINDOW_LUA,
                1,
                namespaced_key,
                now_ms,
                window_ms,
                limit,
                member,
            )
            allowed = bool(int(raw[0]))
            remaining = int(raw[1])
            retry_ms = int(raw[2])
            return RateLimitResult(
                allowed=allowed,
                limit=limit,
                remaining=remaining,
                retry_after_seconds=max(1, math.ceil(retry_ms / 1000)) if not allowed else 0,
            )
        except Exception as exc:
            # Never log Redis URLs or credentials.
            logger.warning(
                "redis_rate_limiter_error",
                error_type=type(exc).__name__,
                fallback_enabled=self._fallback is not None,
            )
            if self._fallback is not None:
                return self._fallback.check(key, limit=limit, window_seconds=window_seconds)
            return RateLimitResult(
                allowed=False,
                limit=limit,
                remaining=0,
                retry_after_seconds=max(1, window_seconds),
            )

    def reset(self) -> None:
        if self._fallback is not None:
            self._fallback.reset()


def build_rate_limiter(settings: Settings) -> RateLimiter:
    """Instantiate configured rate limiter without requiring Redis in single-node mode."""
    memory_limiter = InMemorySlidingWindowRateLimiter()
    if settings.rate_limit_backend != "redis":
        return memory_limiter

    if not settings.redis_url:
        logger.warning("redis_url_missing_using_memory_fallback")
        return memory_limiter

    try:
        redis_mod = importlib.import_module("redis")
        client = redis_mod.Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=1.5,
            socket_timeout=1.5,
            health_check_interval=30,
        )
        return RedisSlidingWindowRateLimiter(
            client,
            key_prefix=settings.redis_key_prefix,
            fallback=memory_limiter if settings.rate_limit_fallback_to_memory else None,
        )
    except Exception as exc:
        logger.warning(
            "redis_rate_limiter_init_failed",
            error_type=type(exc).__name__,
            fallback_enabled=settings.rate_limit_fallback_to_memory,
        )
        if settings.rate_limit_fallback_to_memory:
            return memory_limiter
        raise
