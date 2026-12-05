from datetime import UTC, datetime, timedelta

from sqlalchemy import select

from app.cleanup import purge_older_than
from app.models import Scan


async def test_purge_older_than(session):
    now = datetime.now(UTC)
    old = Scan(
        id=1,
        telegram_id=1,
        kind="url",
        subject="old.example",
        verdict="clean",
        reasons=[],
        created_at=now - timedelta(days=200),
    )
    new = Scan(
        id=2,
        telegram_id=1,
        kind="url",
        subject="new.example",
        verdict="clean",
        reasons=[],
        created_at=now - timedelta(days=1),
    )
    session.add_all([old, new])
    await session.commit()

    deleted = await purge_older_than(session, days=90)
    assert deleted == 1

    remaining = (await session.execute(select(Scan))).scalars().all()
    assert [s.subject for s in remaining] == ["new.example"]
