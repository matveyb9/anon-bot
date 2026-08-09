"""Typed callback-data factories."""

from __future__ import annotations

from aiogram.filters.callback_data import CallbackData


class ThreadAction(CallbackData, prefix="th"):
    """Action on a conversation, addressed by its public code."""

    action: str  # reply | block | unblock | report
    code: str


class SettingsAction(CallbackData, prefix="st"):
    action: str  # accepting | media | language | close


class AccountAction(CallbackData, prefix="ac"):
    action: str  # delete_confirm
