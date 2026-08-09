from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from anonbot.db.models import Direction, Message
from anonbot.db.repositories.messages import MessageRepository
from anonbot.db.repositories.reports import ReportRepository
from anonbot.db.repositories.threads import ThreadRepository
from anonbot.db.repositories.users import UserRepository
from anonbot.services.moderation import ModerationService
from tests.factories import make_thread, make_user


async def test_user_lookup_by_slug_and_active_thread(session: AsyncSession) -> None:
    users = UserRepository(session)
    owner = await make_user(session, 1)
    sender = await make_user(session, 2)
    thread = await make_thread(session, owner, sender)

    assert (await users.get_by_slug(owner.slug)) is not None
    assert await users.slug_exists(owner.slug)
    assert not await users.slug_exists("zzzzzz")

    await users.set_active_thread(sender.id, thread.id)
    await session.refresh(sender)
    assert sender.active_thread_id == thread.id


async def test_thread_pair_is_unique_and_touch_counts(session: AsyncSession) -> None:
    threads = ThreadRepository(session)
    owner = await make_user(session, 10)
    sender = await make_user(session, 11)
    thread = await make_thread(session, owner, sender)

    assert (await threads.get_pair(owner.id, sender.id)) is not None
    assert (await threads.get_by_code(thread.code)) is not None

    await threads.touch(thread.id)
    await session.refresh(thread)
    assert thread.messages_count == 1
    assert thread.last_message_at is not None


async def test_delivered_message_lookup_and_retention(session: AsyncSession) -> None:
    messages = MessageRepository(session)
    owner = await make_user(session, 20)
    sender = await make_user(session, 21)
    thread = await make_thread(session, owner, sender)

    stored = await messages.add(
        Message(
            thread_id=thread.id,
            direction=Direction.TO_OWNER,
            content_type="text",
            source_chat_id=sender.id,
            source_message_id=5,
            delivered_chat_id=owner.id,
            delivered_message_id=77,
        )
    )
    found = await messages.get_by_delivered(owner.id, 77)
    assert found is not None
    assert found.id == stored.id
    assert await messages.get_by_delivered(owner.id, 78) is None

    await session.execute(
        update(Message)
        .where(Message.id == stored.id)
        .values(created_at=datetime.now(UTC) - timedelta(days=100))
    )
    assert await messages.delete_older_than(datetime.now(UTC) - timedelta(days=90)) == 1


@pytest.mark.parametrize("threshold_reports", [3])
async def test_reports_autoban_the_reported_side(
    session: AsyncSession, settings: object, threshold_reports: int
) -> None:
    from anonbot.config import Settings

    assert isinstance(settings, Settings)
    users = UserRepository(session)
    owner = await make_user(session, 30)
    sender = await make_user(session, 31)
    thread = await make_thread(session, owner, sender)
    moderation = ModerationService(settings, ReportRepository(session), users)

    first = await moderation.report(thread=thread, reporter_id=owner.id, message_id=None)
    assert first.created and first.total_against == 1

    duplicate = await moderation.report(thread=thread, reporter_id=owner.id, message_id=None)
    assert not duplicate.created

    for reporter_id in (40, 41):
        other_owner = await make_user(session, reporter_id)
        other_thread = await make_thread(session, other_owner, sender)
        result = await moderation.report(
            thread=other_thread, reporter_id=other_owner.id, message_id=None
        )
    assert result.total_against >= threshold_reports
    await session.refresh(sender)
    assert sender.is_banned
