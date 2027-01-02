"""Unit tests for optional Redis sliding-window rate limiter (Task 3.6)."""

from __future__ import annotations

import threading
import time
from typing import Any

import pytest
from app.core.config import Settings
from app.core.rate_limit import (
    InMemorySlidingWindowRateLimiter,
    RedisSlidingWindowRateLimiter,
)
from pydantic import ValidationError


class FakeRedisEvalClient:
    """Thread-safe test double implementing the atomic sliding-window Lua contract."""

    def __init__(self, *, fail: bool = False) -> None:
        self.fail = fail
        self._lock = threading.Lock()
        self._store: dict[str, list[tuple[int, str]]] = {}

    def eval(self, _script: str, numkeys: int, *keys_and_args: Any) -> list[int]:
        if self.fail:
            raise ConnectionError("redis connection refused")
        assert numkeys == 1
        key = str(keys_and_args[0])
        now_ms = int(keys_and_args[1])
        window_ms = int(keys_and_args[2])
        limit = int(keys_and_args[3])
        member = str(keys_and_args[4])

        with self._lock:
            items = [(ts, m) for ts, m in self._store.get(key, []) if ts > now_ms - window_ms]
            if len(items) >= limit:
                oldest_ts = min(ts for ts, _ in items)
                retry_ms = max(1, window_ms - (now_ms - oldest_ts))
                self._store[key] = items
                return [0, 0, retry_ms]
            items.append((now_ms, member))
            self._store[key] = items
            return [1, max(0, limit - len(items)), 0]


@pytest.mark.unit
def test_redis_rate_limiter_sliding_window_and_concurrency() -> None:
    fake = FakeRedisEvalClient()
    limiter = RedisSlidingWindowRateLimiter(fake, key_prefix="test:rl")

    results: list[bool] = []
    lock = threading.Lock()

    def _hit() -> None:
        res = limiter.check("ip:abc", limit=3, window_seconds=60)
        with lock:
            results.append(res.allowed)

    threads = [threading.Thread(target=_hit) for _ in range(10)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert results.count(True) == 3
    assert results.count(False) == 7

    denied = limiter.check("ip:abc", limit=3, window_seconds=60)
    assert denied.allowed is False
    assert denied.remaining == 0
    assert denied.retry_after_seconds >= 1


@pytest.mark.unit
def test_redis_rate_limiter_failure_fallback_and_fail_closed() -> None:
    broken = FakeRedisEvalClient(fail=True)

    # With memory fallback, continues enforcing locally.
    fallback_limiter = RedisSlidingWindowRateLimiter(
        broken,
        fallback=InMemorySlidingWindowRateLimiter(),
    )
    assert fallback_limiter.check("k1", limit=1, window_seconds=60).allowed is True
    assert fallback_limiter.check("k1", limit=1, window_seconds=60).allowed is False

    # Without fallback, fails closed safely.
    closed_limiter = RedisSlidingWindowRateLimiter(broken, fallback=None)
    closed = closed_limiter.check("k1", limit=5, window_seconds=30)
    assert closed.allowed is False
    assert closed.retry_after_seconds == 30


@pytest.mark.unit
def test_in_memory_rate_limiter_expiry() -> None:
    limiter = InMemorySlidingWindowRateLimiter()
    assert limiter.check("exp", limit=1, window_seconds=1).allowed is True
    assert limiter.check("exp", limit=1, window_seconds=1).allowed is False
    time.sleep(1.05)
    assert limiter.check("exp", limit=1, window_seconds=1).allowed is True


@pytest.mark.unit
def test_redis_config_validation() -> None:
    with pytest.raises(ValidationError):
        Settings(environment="development", rate_limit_backend="redis", redis_url=None)
    with pytest.raises(ValidationError):
        Settings(
            environment="development",
            rate_limit_backend="redis",
            redis_url="http://localhost:6379/0",
        )
    valid = Settings(
        environment="development",
        rate_limit_backend="redis",
        redis_url="redis://127.0.0.1:6379/0",
    )
    assert valid.rate_limit_backend == "redis"
