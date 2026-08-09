"""Process entry points: polling for development, webhook for production."""

from __future__ import annotations

import asyncio
import contextlib
import signal
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from aiogram import Bot, Dispatcher
from aiogram.exceptions import TelegramAPIError
from aiogram.types import BotCommand
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from redis.asyncio import Redis

from anonbot.bot.factory import create_bot, create_dispatcher
from anonbot.config import Settings, get_settings
from anonbot.db.base import create_engine, create_session_factory
from anonbot.logging import get_logger, setup_logging
from anonbot.services.retention import retention_loop

logger = get_logger(__name__)


class ConfigurationError(RuntimeError):
    """Fatal, non-retryable configuration problem."""


COMMANDS = [
    BotCommand(command="start", description="Start / my anonymous link"),
    BotCommand(command="link", description="My anonymous link"),
    BotCommand(command="settings", description="Settings"),
    BotCommand(command="cancel", description="Leave the current conversation"),
    BotCommand(command="help", description="How it works"),
    BotCommand(command="delete_me", description="Erase all my data"),
]


@asynccontextmanager
async def build_app(settings: Settings) -> AsyncIterator[tuple[Bot, Dispatcher]]:
    """Create every resource the bot needs and dispose of it on exit."""
    engine = create_engine(settings.database_url, echo=settings.db_echo)
    session_factory = create_session_factory(engine)
    redis: Redis = Redis.from_url(settings.redis_url, decode_responses=True)
    bot = create_bot(settings)
    dispatcher = create_dispatcher(settings, session_factory, redis)

    me = await bot.get_me()
    dispatcher["bot_username"] = settings.bot_username or me.username
    await bot.set_my_commands(COMMANDS)

    retention_task = asyncio.create_task(
        retention_loop(
            session_factory,
            settings.message_retention_days,
            settings.retention_interval_seconds,
        ),
        name="retention",
    )
    logger.info("startup", mode=settings.mode, bot=me.username)
    try:
        yield bot, dispatcher
    finally:
        retention_task.cancel()
        await asyncio.gather(retention_task, return_exceptions=True)
        await bot.session.close()
        await redis.aclose()
        await engine.dispose()
        logger.info("shutdown")


async def _metrics_handler(request: web.Request) -> web.Response:
    del request
    return web.Response(body=generate_latest(), content_type=CONTENT_TYPE_LATEST.split(";")[0])


async def _health_handler(request: web.Request) -> web.Response:
    del request
    return web.json_response({"status": "ok"})


def create_web_app(settings: Settings, bot: Bot, dispatcher: Dispatcher) -> web.Application:
    app = web.Application()
    app.router.add_get("/healthz", _health_handler)
    if settings.metrics_enabled:
        app.router.add_get("/metrics", _metrics_handler)
    SimpleRequestHandler(
        dispatcher=dispatcher,
        bot=bot,
        secret_token=(
            settings.webhook_secret.get_secret_value() if settings.webhook_secret else None
        ),
    ).register(app, path=settings.webhook_path)
    setup_application(app, dispatcher, bot=bot)
    return app


async def run_polling(settings: Settings) -> None:
    async with build_app(settings) as (bot, dispatcher):
        await bot.delete_webhook(drop_pending_updates=False)
        await dispatcher.start_polling(bot, allowed_updates=dispatcher.resolve_used_update_types())


async def run_webhook(settings: Settings) -> None:
    async with build_app(settings) as (bot, dispatcher):
        try:
            await bot.set_webhook(
                url=settings.webhook_url,
                secret_token=(
                    settings.webhook_secret.get_secret_value() if settings.webhook_secret else None
                ),
                allowed_updates=dispatcher.resolve_used_update_types(),
                drop_pending_updates=False,
            )
        except TelegramAPIError as exc:
            raise ConfigurationError(
                f"Telegram rejected the webhook url {settings.webhook_url!r}: {exc}"
            ) from exc
        runner = web.AppRunner(create_web_app(settings, bot, dispatcher))
        await runner.setup()
        site = web.TCPSite(runner, host=settings.web_host, port=settings.web_port)
        await site.start()
        logger.info("webhook.listening", host=settings.web_host, port=settings.web_port)
        try:
            await asyncio.Event().wait()
        finally:
            await runner.cleanup()


async def run_until_signal(settings: Settings) -> None:
    """Run the bot, treating SIGTERM/SIGINT as a request to shut down cleanly."""
    entrypoint = run_webhook if settings.mode == "webhook" else run_polling
    task = asyncio.create_task(entrypoint(settings), name="anonbot")
    loop = asyncio.get_running_loop()
    signals = (signal.SIGINT, signal.SIGTERM)
    for sig in signals:
        with contextlib.suppress(NotImplementedError):
            loop.add_signal_handler(sig, task.cancel)
    try:
        with contextlib.suppress(asyncio.CancelledError):
            await task
    finally:
        for sig in signals:
            with contextlib.suppress(NotImplementedError):
                loop.remove_signal_handler(sig)


def main() -> None:
    settings = get_settings()
    setup_logging(settings.log_level, settings.log_json)
    try:
        asyncio.run(run_until_signal(settings))
    except ConfigurationError as exc:
        logger.error("fatal", error=str(exc))
        raise SystemExit(1) from exc
    except (KeyboardInterrupt, SystemExit):
        logger.info("interrupted")
