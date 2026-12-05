"""Retention job: delete scan records older than N days (default 90)."""

from __future__ import annotations

import argparse
import asyncio
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete

from app.config import get_settings
from app.db import ping
from app.logging_conf import configure_logging
from app.models import Scan


async def purge_older_than(session, days: int = 90) -> int:
    cutoff = datetime.now(UTC) - timedelta(days=days)
    result = await session.execute(delete(Scan).where(Scan.created_at < cutoff))
    await session.commit()
    return int(result.rowcount or 0)


def main() -> None:
    parser = argparse.ArgumentParser(description="Purge old scan records")
    parser.add_argument("--days", type=int, default=90)
    args = parser.parse_args()

    settings = get_settings()
    configure_logging(settings.log_level)
    asyncio.run(_run(args.days))


async def _run(days: int) -> None:
    await ping()
    deleted = await purge_older_than(days)
    print(f"purged {deleted} scan record(s) older than {days} days")


if __name__ == "__main__":
    main()
