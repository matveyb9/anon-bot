"""Relay behaviour: validation, limits, anonymity and reply mapping."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from anonbot.config import Settings
from anonbot.db.repositories.messages import MessageRepository
from anonbot.services.ratelimit import RateLimiter
from anonbot.services.relay import RelayService
from tests.factories import make_thread, make_user
from tests.stubs import StubBot, StubChat, StubMessage


def build_relay(
    session: AsyncSession, settings: Settings, limiter: RateLimiter, bot: StubBot
) -> RelayService:
    return RelayService(bot, settings, MessageRepository(session), limiter)  # type: ignore[arg-type]


async def test_text_is_resent_as_new_message_and_mapped_back(
    session: AsyncSession, settings: Settings, limiter: RateLimiter
) -> None:
    bot = StubBot()
    relay = build_relay(session, settings, limiter, bot)
    owner = await make_user(session, 1)
    sender = await make_user(session, 2)
    thread = await make_thread(session, owner, sender)
    message = StubMessage(chat=StubChat(sender.id), message_id=7, text="hello there")

    result = await relay.relay(
        message=message,  # type: ignore[arg-type]
        thread=thread,
        sender=sender,
        recipient=owner,
        keyboard=None,
        header="header",
    )

    assert result.ok
    assert len(bot.sent) == 1
    sent = bot.sent[0]
    assert sent.chat_id == owner.id
    assert sent.text is not None
    assert "hello there" in sent.text
    # copy_message is not used for text: no reference to the sender's chat leaks.
    assert sent.from_chat_id is None

    mapped = await MessageRepository(session).get_by_delivered(owner.id, sent.message_id)
    assert mapped is not None
    assert mapped.thread_id == thread.id


async def test_media_is_copied_with_a_separate_header(
    session: AsyncSession, settings: Settings, limiter: RateLimiter
) -> None:
    bot = StubBot()
    relay = build_relay(session, settings, limiter, bot)
    owner = await make_user(session, 3)
    sender = await make_user(session, 4)
    thread = await make_thread(session, owner, sender)
    message = StubMessage(chat=StubChat(sender.id), message_id=9, photo=["file"], caption="look")

    result = await relay.relay(
        message=message,  # type: ignore[arg-type]
        thread=thread,
        sender=sender,
        recipient=owner,
        keyboard=None,
        header="header",
    )

    assert result.ok
    assert bot.sent[0].text == "header"
    copied = bot.sent[1]
    assert copied.from_chat_id == sender.id
    assert copied.caption == "look"


async def test_forwarded_messages_are_refused(
    session: AsyncSession, settings: Settings, limiter: RateLimiter
) -> None:
    bot = StubBot()
    relay = build_relay(session, settings, limiter, bot)
    owner = await make_user(session, 5)
    sender = await make_user(session, 6)
    thread = await make_thread(session, owner, sender)
    message = StubMessage(chat=StubChat(sender.id), text="hello", forward_origin=object())

    result = await relay.relay(
        message=message,  # type: ignore[arg-type]
        thread=thread,
        sender=sender,
        recipient=owner,
        keyboard=None,
        header="header",
    )
    assert not result.ok
    assert result.message_key == "error.forwarded"
    assert bot.sent == []


async def test_disallowed_content_type_and_media_opt_out(
    session: AsyncSession, settings: Settings, limiter: RateLimiter
) -> None:
    bot = StubBot()
    relay = build_relay(session, settings, limiter, bot)
    owner = await make_user(session, 7, allow_media=False)
    sender = await make_user(session, 8)
    thread = await make_thread(session, owner, sender)

    document = StubMessage(chat=StubChat(sender.id), document="file")
    rejected = await relay.relay(
        message=document,  # type: ignore[arg-type]
        thread=thread,
        sender=sender,
        recipient=owner,
        keyboard=None,
        header="h",
    )
    assert rejected.message_key == "error.content_type"

    sticker = StubMessage(chat=StubChat(sender.id), sticker="s")
    text_only = await relay.relay(
        message=sticker,  # type: ignore[arg-type]
        thread=thread,
        sender=sender,
        recipient=owner,
        keyboard=None,
        header="h",
    )
    assert text_only.message_key == "error.media_disabled"


async def test_length_limits_and_duplicates(
    session: AsyncSession, settings: Settings, limiter: RateLimiter
) -> None:
    bot = StubBot()
    relay = build_relay(session, settings, limiter, bot)
    owner = await make_user(session, 11)
    sender = await make_user(session, 12)
    thread = await make_thread(session, owner, sender)

    too_long = StubMessage(chat=StubChat(sender.id), text="x" * (settings.max_text_length + 1))
    assert (
        await relay.relay(
            message=too_long,  # type: ignore[arg-type]
            thread=thread,
            sender=sender,
            recipient=owner,
            keyboard=None,
            header="h",
        )
    ).message_key == "error.too_long"

    short = StubMessage(chat=StubChat(sender.id), text=" ")
    assert (
        await relay.relay(
            message=short,  # type: ignore[arg-type]
            thread=thread,
            sender=sender,
            recipient=owner,
            keyboard=None,
            header="h",
        )
    ).message_key == "error.too_short"

    first = StubMessage(chat=StubChat(sender.id), message_id=1, text="same text")
    assert (
        await relay.relay(
            message=first,  # type: ignore[arg-type]
            thread=thread,
            sender=sender,
            recipient=owner,
            keyboard=None,
            header="h",
        )
    ).ok
    again = StubMessage(chat=StubChat(sender.id), message_id=2, text="same text")
    assert (
        await relay.relay(
            message=again,  # type: ignore[arg-type]
            thread=thread,
            sender=sender,
            recipient=owner,
            keyboard=None,
            header="h",
        )
    ).message_key == "error.duplicate"


async def test_per_minute_rate_limit(
    session: AsyncSession, settings: Settings, limiter: RateLimiter
) -> None:
    bot = StubBot()
    relay = build_relay(session, settings, limiter, bot)
    owner = await make_user(session, 13)
    sender = await make_user(session, 14)
    thread = await make_thread(session, owner, sender)

    for index in range(settings.messages_per_minute):
        result = await relay.relay(
            message=StubMessage(  # type: ignore[arg-type]
                chat=StubChat(sender.id), message_id=index, text=f"message {index}"
            ),
            thread=thread,
            sender=sender,
            recipient=owner,
            keyboard=None,
            header="h",
        )
        assert result.ok

    limited = await relay.relay(
        message=StubMessage(chat=StubChat(sender.id), message_id=99, text="one more"),  # type: ignore[arg-type]
        thread=thread,
        sender=sender,
        recipient=owner,
        keyboard=None,
        header="h",
    )
    assert limited.message_key == "error.rate_limited"
    assert int(limited.params["seconds"]) > 0
