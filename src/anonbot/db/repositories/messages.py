"""Message persistence."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from anonbot.db.models import Message


class MessageRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, message_id: int) -> Message | None:
        return await self._session.get(Message, message_id)

    async def add(self, message: Message) -> Message:
        self._session.add(message)
        await self._session.flush()
        return message

    async def get_by_delivered(self, chat_id: int, message_id: int) -> Message | None:
        result = await self._session.execute(
            select(Message).where(
                Message.delivered_chat_id == chat_id,
                Message.delivered_message_id == message_id,
            )
        )
        return result.scalar_one_or_none()

    async def delete_older_than(self, cutoff: datetime) -> int:
        result = await self._session.execute(delete(Message).where(Message.created_at < cutoff))
        assert isinstance(result, CursorResult)
        return result.rowcount

    async def count(self) -> int:
        result = await self._session.execute(select(func.count()).select_from(Message))
        return int(result.scalar_one())
