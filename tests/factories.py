"""Helpers that create persisted domain objects for tests."""

from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from anonbot.db.models import Thread, User
from anonbot.utils.codes import generate_code


async def make_user(session: AsyncSession, user_id: int, **kwargs: object) -> User:
    user = User(id=user_id, slug=generate_code(), **kwargs)  # type: ignore[arg-type]
    session.add(user)
    await session.flush()
    return user


async def make_thread(session: AsyncSession, owner: User, sender: User) -> Thread:
    thread = Thread(code=generate_code(), owner_id=owner.id, sender_id=sender.id)
    session.add(thread)
    await session.flush()
    return thread
