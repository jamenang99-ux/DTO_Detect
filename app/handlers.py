from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from app import extract, groups, render, repos
from app.bot_deps import Deps
from app.db import sessionmaker
from app.files import FileTooLarge, hash_downloaded_file
from app.pipeline import Outcome

router = Router()

COMMANDS = ("start", "help", "settings", "me", "history")


def settings_kb(*, language: str, check_links: bool, check_files: bool, alerts: bool):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"🌐 {render.LANG_NAMES.get(language, language)}",
                    callback_data="settings:lang",
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"🔗 links {'ON' if check_links else 'OFF'}",
                    callback_data="settings:links",
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"📎 files {'ON' if check_files else 'OFF'}",
                    callback_data="settings:files",
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"🔔 alerts {'ON' if alerts else 'OFF'}",
                    callback_data="settings:alerts",
                )
            ],
        ]
    )


def group_kb(*, enabled: bool, allow_delete: bool, allow_restrict: bool):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=f"🛡️ protection {'ON' if enabled else 'OFF'}",
                    callback_data="group:enabled",
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"🗑️ delete {'ON' if allow_delete else 'OFF'}",
                    callback_data="group:delete",
                )
            ],
            [
                InlineKeyboardButton(
                    text=f"🚫 restrict {'ON' if allow_restrict else 'OFF'}",
                    callback_data="group:restrict",
                )
            ],
        ]
    )


def _settings_state(user) -> dict:
    return {
        "language": user.language,
        "check_links": user.check_links,
        "check_files": user.check_files,
        "alerts": user.alerts,
    }


async def _is_admin(bot, chat_id: int, user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id, user_id)
        return member.status in ("administrator", "creator")
    except Exception:  # noqa: BLE001 - fail closed for group actions
        return False


async def _check_artifacts(
    bot,
    session,
    deps: Deps,
    user,
    chat_id: int,
    message: Message,
    urls: list[str],
    document,
) -> tuple[list[Outcome], str | None]:
    outcomes: list[Outcome] = []
    for url in urls[:5]:
        outcome = await deps.service.check_url(session, url)
        await repos.add_scan(
            session,
            telegram_id=message.from_user.id,
            kind="url",
            subject=outcome.subject,
            verdict=outcome.verdict,
            reasons=outcome.reasons,
            chat_id=chat_id,
        )
        outcomes.append(outcome)

    if document is not None:
        if document.file_size and document.file_size > deps.settings.file_limit_bytes:
            return [], "too_large"
        try:
            digest, size = await hash_downloaded_file(
                bot, document, deps.settings.file_limit_bytes
            )
        except FileTooLarge:
            return [], "too_large"
        outcome = await deps.service.check_file(digest, size=size)
        await repos.add_scan(
            session,
            telegram_id=message.from_user.id,
            kind="file",
            subject=digest,
            verdict=outcome.verdict,
            reasons=outcome.reasons,
            chat_id=chat_id,
        )
        outcomes.append(outcome)

    return outcomes, None


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    async with sessionmaker() as session:
        user = await repos.get_or_create_user(session, message.from_user.id)
    await message.answer(
        render.help_text(user.language),
        reply_markup=InlineKeyboardMarkup(
            inline_keyboard=[
                [
                    InlineKeyboardButton(
                        text="⚙️ /settings", callback_data="open_settings"
                    )
                ]
            ]
        ),
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    async with sessionmaker() as session:
        user = await repos.get_or_create_user(session, message.from_user.id)
    await message.answer(render.help_text(user.language))


@router.message(Command("settings"))
async def cmd_settings(message: Message) -> None:
    is_group = message.chat.type != "private" and message.from_user is not None
    if is_group and await _is_admin(message.bot, message.chat.id, message.from_user.id):
        async with sessionmaker() as session:
            group = await repos.get_or_create_group(
                session, message.chat.id, language="en"
            )
        await message.answer(
            render.group_settings_text(
                enabled=group.enabled,
                allow_delete=group.allow_delete,
                allow_restrict=group.allow_restrict,
            ),
            reply_markup=group_kb(
                enabled=group.enabled,
                allow_delete=group.allow_delete,
                allow_restrict=group.allow_restrict,
            ),
        )
        return

    async with sessionmaker() as session:
        user = await repos.get_or_create_user(session, message.from_user.id)
    state = _settings_state(user)
    await message.answer(
        render.settings_text(user.language, **state),
        reply_markup=settings_kb(**state),
    )


@router.callback_query(F.data == "open_settings")
async def cb_open_settings(callback: CallbackQuery) -> None:
    async with sessionmaker() as session:
        user = await repos.get_or_create_user(session, callback.from_user.id)
    state = _settings_state(user)
    if callback.message is not None:
        await callback.message.edit_text(
            render.settings_text(user.language, **state),
            reply_markup=settings_kb(**state),
        )
    await callback.answer()


@router.callback_query(F.data.startswith("settings:"))
async def cb_settings(callback: CallbackQuery) -> None:
    action = (callback.data or "").split(":", 1)[1]
    async with sessionmaker() as session:
        user = await repos.get_or_create_user(session, callback.from_user.id)
        if action == "lang":
            user.language = "kh" if user.language != "kh" else "en"
        elif action == "links":
            user.check_links = not user.check_links
        elif action == "files":
            user.check_files = not user.check_files
        elif action == "alerts":
            user.alerts = not user.alerts
        await session.commit()
        await session.refresh(user)
        state = _settings_state(user)
        text = render.settings_text(user.language, **state)
        kb = settings_kb(**state)
    if callback.message is not None:
        await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data.startswith("group:"))
async def cb_group(callback: CallbackQuery) -> None:
    action = (callback.data or "").split(":", 1)[1]
    if callback.message is None or not await _is_admin(
        callback.bot, callback.message.chat.id, callback.from_user.id
    ):
        await callback.answer("Admins only", show_alert=True)
        return

    async with sessionmaker() as session:
        group = await repos.get_or_create_group(
            session, callback.message.chat.id, language="en"
        )
        if action == "enabled":
            group.enabled = not group.enabled
        elif action == "delete":
            group.allow_delete = not group.allow_delete
        elif action == "restrict":
            group.allow_restrict = not group.allow_restrict
        await session.commit()
        await session.refresh(group)
        text = render.group_settings_text(
            enabled=group.enabled,
            allow_delete=group.allow_delete,
            allow_restrict=group.allow_restrict,
        )
        kb = group_kb(
            enabled=group.enabled,
            allow_delete=group.allow_delete,
            allow_restrict=group.allow_restrict,
        )
    await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer()


@router.message(Command("me"))
async def cmd_me(message: Message) -> None:
    async with sessionmaker() as session:
        user = await repos.get_or_create_user(session, message.from_user.id)
        counts = await repos.usage_counts(session, user.telegram_id)
    lines = [
        f"Language: {render.LANG_NAMES.get(user.language, user.language)}",
        (
            f"Links: {'ON' if user.check_links else 'OFF'} · "
            f"Files: {'ON' if user.check_files else 'OFF'} · "
            f"Alerts: {'ON' if user.alerts else 'OFF'}"
        ),
        (
            f"Scans: {counts['total']} total · {counts['today']} today · "
            f"{counts['month']} this month"
        ),
        "Stored: user id, domain/hash, verdict, reasons, timestamp. No message text.",
    ]
    await message.answer("\n".join(lines))


@router.message(Command("history"))
async def cmd_history(message: Message) -> None:
    async with sessionmaker() as session:
        user = await repos.get_or_create_user(session, message.from_user.id)
        scans = await repos.recent_scans(session, user.telegram_id, limit=20)
    if not scans:
        await message.answer("No scans yet. Send or forward a link to begin.")
        return
    body = "\n".join(render.history_line(scan) for scan in scans)
    await message.answer("<b>Last 20 scans</b>\n" + body)


@router.message(F.text | F.document)
async def handle_content(message: Message, deps: Deps) -> None:
    if message.from_user is None:
        return

    async with sessionmaker() as session:
        user = await repos.get_or_create_user(session, message.from_user.id)
        urls = (
            extract.extract_urls(message.text, message.entities)
            if user.check_links
            else []
        )
        document = message.document if user.check_files else None
        if not urls and document is None:
            return

        allowed, _seen = await deps.limiter.allow(message.from_user.id)
        if not allowed:
            await message.answer(
                "Too many checks in a short time. Please try again in a minute."
            )
            return

        outcomes, error = await _check_artifacts(
            message.bot,
            session,
            deps,
            user,
            message.chat.id,
            message,
            urls,
            document,
        )
        if error == "too_large":
            await message.answer(
                "File is larger than 20 MB, so it cannot be checked. "
                "Please send a smaller file."
            )
            return
        if not outcomes:
            return

        if message.chat.type == "private":
            await message.answer(
                "\n\n".join(
                    render.verdict_text(o.verdict, user.language, o.reasons)
                    for o in outcomes
                )
            )
            return

        group = await repos.get_or_create_group(
            session, message.chat.id, language=user.language
        )
        if not group.enabled:
            return
        if not await _is_admin(message.bot, message.chat.id, message.bot.id):
            return
        await groups.apply_group_actions(
            message.bot,
            chat_id=message.chat.id,
            message_id=message.message_id,
            user_id=message.from_user.id,
            outcomes=outcomes,
            settings=group,
            redis=deps.redis,
            language=user.language,
        )
