"""Anonymous conversation threads."""

from __future__ import annotations

from anonbot.db.models import Message, Thread, User
from anonbot.db.repositories.messages import MessageRepository
from anonbot.db.repositories.threads import ThreadRepository
from anonbot.utils.codes import generate_unique_code


class ThreadService:
    def __init__(self, threads: ThreadRepository, messages: MessageRepository) -> None:
        self._threads = threads
        self._messages = messages

    async def get_or_create(self, owner: User, sender: User) -> tuple[Thread, bool]:
        """Return the ``(thread, created)`` pair for this owner/sender couple."""
        thread = await self._threads.get_pair(owner.id, sender.id)
        if thread is not None:
            return thread, False
        return await self.create(owner.id, sender.id), True

    async def get_pair(self, owner_id: int, sender_id: int) -> Thread | None:
        return await self._threads.get_pair(owner_id, sender_id)

    async def create(self, owner_id: int, sender_id: int) -> Thread:
        code = await generate_unique_code(self._threads.code_exists)
        return await self._threads.add(Thread(code=code, owner_id=owner_id, sender_id=sender_id))

    async def get(self, thread_id: int) -> Thread | None:
        return await self._threads.get(thread_id)

    async def by_code(self, code: str) -> Thread | None:
        return await self._threads.get_by_code(code)

    async def resolve_reply(self, chat_id: int, replied_message_id: int) -> Message | None:
        """Map a native Telegram reply back to the delivered message it targets."""
        return await self._messages.get_by_delivered(chat_id, replied_message_id)

    async def set_blocked(self, thread_id: int, blocked: bool) -> None:
        await self._threads.set_blocked(thread_id, blocked)

    async def touch(self, thread_id: int) -> None:
        await self._threads.touch(thread_id)
