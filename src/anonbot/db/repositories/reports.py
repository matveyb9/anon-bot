"""Abuse-report persistence."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from anonbot.db.models import Report, ReportStatus


class ReportRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def add(self, report: Report) -> Report:
        self._session.add(report)
        await self._session.flush()
        return report

    async def exists(self, thread_id: int, reporter_id: int, message_id: int | None) -> bool:
        result = await self._session.execute(
            select(Report.id).where(
                Report.thread_id == thread_id,
                Report.reporter_id == reporter_id,
                Report.message_id == message_id,
            )
        )
        return result.first() is not None

    async def count_against(self, user_id: int) -> int:
        result = await self._session.execute(
            select(func.count())
            .select_from(Report)
            .where(Report.reported_id == user_id, Report.status != ReportStatus.REJECTED)
        )
        return int(result.scalar_one())

    async def count_open(self) -> int:
        result = await self._session.execute(
            select(func.count()).select_from(Report).where(Report.status == ReportStatus.OPEN)
        )
        return int(result.scalar_one())
