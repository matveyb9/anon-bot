"""Periodic deletion of old messages (data-minimisation)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from anonbot.db.base import session_scope
from anonbot.db.repositories.messages import MessageRepository
from anonbot.logging import get_logger

logger = get_logger(__name__)


async def purge_once(session: AsyncSession, retention_days: int) -> int:
    cutoff = datetime.now(UTC) - timedelta(days=retention_days)
    return await MessageRepository(session).delete_older_than(cutoff)


async def retention_loop(
    session_factory: async_sessionmaker[AsyncSession],
    retention_days: int,
    interval_seconds: int,
) -> None:
    """Run :func:`purge_once` forever; cancellation stops it cleanly."""
    while True:
        try:
            async with session_scope(session_factory) as session:
                removed = await purge_once(session, retention_days)
            if removed:
                logger.info("retention.purged", removed=removed)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("retention.failed")
        await asyncio.sleep(interval_seconds)
