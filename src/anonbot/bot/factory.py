"""Bot / dispatcher construction and wiring."""

from __future__ import annotations

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.redis import RedisStorage
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from anonbot.bot.handlers import admin, errors, relay, start, threads
from anonbot.bot.handlers import settings as settings_handlers
from anonbot.bot.middlewares.db import DatabaseMiddleware
from anonbot.bot.middlewares.observability import ObservabilityMiddleware
from anonbot.bot.middlewares.throttle import ThrottleMiddleware
from anonbot.bot.middlewares.user import UserMiddleware
from anonbot.config import Settings
from anonbot.services.ratelimit import RateLimiter


def create_bot(settings: Settings) -> Bot:
    return Bot(
        token=settings.bot_token.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML, link_preview_is_disabled=True),
    )


def create_dispatcher(
    settings: Settings,
    session_factory: async_sessionmaker[AsyncSession],
    redis: Redis,
) -> Dispatcher:
    """Build a dispatcher with middlewares and routers wired in a safe order."""
    limiter = RateLimiter(redis)
    dispatcher = Dispatcher(storage=RedisStorage(redis), settings=settings)

    dispatcher.update.outer_middleware(ObservabilityMiddleware())
    dispatcher.update.outer_middleware(ThrottleMiddleware(limiter, settings))

    # Outer, so that `settings` / `user` are available to filters too.
    for observer in (dispatcher.message, dispatcher.callback_query):
        observer.outer_middleware(DatabaseMiddleware(session_factory, settings, limiter))
        observer.outer_middleware(UserMiddleware())

    dispatcher.include_routers(
        errors.router,
        admin.router,
        start.router,
        threads.router,
        settings_handlers.router,
        relay.router,  # catch-all: must stay last
    )
    return dispatcher
