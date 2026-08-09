"""Blocking, abuse reports and admin notifications."""

from __future__ import annotations

from dataclasses import dataclass

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from anonbot.config import Settings
from anonbot.db.models import Report, Thread
from anonbot.db.repositories.reports import ReportRepository
from anonbot.db.repositories.users import UserRepository
from anonbot.i18n import get_translator
from anonbot.logging import get_logger

logger = get_logger(__name__)


@dataclass(frozen=True, slots=True)
class ReportResult:
    created: bool
    total_against: int


class ModerationService:
    def __init__(
        self,
        settings: Settings,
        reports: ReportRepository,
        users: UserRepository,
    ) -> None:
        self._settings = settings
        self._reports = reports
        self._users = users

    async def report(
        self, *, thread: Thread, reporter_id: int, message_id: int | None
    ) -> ReportResult:
        """File a report; auto-ban the reported user once the threshold is hit."""
        reported_id = thread.counterpart_of(reporter_id)
        if await self._reports.exists(thread.id, reporter_id, message_id):
            return ReportResult(created=False, total_against=0)

        await self._reports.add(
            Report(
                thread_id=thread.id,
                message_id=message_id,
                reporter_id=reporter_id,
                reported_id=reported_id,
            )
        )
        total = await self._reports.count_against(reported_id)
        if total >= self._settings.reports_to_autoblock:
            await self._users.set_banned(reported_id, banned=True)
            logger.warning("moderation.autoban", thread_id=thread.id, reports=total)
        return ReportResult(created=True, total_against=total)

    async def notify_admins(self, bot: Bot, *, thread_code: str, total: int) -> None:
        """Tell admins about a report. Never includes any identity."""
        for admin_id in self._settings.admin_ids:
            translate = get_translator(self._settings.default_language)
            try:
                await bot.send_message(
                    admin_id,
                    translate("admin.report_notice", code=thread_code, count=total),
                )
            except TelegramAPIError:
                logger.warning("moderation.admin_notify_failed")
