"""Handler-level wiring for thread resolution."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from anonbot.bot.handlers.relay import _resolve_thread
from anonbot.db.models import Direction, Message
from anonbot.db.repositories.messages import MessageRepository
from anonbot.db.repositories.threads import ThreadRepository
from anonbot.db.repositories.users import UserRepository
from anonbot.services.thread_service import ThreadService
from anonbot.services.user_service import UserService
from tests.factories import make_thread, make_user
from tests.stubs import StubChat, StubMessage


class _Svc:
    def __init__(self, session: AsyncSession) -> None:
        self.threads = ThreadService(ThreadRepository(session), MessageRepository(session))
        self.users = UserService(UserRepository(session))


async def test_native_reply_wins_over_active_thread(session: AsyncSession) -> None:
    svc = _Svc(session)
    owner = await make_user(session, 1)
    sender_a = await make_user(session, 2)
    sender_b = await make_user(session, 3)
    thread_a = await make_thread(session, owner, sender_a)
    thread_b = await make_thread(session, owner, sender_b)
    owner.active_thread_id = thread_b.id

    delivered = await MessageRepository(session).add(
        Message(
            thread_id=thread_a.id,
            direction=Direction.TO_OWNER,
            content_type="text",
            source_chat_id=sender_a.id,
            source_message_id=1,
            delivered_chat_id=owner.id,
            delivered_message_id=500,
        )
    )
    reply = StubMessage(
        chat=StubChat(owner.id),
        message_id=501,
        text="answer",
        reply_to_message=StubMessage(chat=StubChat(owner.id), message_id=500),
    )

    resolved = await _resolve_thread(reply, owner, svc)  # type: ignore[arg-type]
    assert resolved is not None
    assert resolved.id == thread_a.id
    assert delivered.thread_id == thread_a.id


async def test_active_thread_is_used_without_a_reply(session: AsyncSession) -> None:
    svc = _Svc(session)
    owner = await make_user(session, 10)
    sender = await make_user(session, 11)
    thread = await make_thread(session, owner, sender)
    sender.active_thread_id = thread.id

    resolved = await _resolve_thread(
        StubMessage(chat=StubChat(sender.id), text="hi"),
        sender,
        svc,  # type: ignore[arg-type]
    )
    assert resolved is not None
    assert resolved.id == thread.id


async def test_no_thread_without_context(session: AsyncSession) -> None:
    svc = _Svc(session)
    stranger = await make_user(session, 20)
    resolved = await _resolve_thread(
        StubMessage(chat=StubChat(stranger.id), text="hi"),
        stranger,
        svc,  # type: ignore[arg-type]
    )
    assert resolved is None


async def test_thread_direction_and_counterpart(session: AsyncSession) -> None:
    owner = await make_user(session, 30)
    sender = await make_user(session, 31)
    thread = await make_thread(session, owner, sender)

    assert thread.counterpart_of(sender.id) == owner.id
    assert thread.counterpart_of(owner.id) == sender.id
    assert thread.direction_from(sender.id) is Direction.TO_OWNER
    assert thread.direction_from(owner.id) is Direction.TO_SENDER
