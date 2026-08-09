"""Structured logging context and Prometheus timing per update."""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any

import structlog
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Update

from anonbot.logging import hash_user_id
from anonbot.metrics import UPDATE_DURATION, UPDATES_TOTAL


class ObservabilityMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        update_type = "unknown"
        if isinstance(event, Update):
            update_type = event.event_type
        structlog.contextvars.bind_contextvars(update_type=update_type)
        tg_user = data.get("event_from_user")
        if tg_user is not None:
            structlog.contextvars.bind_contextvars(user=hash_user_id(tg_user.id))

        UPDATES_TOTAL.labels(type=update_type).inc()
        started = time.perf_counter()
        try:
            return await handler(event, data)
        finally:
            UPDATE_DURATION.labels(type=update_type).observe(time.perf_counter() - started)
            structlog.contextvars.clear_contextvars()
