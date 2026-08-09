"""Inline keyboards."""

from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from anonbot.bot.callbacks import AccountAction, SettingsAction, ThreadAction
from anonbot.db.models import User
from anonbot.i18n import Translator


def thread_keyboard(
    translate: Translator, code: str, *, can_block: bool, blocked: bool = False
) -> InlineKeyboardMarkup:
    """Keyboard attached to a delivered anonymous message."""
    builder = InlineKeyboardBuilder()
    builder.button(
        text=translate("button.reply", code=code),
        callback_data=ThreadAction(action="reply", code=code),
    )
    if can_block:
        builder.button(
            text=translate("button.unblock" if blocked else "button.block"),
            callback_data=ThreadAction(action="unblock" if blocked else "block", code=code),
        )
    builder.button(
        text=translate("button.report"),
        callback_data=ThreadAction(action="report", code=code),
    )
    builder.adjust(1, 2)
    return builder.as_markup()


def settings_keyboard(translate: Translator, user: User) -> InlineKeyboardMarkup:
    on, off = "\u2705", "\u274c"
    rows = [
        [
            InlineKeyboardButton(
                text=f"{on if user.accepting_messages else off} "
                f"{translate('button.toggle_accepting')}",
                callback_data=SettingsAction(action="accepting").pack(),
            )
        ],
        [
            InlineKeyboardButton(
                text=f"{on if user.allow_media else off} {translate('button.toggle_media')}",
                callback_data=SettingsAction(action="media").pack(),
            )
        ],
        [
            InlineKeyboardButton(
                text=f"\U0001f310 {translate('button.language')}: {user.language.upper()}",
                callback_data=SettingsAction(action="language").pack(),
            )
        ],
        [
            InlineKeyboardButton(
                text=translate("button.close"),
                callback_data=SettingsAction(action="close").pack(),
            )
        ],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def delete_confirm_keyboard(translate: Translator) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=translate("button.delete_confirm"),
                    callback_data=AccountAction(action="delete_confirm").pack(),
                )
            ],
            [
                InlineKeyboardButton(
                    text=translate("button.close"),
                    callback_data=SettingsAction(action="close").pack(),
                )
            ],
        ]
    )
