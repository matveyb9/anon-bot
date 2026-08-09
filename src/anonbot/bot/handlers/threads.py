"""Inline actions on a delivered message: reply, block, report."""

from __future__ import annotations

from aiogram import Bot, Router
from aiogram.types import CallbackQuery

from anonbot.bot.callbacks import ThreadAction
from anonbot.bot.deps import Services
from anonbot.bot.keyboards.inline import thread_keyboard
from anonbot.db.models import User
from anonbot.i18n import Translator

router = Router(name="threads")


@router.callback_query(ThreadAction.filter())
async def on_thread_action(
    callback: CallbackQuery,
    callback_data: ThreadAction,
    user: User,
    translate: Translator,
    svc: Services,
    bot: Bot,
) -> None:
    thread = await svc.threads.by_code(callback_data.code)
    if thread is None or user.id not in (thread.owner_id, thread.sender_id):
        await callback.answer(translate("error.generic"), show_alert=True)
        return

    match callback_data.action:
        case "reply":
            await svc.users.set_active_thread(user.id, thread.id)
            await callback.message.answer(translate("reply.prompt", code=thread.code))  # type: ignore[union-attr]
            await callback.answer()
        case "block" | "unblock":
            blocked = callback_data.action == "block"
            if user.id != thread.owner_id:
                await callback.answer(translate("error.generic"), show_alert=True)
                return
            await svc.threads.set_blocked(thread.id, blocked)
            await callback.answer(
                translate(
                    "blocked.owner_side" if blocked else "unblocked.owner_side",
                    code=thread.code,
                )
            )
            await _refresh_keyboard(callback, translate, thread.code, blocked=blocked)
        case "report":
            await _report(
                callback, thread_code=thread.code, user=user, translate=translate, svc=svc, bot=bot
            )
        case _:
            await callback.answer()


async def _refresh_keyboard(
    callback: CallbackQuery, translate: Translator, code: str, *, blocked: bool
) -> None:
    if callback.message is None:
        return
    await callback.message.edit_reply_markup(  # type: ignore[union-attr]
        reply_markup=thread_keyboard(translate, code, can_block=True, blocked=blocked)
    )


async def _report(
    callback: CallbackQuery,
    *,
    thread_code: str,
    user: User,
    translate: Translator,
    svc: Services,
    bot: Bot,
) -> None:
    thread = await svc.threads.by_code(thread_code)
    assert thread is not None
    reported_message = None
    if callback.message is not None:
        reported_message = await svc.threads.resolve_reply(
            callback.message.chat.id, callback.message.message_id
        )
    result = await svc.moderation.report(
        thread=thread,
        reporter_id=user.id,
        message_id=reported_message.id if reported_message else None,
    )
    if not result.created:
        await callback.answer(translate("report.duplicate"), show_alert=True)
        return
    await svc.moderation.notify_admins(bot, thread_code=thread.code, total=result.total_against)
    await callback.answer(translate("report.done"), show_alert=True)
