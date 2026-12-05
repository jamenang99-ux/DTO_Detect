from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from sqlalchemy import text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings

_engine = None
_sessionmaker: async_sessionmaker | None = None


def _init() -> None:
    global _engine, _sessionmaker
    if _engine is None:
        settings = get_settings()
        _engine = create_async_engine(
            settings.database_url, pool_pre_ping=True, echo=False
        )
        _sessionmaker = async_sessionmaker(_engine, expire_on_commit=False)


def engine():
    _init()
    return _engine


@asynccontextmanager
async def sessionmaker() -> AsyncIterator[AsyncSession]:
    _init()
    assert _sessionmaker is not None
    async with _sessionmaker() as session:
        yield session


async def get_session() -> AsyncIterator[AsyncSession]:
    async with sessionmaker() as session:
        yield session


async def ping() -> None:
    _init()
    async with _engine.connect() as conn:
        await conn.execute(text("SELECT 1"))


async def ping_redis() -> None:
    from redis.asyncio import Redis

    client = Redis.from_url(get_settings().redis_url, decode_responses=True)
    try:
        await client.ping()
    finally:
        await client.aclose()
