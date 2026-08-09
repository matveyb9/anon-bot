from __future__ import annotations

from anonbot.services.ratelimit import RateLimiter


async def test_limit_allows_up_to_limit_then_blocks(limiter: RateLimiter) -> None:
    for _ in range(3):
        assert (await limiter.hit("k", 3, 60)).allowed

    blocked = await limiter.hit("k", 3, 60)
    assert not blocked.allowed
    assert 0 < blocked.retry_after <= 60


async def test_limits_are_isolated_per_key(limiter: RateLimiter) -> None:
    assert (await limiter.hit("a", 1, 60)).allowed
    assert (await limiter.hit("b", 1, 60)).allowed
    assert not (await limiter.hit("a", 1, 60)).allowed


async def test_duplicate_content_is_detected_once(limiter: RateLimiter) -> None:
    assert not await limiter.remember_content("u1", "hello", 60)
    assert await limiter.remember_content("u1", "hello", 60)
    assert not await limiter.remember_content("u1", "different", 60)
    assert not await limiter.remember_content("u2", "hello", 60)
