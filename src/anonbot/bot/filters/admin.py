"""Admin-only filter."""

from __future__ import annotations

from aiogram.filters import BaseFilter
from aiogram.types import Message

from anonbot.config import Settings


class IsAdmin(BaseFilter):
    async def __call__(self, message: Message, settings: Settings) -> bool:
        return message.from_user is not None and settings.is_admin(message.from_user.id)
