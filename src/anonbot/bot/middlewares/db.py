"""Opens a DB session per update and wires the service layer."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware, Bot
from aiogram.types import TelegramObject
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from anonbot.bot.deps import Services
from anonbot.config import Settings
from anonbot.db.base import session_scope
from anonbot.db.repositories.messages import MessageRepository
from anonbot.db.repositories.reports import ReportRepository
from anonbot.db.repositories.threads import ThreadRepository
from anonbot.db.repositories.users import UserRepository
from anonbot.services.moderation import ModerationService
from anonbot.services.ratelimit import RateLimiter
from anonbot.services.relay import RelayService
from anonbot.services.thread_service import ThreadService
from anonbot.services.user_service import UserService


class DatabaseMiddleware(BaseMiddleware):
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
        settings: Settings,
        limiter: RateLimiter,
    ) -> None:
        self._session_factory = session_factory
        self._settings = settings
        self._limiter = limiter

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        bot: Bot = data["bot"]
        async with session_scope(self._session_factory) as session:
            users = UserRepository(session)
            threads = ThreadRepository(session)
            messages = MessageRepository(session)
            reports = ReportRepository(session)
            data["session"] = session
            data["svc"] = Services(
                users=UserService(users),
                threads=ThreadService(threads, messages),
                relay=RelayService(bot, self._settings, messages, self._limiter),
                moderation=ModerationService(self._settings, reports, users),
                user_repo=users,
                thread_repo=threads,
                message_repo=messages,
                report_repo=reports,
            )
            data["limiter"] = self._limiter
            data["settings"] = self._settings
            return await handler(event, data)
