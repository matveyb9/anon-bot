"""Global error handler."""

from __future__ import annotations

from aiogram import Router
from aiogram.types import ErrorEvent

from anonbot.i18n import get_translator
from anonbot.logging import get_logger
from anonbot.metrics import ERRORS

logger = get_logger(__name__)

router = Router(name="errors")


@router.errors()
async def on_error(event: ErrorEvent) -> bool:
    """Log the failure and tell the user something generic (never the traceback)."""
    ERRORS.inc()
    logger.exception("handler.failed", error=type(event.exception).__name__)
    message = event.update.message
    if message is not None and message.from_user is not None:
        translate = get_translator(message.from_user.language_code)
        try:
            await message.answer(translate("error.generic"))
        except Exception:
            logger.warning("handler.error_notice_failed")
    return True
