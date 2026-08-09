"""User persistence."""

from __future__ import annotations

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from anonbot.db.models import User


class UserRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get(self, user_id: int) -> User | None:
        return await self._session.get(User, user_id)

    async def get_by_slug(self, slug: str) -> User | None:
        result = await self._session.execute(select(User).where(User.slug == slug))
        return result.scalar_one_or_none()

    async def add(self, user: User) -> User:
        self._session.add(user)
        await self._session.flush()
        return user

    async def flush(self) -> None:
        """Persist in-place mutations of already-loaded users."""
        await self._session.flush()

    async def slug_exists(self, slug: str) -> bool:
        result = await self._session.execute(select(User.id).where(User.slug == slug))
        return result.first() is not None

    async def set_active_thread(self, user_id: int, thread_id: int | None) -> None:
        await self._session.execute(
            update(User).where(User.id == user_id).values(active_thread_id=thread_id)
        )

    async def set_language(self, user_id: int, language: str) -> None:
        await self._session.execute(
            update(User).where(User.id == user_id).values(language=language)
        )

    async def set_banned(self, user_id: int, banned: bool) -> None:
        await self._session.execute(update(User).where(User.id == user_id).values(is_banned=banned))

    async def delete(self, user: User) -> None:
        await self._session.delete(user)

    async def count(self) -> int:
        result = await self._session.execute(select(func.count()).select_from(User))
        return int(result.scalar_one())
