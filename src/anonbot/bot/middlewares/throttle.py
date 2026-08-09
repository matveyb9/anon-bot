"""Coarse per-user update throttling (outer middleware)."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update
from aiogram.types import User as TgUser

from anonbot.config import Settings
from anonbot.logging import get_logger, hash_user_id
from anonbot.metrics import THROTTLED
from anonbot.services.ratelimit import RateLimiter

logger = get_logger(__name__)


class ThrottleMiddleware(BaseMiddleware):
    """Drops updates from users flooding the bot, silently after the first warning."""

    def __init__(self, limiter: RateLimiter, settings: Settings) -> None:
        self._limiter = limiter
        self._settings = settings

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        if tg_user is None:
            return await handler(event, data)

        result = await self._limiter.hit(
            f"upd:{tg_user.id}",
            self._settings.throttle_updates,
            self._settings.throttle_window_seconds,
        )
        if result.allowed:
            return await handler(event, data)

        THROTTLED.inc()
        logger.info("throttle.dropped", user=hash_user_id(tg_user.id))
        if isinstance(event, Update) and event.message is not None:
            notice = await self._limiter.hit(f"upd:notice:{tg_user.id}", 1, 60)
            if notice.allowed:
                await event.message.answer(f"\u23f3 {result.retry_after}s")
        return None
