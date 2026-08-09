"""Owner profiles and deep links."""

from __future__ import annotations

from anonbot.db.models import User
from anonbot.db.repositories.users import UserRepository
from anonbot.i18n import normalize_language
from anonbot.utils.codes import generate_unique_code


class UserService:
    def __init__(self, users: UserRepository) -> None:
        self._users = users

    async def get_or_create(self, user_id: int, language_code: str | None = None) -> User:
        """Return the stored user, creating a profile with a fresh slug if needed."""
        user = await self._users.get(user_id)
        if user is not None:
            return user
        slug = await generate_unique_code(self._users.slug_exists)
        return await self._users.add(
            User(id=user_id, slug=slug, language=normalize_language(language_code))
        )

    async def by_slug(self, slug: str) -> User | None:
        return await self._users.get_by_slug(slug)

    async def set_active_thread(self, user_id: int, thread_id: int | None) -> None:
        await self._users.set_active_thread(user_id, thread_id)

    async def set_language(self, user_id: int, language: str) -> None:
        await self._users.set_language(user_id, language)

    async def delete(self, user: User) -> None:
        await self._users.delete(user)

    @staticmethod
    def deep_link(bot_username: str, slug: str) -> str:
        return f"https://t.me/{bot_username}?start={slug}"
