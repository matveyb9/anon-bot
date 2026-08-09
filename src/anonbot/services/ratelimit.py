"""Redis-backed rate limiting and duplicate detection."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from redis.asyncio import Redis


@dataclass(frozen=True, slots=True)
class LimitResult:
    """Outcome of a rate-limit check."""

    allowed: bool
    retry_after: int = 0


class RateLimiter:
    """Fixed-window counters. Cheap, predictable, good enough for chat traffic."""

    def __init__(self, redis: Redis, namespace: str = "rl") -> None:
        self._redis = redis
        self._ns = namespace

    async def hit(self, key: str, limit: int, window_seconds: int) -> LimitResult:
        """Count one event against ``key`` and report whether it is allowed."""
        redis_key = f"{self._ns}:{key}"
        pipe = self._redis.pipeline()
        pipe.incr(redis_key)
        pipe.expire(redis_key, window_seconds, nx=True)
        counter, _ = await pipe.execute()
        if int(counter) <= limit:
            return LimitResult(allowed=True)
        ttl = await self._redis.ttl(redis_key)
        return LimitResult(allowed=False, retry_after=max(int(ttl), 1))

    async def peek(self, key: str) -> int:
        value = await self._redis.get(f"{self._ns}:{key}")
        return int(value) if value else 0

    async def remember_content(self, key: str, content: str, window_seconds: int) -> bool:
        """Return ``True`` if this exact content was already seen within the window."""
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()[:32]
        redis_key = f"{self._ns}:dup:{key}:{digest}"
        stored = await self._redis.set(redis_key, "1", ex=window_seconds, nx=True)
        return not bool(stored)
