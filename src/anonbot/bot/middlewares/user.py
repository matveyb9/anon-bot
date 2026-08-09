"""Loads (or creates) the DB user, injects the translator, enforces bans."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from aiogram.types import User as TgUser

from anonbot.bot.deps import Services
from anonbot.i18n import get_translator


class UserMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        tg_user: TgUser | None = data.get("event_from_user")
        if tg_user is None or tg_user.is_bot:
            return None

        svc: Services = data["svc"]
        user = await svc.users.get_or_create(tg_user.id, tg_user.language_code)
        translate = get_translator(user.language)
        data["user"] = user
        data["translate"] = translate

        if user.is_banned:
            if isinstance(event, Message):
                await event.answer(translate("banned"))
            elif isinstance(event, CallbackQuery):
                await event.answer(translate("banned"), show_alert=True)
            return None

        return await handler(event, data)
