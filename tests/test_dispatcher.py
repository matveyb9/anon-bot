"""End-to-end dispatcher tests: real routers, middlewares and DI, fake Telegram."""

from __future__ import annotations

from collections.abc import AsyncIterator
from datetime import UTC, datetime
from typing import Any

import pytest
from aiogram import Bot, Dispatcher
from aiogram.client.session.base import BaseSession
from aiogram.methods import CopyMessage, SendMessage, TelegramMethod
from aiogram.methods.base import TelegramType
from aiogram.types import Chat, Message, MessageId, Update
from aiogram.types import User as TgUser
from fakeredis.aioredis import FakeRedis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from anonbot.bot.factory import create_dispatcher
from anonbot.config import Settings
from anonbot.db.repositories.users import UserRepository

OWNER_ID = 5001
SENDER_ID = 5002


class FakeSession(BaseSession):
    """Answers Bot API calls locally and records the requests."""

    def __init__(self) -> None:
        super().__init__()
        self.requests: list[TelegramMethod[Any]] = []
        self.responses: dict[int, Any] = {}
        self._next_id = 900

    async def close(self) -> None:
        return None

    async def make_request(
        self,
        bot: Bot,
        method: TelegramMethod[TelegramType],
        timeout: int | None = None,  # noqa: ASYNC109 - signature dictated by BaseSession
    ) -> Any:
        self.requests.append(method)
        self._next_id += 1
        if isinstance(method, SendMessage):
            sent = Message(
                message_id=self._next_id,
                date=datetime.now(tz=UTC),
                chat=Chat(id=int(method.chat_id), type="private"),
                text=method.text,
            )
            self.responses[id(method)] = sent
            return sent
        if isinstance(method, CopyMessage):
            return MessageId(message_id=self._next_id)
        return True

    async def stream_content(self, *args: Any, **kwargs: Any) -> AsyncIterator[bytes]:
        raise NotImplementedError
        yield b""


def make_update(update_id: int, user_id: int, text: str, reply_to: Message | None = None) -> Update:
    return Update(
        update_id=update_id,
        message=Message(
            message_id=update_id,
            date=datetime.now(tz=UTC),
            chat=Chat(id=user_id, type="private"),
            from_user=TgUser(id=user_id, is_bot=False, first_name="T", language_code="en"),
            text=text,
            reply_to_message=reply_to,
        ),
    )


@pytest.fixture(scope="session")
async def app(
    settings: Settings,
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[tuple[Bot, Dispatcher, FakeSession]]:
    """Session-scoped: the module-level routers can only be attached to one dispatcher."""
    redis = FakeRedis(decode_responses=True)
    session = FakeSession()
    bot = Bot(token="42:test", session=session)
    dispatcher = create_dispatcher(settings, session_factory, redis)
    dispatcher["bot_username"] = settings.bot_username
    yield bot, dispatcher, session
    await redis.aclose()


def sent_texts(session: FakeSession) -> list[str]:
    return [r.text for r in session.requests if isinstance(r, SendMessage)]


async def test_full_anonymous_round_trip(
    app: tuple[Bot, Dispatcher, FakeSession],
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    bot, dispatcher, api = app

    # The owner gets a six-character link.
    await dispatcher.feed_update(bot, make_update(1, OWNER_ID, "/start"))
    async with session_factory() as db:
        owner = await UserRepository(db).get(OWNER_ID)
        assert owner is not None
        slug = owner.slug
    assert len(slug) == 6
    assert f"?start={slug}" in "\n".join(sent_texts(api))

    # A stranger opens the link and writes.
    await dispatcher.feed_update(bot, make_update(2, SENDER_ID, f"/start {slug}"))
    api.requests.clear()
    await dispatcher.feed_update(bot, make_update(3, SENDER_ID, "hello there"))

    delivered = [r for r in api.requests if isinstance(r, SendMessage) and r.chat_id == OWNER_ID]
    relayed = next(r for r in delivered if "hello there" in (r.text or ""))
    # Re-sent as plain text, so no entity can leak the author's identity.
    assert relayed.entities is None
    assert str(SENDER_ID) not in (relayed.text or "")

    # The owner replies natively to the delivered message; it reaches the sender.
    api.requests.clear()
    await dispatcher.feed_update(
        bot, make_update(4, OWNER_ID, "hi back", reply_to=api.responses[id(relayed)])
    )
    back = [r for r in api.requests if isinstance(r, SendMessage) and r.chat_id == SENDER_ID]
    assert any("hi back" in (r.text or "") for r in back)


async def test_unknown_link_is_rejected(app: tuple[Bot, Dispatcher, FakeSession]) -> None:
    bot, dispatcher, api = app
    api.requests.clear()
    await dispatcher.feed_update(bot, make_update(10, 6001, "/start zzzzzz"))
    assert any("link" in text.lower() or "ссылк" in text.lower() for text in sent_texts(api))


async def test_message_without_thread_is_guided(app: tuple[Bot, Dispatcher, FakeSession]) -> None:
    bot, dispatcher, api = app
    api.requests.clear()
    await dispatcher.feed_update(bot, make_update(20, 6002, "just chatting"))
    assert sent_texts(api)
