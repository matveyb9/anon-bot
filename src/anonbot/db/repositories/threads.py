"""Thread persistence."""

from __future__ import annotations

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from anonbot.db.models import Thread


class ThreadRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, thread_id: int) -> Thread | None:
        return await self._session.get(Thread, thread_id)

    async def get_by_code(self, code: str) -> Thread | None:
        result = await self._session.execute(select(Thread).where(Thread.code == code))
        return result.scalar_one_or_none()

    async def get_pair(self, owner_id: int, sender_id: int) -> Thread | None:
        result = await self._session.execute(
            select(Thread).where(Thread.owner_id == owner_id, Thread.sender_id == sender_id)
        )
        return result.scalar_one_or_none()

    async def add(self, thread: Thread) -> Thread:
        self._session.add(thread)
        await self._session.flush()
        return thread

    async def code_exists(self, code: str) -> bool:
        result = await self._session.execute(select(Thread.id).where(Thread.code == code))
        return result.first() is not None

    async def set_blocked(self, thread_id: int, blocked: bool) -> None:
        await self._session.execute(
            update(Thread).where(Thread.id == thread_id).values(blocked_by_owner=blocked)
        )

    async def touch(self, thread_id: int) -> None:
        await self._session.execute(
            update(Thread)
            .where(Thread.id == thread_id)
            .values(last_message_at=func.now(), messages_count=Thread.messages_count + 1)
        )

    async def count(self) -> int:
        result = await self._session.execute(select(func.count()).select_from(Thread))
        return int(result.scalar_one())
