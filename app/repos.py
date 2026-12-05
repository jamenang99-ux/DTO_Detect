from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import GroupSettings, Scan, User

LANG_NAMES = {"en": "English", "kh": "Khmer"}


def _now() -> datetime:
    return datetime.now(UTC)


async def get_or_create_user(session: AsyncSession, telegram_id: int) -> User:
    user = await session.get(User, telegram_id)
    if user is None:
        user = User(telegram_id=telegram_id)
        session.add(user)
        await session.commit()
        await session.refresh(user)
    return user


async def update_user(session: AsyncSession, telegram_id: int, **fields) -> User:
    user = await session.get(User, telegram_id)
    if user is None:
        user = User(telegram_id=telegram_id)
        session.add(user)
        await session.flush()
    for key, value in fields.items():
        setattr(user, key, value)
    await session.commit()
    await session.refresh(user)
    return user


async def add_scan(
    session: AsyncSession,
    *,
    telegram_id: int,
    kind: str,
    subject: str,
    verdict: str,
    reasons: list[str],
    chat_id: int | None = None,
) -> Scan:
    scan = Scan(
        telegram_id=telegram_id,
        kind=kind,
        subject=subject[:2048],
        verdict=verdict,
        reasons=reasons[:50],
        chat_id=chat_id,
    )
    session.add(scan)
    await session.commit()
    await session.refresh(scan)
    return scan


async def usage_counts(session: AsyncSession, telegram_id: int) -> dict[str, int]:
    now = _now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    base = select(func.count(Scan.id)).where(Scan.telegram_id == telegram_id)
    total = await session.scalar(base) or 0
    today = await session.scalar(base.where(Scan.created_at >= today_start)) or 0
    monthly = await session.scalar(base.where(Scan.created_at >= month_start)) or 0
    return {"total": int(total), "today": int(today), "month": int(monthly)}


async def recent_scans(
    session: AsyncSession, telegram_id: int, limit: int = 20
) -> list[Scan]:
    result = await session.execute(
        select(Scan)
        .where(Scan.telegram_id == telegram_id)
        .order_by(Scan.created_at.desc(), Scan.id.desc())
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_or_create_group(
    session: AsyncSession, chat_id: int, *, language: str = "en"
) -> GroupSettings:
    group = await session.get(GroupSettings, chat_id)
    if group is None:
        group = GroupSettings(chat_id=chat_id, enabled=False, language=language)
        session.add(group)
        await session.commit()
        await session.refresh(group)
    return group


async def update_group_settings(
    session: AsyncSession, chat_id: int, **fields
) -> GroupSettings:
    group = await session.get(GroupSettings, chat_id)
    if group is None:
        group = GroupSettings(chat_id=chat_id, enabled=False)
        session.add(group)
        await session.flush()
    for key, value in fields.items():
        setattr(group, key, value)
    await session.commit()
    await session.refresh(group)
    return group
