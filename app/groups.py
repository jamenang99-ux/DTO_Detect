"""Group moderation actions: one delete, one warning per incident, optional restrict."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from aiogram import Bot

from app import render
from app.pipeline import Outcome

WARN_TTL_SECONDS = 6 * 60 * 60


async def apply_group_actions(
    bot: Bot,
    *,
    chat_id: int,
    message_id: int,
    user_id: int,
    outcomes: list[Outcome],
    settings,
    redis,
    language: str,
) -> dict[str, int]:
    dangerous = [o for o in outcomes if o.verdict == "dangerous"]
    if not dangerous:
        return {"deleted": 0, "warned": 0, "restricted": 0}

    deleted = warned = restricted = 0

    if settings.allow_delete:
        try:
            await bot.delete_message(chat_id, message_id)
            deleted = 1
        except Exception:  # noqa: BLE001 - missing rights or message already gone
            deleted = 0

    warn_key = f"warn:{chat_id}:msg:{message_id}"
    if not await redis.exists(warn_key):
        await redis.set(warn_key, "1", ex=WARN_TTL_SECONDS)
        try:
            await bot.send_message(
                chat_id,
                render.verdict_text(
                    dangerous[0].verdict, language, dangerous[0].reasons
                ),
            )
            warned = 1
        except Exception:  # noqa: BLE001 - warnings must never break scanning
            warned = 0

    if settings.allow_restrict:
        try:
            member = await bot.get_chat_member(chat_id, user_id)
            if member.status not in ("administrator", "creator"):
                until = int((datetime.now(UTC) + timedelta(hours=1)).timestamp())
                await bot.restrict_chat_member(
                    chat_id,
                    user_id,
                    can_send_messages=False,
                    until_date=until,
                )
                restricted = 1
        except Exception:  # noqa: BLE001 - see delete/warn
            restricted = 0

    return {"deleted": deleted, "warned": warned, "restricted": restricted}
