"""Local blocklist lookups (domain / suffix / exact URL)."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import BlocklistEntry
from app.normalize import NormalizedUrl


async def check_blocklist(
    session: AsyncSession, norm: NormalizedUrl
) -> tuple[bool, str]:
    result = await session.execute(
        select(BlocklistEntry).where(BlocklistEntry.active.is_(True))
    )
    for entry in result.scalars().all():
        pattern = (entry.pattern or "").strip().lower()
        if not pattern:
            continue
        if entry.match_type == "url":
            if norm.url == pattern or norm.raw == pattern:
                return True, entry.reason
        elif entry.match_type == "domain":
            if norm.host == pattern or norm.host.endswith("." + pattern):
                return True, entry.reason
        elif entry.match_type == "suffix" and norm.host.endswith(pattern):
            return True, entry.reason
    return False, ""
