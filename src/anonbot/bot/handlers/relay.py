"""Relaying any plain message into the right anonymous thread."""

from __future__ import annotations

from aiogram import F, Router
from aiogram.enums import ChatType
from aiogram.types import Message

from anonbot.bot.deps import Services
from anonbot.bot.keyboards.inline import thread_keyboard
from anonbot.db.models import Direction, Thread, User
from anonbot.i18n import Translator, get_translator
from anonbot.logging import get_logger

logger = get_logger(__name__)

router = Router(name="relay")
router.message.filter(F.chat.type == ChatType.PRIVATE)


async def _resolve_thread(message: Message, user: User, svc: Services) -> Thread | None:
    """Find the thread a message belongs to: native reply first, active thread second."""
    if message.reply_to_message is not None:
        mapped = await svc.threads.resolve_reply(
            message.chat.id, message.reply_to_message.message_id
        )
        if mapped is not None:
            return await svc.threads.get(mapped.thread_id)
    if user.active_thread_id is not None:
        return await svc.threads.get(user.active_thread_id)
    return None


@router.message()
async def relay_message(
    message: Message,
    user: User,
    translate: Translator,
    svc: Services,
    bot_username: str,
) -> None:
    thread = await _resolve_thread(message, user, svc)
    if thread is None:
        await message.answer(translate("no_active_thread", bot=bot_username))
        return

    if thread.blocked_by_owner:
        key = "blocked.owner_side" if user.id == thread.owner_id else "blocked.by_owner"
        await message.answer(translate(key, code=thread.code))
        return

    recipient = await svc.user_repo.get(thread.counterpart_of(user.id))
    if recipient is None or recipient.is_banned:
        await message.answer(translate("recipient_unavailable"))
        return

    direction = thread.direction_from(user.id)
    if direction is Direction.TO_OWNER and not recipient.accepting_messages:
        await message.answer(translate("start.closed"))
        return

    recipient_translate = get_translator(recipient.language)
    header_key = "incoming.header" if direction is Direction.TO_OWNER else "incoming.reply_header"
    keyboard = thread_keyboard(
        recipient_translate,
        thread.code,
        can_block=recipient.id == thread.owner_id,
        blocked=thread.blocked_by_owner,
    )

    result = await svc.relay.relay(
        message=message,
        thread=thread,
        sender=user,
        recipient=recipient,
        keyboard=keyboard,
        header=recipient_translate(header_key, code=thread.code),
    )
    if result.ok:
        await svc.threads.touch(thread.id)
        await svc.users.set_active_thread(user.id, thread.id)
    await message.answer(translate(result.message_key, **result.params))
