"""Admin commands. Identities are addressed by thread code, never by user id."""

from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from anonbot.bot.deps import Services
from anonbot.bot.filters.admin import IsAdmin
from anonbot.i18n import Translator

router = Router(name="admin")
router.message.filter(IsAdmin())


@router.message(Command("stats"))
async def stats(message: Message, translate: Translator, svc: Services) -> None:
    await message.answer(
        translate(
            "admin.stats",
            users=await svc.user_repo.count(),
            threads=await svc.thread_repo.count(),
            messages=await svc.message_repo.count(),
            reports=await svc.report_repo.count_open(),
        )
    )


@router.message(Command("ban", "unban"))
async def ban(
    message: Message,
    command: CommandObject,
    translate: Translator,
    svc: Services,
) -> None:
    """Ban or unban the anonymous sender of a conversation, by its code."""
    code = (command.args or "").strip().lstrip("#")
    if not code:
        await message.answer(translate("admin.usage", usage=f"/{command.command} <thread_code>"))
        return
    thread = await svc.threads.by_code(code)
    if thread is None:
        await message.answer(translate("admin.thread_not_found"))
        return
    banning = command.command == "ban"
    await svc.user_repo.set_banned(thread.sender_id, banned=banning)
    await message.answer(translate("admin.banned" if banning else "admin.unbanned"))
