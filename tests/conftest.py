"""Shared fixtures.

Integration tests use a real PostgreSQL (``TEST_DATABASE_URL``) because the
schema relies on Postgres behaviour; they are skipped when it is unavailable.
Redis is replaced by ``fakeredis``.
"""

from __future__ import annotations

import os
from collections.abc import AsyncIterator

import pytest
from fakeredis.aioredis import FakeRedis
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from anonbot.config import Settings
from anonbot.db.base import Base, create_engine, create_session_factory
from anonbot.services.ratelimit import RateLimiter

TEST_DATABASE_URL = os.getenv(
    "TEST_DATABASE_URL", "postgresql+asyncpg://anonbot:anonbot@localhost:5432/anonbot_test"
)


@pytest.fixture(scope="session")
def settings() -> Settings:
    return Settings(
        bot_token="123456:test",  # type: ignore[arg-type]
        bot_username="anon_test_bot",
        database_url=TEST_DATABASE_URL,
        admin_ids=(999,),
    )


@pytest.fixture
async def redis() -> AsyncIterator[FakeRedis]:
    client = FakeRedis(decode_responses=True)
    yield client
    await client.aclose()


@pytest.fixture
async def limiter(redis: FakeRedis) -> RateLimiter:
    return RateLimiter(redis)


@pytest.fixture(scope="session")
async def session_factory() -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_engine(TEST_DATABASE_URL)
    try:
        async with engine.begin() as connection:
            # A plain drop_all cannot handle the use_alter FK on a fresh database.
            await connection.execute(text("DROP SCHEMA public CASCADE"))
            await connection.execute(text("CREATE SCHEMA public"))
            await connection.run_sync(Base.metadata.create_all)
    except Exception as exc:  # pragma: no cover - depends on local environment
        await engine.dispose()
        pytest.skip(f"PostgreSQL is not available at {TEST_DATABASE_URL}: {exc}")
    yield create_session_factory(engine)
    await engine.dispose()


@pytest.fixture
async def session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    """A session whose changes are rolled back at the end of each test."""
    async with session_factory() as db_session:
        yield db_session
        await db_session.rollback()
        for table in reversed(Base.metadata.sorted_tables):
            await db_session.execute(table.delete())
        await db_session.commit()
