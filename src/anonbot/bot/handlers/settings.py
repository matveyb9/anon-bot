"""Settings and account deletion callbacks."""

from __future__ import annotations

from aiogram import Router
from aiogram.types import CallbackQuery

from anonbot.bot.callbacks import AccountAction, SettingsAction
from anonbot.bot.deps import Services
from anonbot.bot.keyboards.inline import settings_keyboard
from anonbot.db.models import User
from anonbot.i18n import Translator, get_translator

router = Router(name="settings")


@router.callback_query(SettingsAction.filter())
async def on_settings(
    callback: CallbackQuery,
    callback_data: SettingsAction,
    user: User,
    translate: Translator,
    svc: Services,
) -> None:
    if callback_data.action == "close":
        if callback.message is not None:
            await callback.message.delete()  # type: ignore[union-attr]
        await callback.answer()
        return

    match callback_data.action:
        case "accepting":
            user.accepting_messages = not user.accepting_messages
        case "media":
            user.allow_media = not user.allow_media
        case "language":
            user.language = "en" if user.language == "ru" else "ru"
            translate = get_translator(user.language)
        case _:
            await callback.answer()
            return

    await svc.user_repo.flush()
    if callback.message is not None:
        await callback.message.edit_text(  # type: ignore[union-attr]
            translate("settings.title"), reply_markup=settings_keyboard(translate, user)
        )
    await callback.answer(translate("settings.saved"))


@router.callback_query(AccountAction.filter())
async def on_account(
    callback: CallbackQuery,
    callback_data: AccountAction,
    user: User,
    translate: Translator,
    svc: Services,
) -> None:
    if callback_data.action != "delete_confirm":
        await callback.answer()
        return
    await svc.users.delete(user)
    if callback.message is not None:
        await callback.message.edit_text(translate("delete_me.done"))  # type: ignore[union-attr]
    await callback.answer()
