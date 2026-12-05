from __future__ import annotations

from aiogram import F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)

from app import render, repos
from app.db import sessionmaker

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


def _settings_state(user) -> dict:
    return {
        "language": user.language,
        "check_links": user.check_links,
        "check_files": user.check_files,
        "alerts": user.alerts,
    }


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
