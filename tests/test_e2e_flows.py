"""End-to-end update flows through the real Dispatcher and handlers.

No Telegram network: the Bot class methods are replaced per test with recorders,
threat-intel is a fake service, and SQLite replaces Postgres. This exercises
commands, inline-keyboard callbacks, URL extraction, the rate limiter, file
hashing, group moderation and admin gating exactly as polling/webhook would.
"""

from __future__ import annotations

import hashlib
from contextlib import asynccontextmanager
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Self

import pytest
from aiogram import Bot, Dispatcher
from aiogram.types import (
    CallbackQuery,
    Chat,
    Document,
    File,
    Message,
    Update,
    User,
)
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app import handlers
from app.bot_deps import Deps
from app.config import Settings
from app.models import Base, GroupSettings, Scan
from app.models import User as UserModel
from app.pipeline import Outcome
from app.ratelimit import RateLimiter

TOKEN = "123456789:" + "A" * 35
APK_BYTES = b"PK\x03\x04fake-apk-bytes"
APK_SHA = hashlib.sha256(APK_BYTES).hexdigest()
PRIVATE_CHAT = 100
GROUP_CHAT = -1001234567890
USER_ID = 42
GROUP_USER_ID = 20


class Recorder:
    def __init__(self) -> None:
        self.sent: list[tuple[int, str]] = []
        self.deleted: list[tuple[int, int]] = []
        self.restricted: list[int] = []
        self.alerts: list[tuple[str, str | None, bool]] = []
        self.admin_ids: set[int] = set()
        self.downloads: list[str] = []
        self.files = {"fake/apk.bin": APK_BYTES}
        self.bot_id = 123456789
        self._message_id = 1000

    def msg(self, chat_id: int, text: str) -> Message:
        self._message_id += 1
        return Message(
            message_id=self._message_id,
            date=datetime.now(UTC),
            chat=Chat(id=chat_id, type="private"),
            text=text,
        )

    async def send_message(self, chat_id, text, **kwargs):
        self.sent.append((chat_id, text))
        return self.msg(chat_id, text)

    async def edit_message_text(self, text, chat_id=None, message_id=None, **kwargs):
        self.sent.append((chat_id or 0, text))
        return self.msg(chat_id or 0, text)

    async def answer_callback_query(self, callback_query_id, **kwargs):
        self.alerts.append(
            (
                callback_query_id,
                kwargs.get("text"),
                bool(kwargs.get("show_alert", False)),
            )
        )

    async def delete_message(self, chat_id, message_id, **kwargs):
        self.deleted.append((chat_id, message_id))

    async def restrict_chat_member(self, chat_id, user_id, **kwargs):
        self.restricted.append(user_id)

    async def get_chat_member(self, chat_id, user_id):
        if user_id == self.bot_id or user_id in self.admin_ids:
            return SimpleNamespace(status="administrator")
        return SimpleNamespace(status="member")

    async def get_file(self, file_id):
        return File(
            file_id="fake-file",
            file_unique_id="fake-unique",
            file_path="fake/apk.bin",
            file_size=len(APK_BYTES),
        )

    async def download_file(self, file_path, destination, **kwargs):
        self.downloads.append(file_path)
        data = self.files.get(file_path, b"")
        if hasattr(destination, "write"):
            destination.write(data)
        else:
            Path(destination).write_bytes(data)
        return file_path


CURRENT: Recorder | None = None


async def _send_message(self, chat_id, text, **kwargs):
    return await CURRENT.send_message(chat_id, text, **kwargs)


async def _edit_message_text(self, text, chat_id=None, message_id=None, **kwargs):
    return await CURRENT.edit_message_text(text, chat_id, message_id, **kwargs)


async def _answer_callback_query(self, callback_query_id, **kwargs):
    return await CURRENT.answer_callback_query(callback_query_id, **kwargs)


async def _delete_message(self, chat_id, message_id, **kwargs):
    return await CURRENT.delete_message(chat_id, message_id, **kwargs)


async def _restrict_chat_member(self, chat_id, user_id, **kwargs):
    return await CURRENT.restrict_chat_member(chat_id, user_id, **kwargs)


async def _get_chat_member(self, chat_id, user_id):
    return await CURRENT.get_chat_member(chat_id, user_id)


async def _get_file(self, file_id):
    return await CURRENT.get_file(file_id)


async def _download_file(self, file_path, destination, **kwargs):
    return await CURRENT.download_file(file_path, destination, **kwargs)


async def _call(self, method, **kwargs):
    name = type(method).__name__
    if name == "SendMessage":
        return await CURRENT.send_message(method.chat_id, method.text, **kwargs)
    if name == "EditMessageText":
        return await CURRENT.edit_message_text(
            method.text, method.chat_id, method.message_id, **kwargs
        )
    if name == "AnswerCallbackQuery":
        return await CURRENT.answer_callback_query(
            method.callback_query_id,
            text=getattr(method, "text", None),
            show_alert=bool(getattr(method, "show_alert", False)),
        )
    if name == "DeleteMessage":
        return await CURRENT.delete_message(method.chat_id, method.message_id)
    if name == "RestrictChatMember":
        return await CURRENT.restrict_chat_member(
            method.chat_id, method.user_id, **kwargs
        )
    if name == "GetChatMember":
        return await CURRENT.get_chat_member(method.chat_id, method.user_id)
    if name == "GetFile":
        return await CURRENT.get_file(method.file_id)
    raise AssertionError(f"unexpected Telegram method: {name}")


@pytest.fixture(autouse=True)
def fake_telegram(monkeypatch):
    global CURRENT
    CURRENT = Recorder()
    monkeypatch.setattr(Bot, "send_message", _send_message)
    monkeypatch.setattr(Bot, "edit_message_text", _edit_message_text)
    monkeypatch.setattr(Bot, "answer_callback_query", _answer_callback_query)
    monkeypatch.setattr(Bot, "delete_message", _delete_message)
    monkeypatch.setattr(Bot, "restrict_chat_member", _restrict_chat_member)
    monkeypatch.setattr(Bot, "get_chat_member", _get_chat_member)
    monkeypatch.setattr(Bot, "get_file", _get_file)
    monkeypatch.setattr(Bot, "download_file", _download_file)
    monkeypatch.setattr(Bot, "__call__", _call)
    yield CURRENT
    CURRENT = None


class FakeService:
    def __init__(self) -> None:
        self.urls: dict[str, str] = {}
        self.files: dict[str, str] = {}
        self.calls: list[str] = []

    async def check_url(self, session, url: str) -> Outcome:
        self.calls.append(url)
        verdict = self.urls.get(url, "clean")
        reason = "clean" if verdict == "clean" else "ti_malicious"
        return Outcome(verdict, [reason], url)

    async def check_file(self, digest: str, size: int | None = None) -> Outcome:
        self.calls.append(digest)
        verdict = self.files.get(digest, "clean")
        reason = "clean" if verdict == "clean" else "hash_malicious"
        return Outcome(verdict, [reason], digest)


class FakeRedis:
    def __init__(self) -> None:
        self.counters: dict[str, int] = {}
        self.store: dict[str, str] = {}

    async def incr(self, key: str) -> int:
        self.counters[key] = self.counters.get(key, 0) + 1
        return self.counters[key]

    async def expire(self, key: str, ttl: int) -> bool:
        return True

    async def exists(self, key: str) -> int:
        return 1 if key in self.store else 0

    async def set(self, key: str, value: str, ex=None) -> None:
        self.store[key] = value


_DISPATCHER = Dispatcher()
_DISPATCHER.include_router(handlers.router)


class Harness:
    def __init__(self) -> None:
        self.engine = create_async_engine(
            "sqlite+aiosqlite://",
            poolclass=StaticPool,
            connect_args={"check_same_thread": False},
        )
        self.factory = async_sessionmaker(self.engine, expire_on_commit=False)
        self.redis = FakeRedis()
        self.service = FakeService()
        self.bot = Bot(TOKEN)
        self.rec = CURRENT
        self.settings = Settings(
            bot_token=TOKEN,
            ti_url_provider="none",
            ti_hash_provider="none",
            database_url="sqlite+aiosqlite://",
        )
        self.deps = Deps(
            settings=self.settings,
            redis=self.redis,
            http=None,
            cache=None,
            limiter=RateLimiter(self.redis),
            service=self.service,
        )
        self.dp = _DISPATCHER
        self.dp.workflow_data.clear()
        self.dp["deps"] = self.deps
        self.update_id = 0
        self._original_sessionmaker = handlers.sessionmaker

    async def __aenter__(self) -> Self:
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        @asynccontextmanager
        async def _session_cm():
            async with self.factory() as session:
                yield session

        handlers.sessionmaker = _session_cm
        return self

    async def __aexit__(self, *exc_info) -> None:
        handlers.sessionmaker = self._original_sessionmaker
        await self.engine.dispose()

    def _user(self, user_id: int) -> User:
        return User(id=user_id, is_bot=False, first_name="Tester", username="tester")

    async def send(
        self,
        text: str | None,
        *,
        chat_id: int = PRIVATE_CHAT,
        chat_type: str = "private",
        user_id: int = USER_ID,
        message_id: int = 500,
        document: Document | None = None,
    ) -> None:
        self.update_id += 1
        message = Message(
            message_id=message_id,
            date=datetime.now(UTC),
            chat=Chat(id=chat_id, type=chat_type),
            from_user=self._user(user_id),
            text=text,
            document=document,
        )
        await self.dp.feed_update(
            self.bot, Update(update_id=self.update_id, message=message)
        )

    async def click(
        self,
        data: str,
        *,
        chat_id: int = PRIVATE_CHAT,
        chat_type: str = "private",
        user_id: int = USER_ID,
        message_id: int = 600,
    ) -> None:
        self.update_id += 1
        message = Message(
            message_id=message_id,
            date=datetime.now(UTC),
            chat=Chat(id=chat_id, type=chat_type),
            from_user=self._user(user_id),
            text="",
        )
        callback = CallbackQuery(
            id=str(self.update_id),
            from_user=self._user(user_id),
            chat_instance="test",
            data=data,
            message=message,
        )
        await self.dp.feed_update(
            self.bot, Update(update_id=self.update_id, callback_query=callback)
        )

    async def last_text(self) -> str:
        return self.rec.sent[-1][1]

    async def last_scan(self) -> Scan:
        async with self.factory() as session:
            return (
                (await session.execute(select(Scan).order_by(Scan.id.desc())))
                .scalars()
                .one()
            )


@pytest.mark.asyncio
async def test_start_help_me_history():
    async with Harness() as h:
        await h.send("/start")
        assert "ScanBot" in await h.last_text()
        await h.send("/help")
        assert "/settings" in await h.last_text()
        await h.send("/me")
        assert "Scans: 0 total" in await h.last_text()
        await h.send("/history")
        assert "No scans yet" in await h.last_text()


@pytest.mark.asyncio
async def test_settings_toggles_and_persist():
    async with Harness() as h:
        await h.send("/settings")
        assert "Check links: ON" in await h.last_text()

        await h.click("settings:links")
        assert "Check links: OFF" in await h.last_text()

        await h.click("settings:lang")
        text = await h.last_text()
        assert "Language: Khmer" in text
        assert "ការកំណត់" in text

        await h.click("settings:files")
        assert "Check files: OFF" in await h.last_text()

        await h.click("settings:alerts")
        assert "Alerts: OFF" in await h.last_text()

        async with h.factory() as session:
            user = await session.get(UserModel, USER_ID)
            assert user is not None
            assert user.check_links is False
            assert user.check_files is False
            assert user.alerts is False
            assert user.language == "kh"


@pytest.mark.asyncio
async def test_clean_url_private_reply_and_history():
    async with Harness() as h:
        await h.send("check this https://example.com please", chat_id=PRIVATE_CHAT)
        assert "CLEAN" in await h.last_text()
        assert h.service.calls == ["https://example.com"]

        await h.send("/history", chat_id=PRIVATE_CHAT)
        history = await h.last_text()
        assert "example.com" in history
        assert "clean" in history


@pytest.mark.asyncio
async def test_dangerous_url_private_is_not_moderated():
    async with Harness() as h:
        h.service.urls["https://malware.example"] = "dangerous"
        await h.send("https://malware.example", chat_id=PRIVATE_CHAT)
        assert "DANGEROUS" in await h.last_text()
        assert h.rec.deleted == []
        assert h.rec.restricted == []


@pytest.mark.asyncio
async def test_group_dangerous_is_deleted_warned_and_restricted_once():
    async with Harness() as h:
        async with h.factory() as session:
            session.add(
                GroupSettings(
                    chat_id=GROUP_CHAT,
                    enabled=True,
                    allow_delete=True,
                    allow_restrict=True,
                )
            )
            await session.commit()

        h.service.urls["https://malware.example"] = "dangerous"
        await h.send(
            "https://malware.example",
            chat_id=GROUP_CHAT,
            chat_type="supergroup",
            user_id=GROUP_USER_ID,
            message_id=777,
        )

        assert (GROUP_CHAT, 777) in h.rec.deleted
        assert h.rec.restricted == [GROUP_USER_ID]
        assert len(h.rec.sent) == 1  # one warning, not one per reason
        assert "DANGEROUS" in h.rec.sent[0][1]


@pytest.mark.asyncio
async def test_group_clean_message_has_no_side_effects():
    async with Harness() as h:
        async with h.factory() as session:
            session.add(
                GroupSettings(
                    chat_id=GROUP_CHAT,
                    enabled=True,
                    allow_delete=True,
                    allow_restrict=True,
                )
            )
            await session.commit()

        await h.send(
            "https://example.com",
            chat_id=GROUP_CHAT,
            chat_type="supergroup",
            user_id=GROUP_USER_ID,
            message_id=778,
        )
        assert h.rec.deleted == []
        assert h.rec.restricted == []
        assert h.rec.sent == []


@pytest.mark.asyncio
async def test_group_protection_disabled_is_silent():
    async with Harness() as h:
        async with h.factory() as session:
            session.add(
                GroupSettings(
                    chat_id=GROUP_CHAT,
                    enabled=False,
                    allow_delete=True,
                    allow_restrict=True,
                )
            )
            await session.commit()

        h.service.urls["https://malware.example"] = "dangerous"
        await h.send(
            "https://malware.example",
            chat_id=GROUP_CHAT,
            chat_type="supergroup",
            user_id=GROUP_USER_ID,
            message_id=779,
        )
        assert h.rec.deleted == []
        assert h.rec.sent == []


@pytest.mark.asyncio
async def test_rate_limit_after_ten_checks():
    async with Harness() as h:
        for i in range(10):
            await h.send(f"https://example.com/{i}")
        assert len(h.rec.sent) == 10

        await h.send("https://example.com/10")
        assert "Too many checks" in await h.last_text()
        assert len(h.rec.sent) == 11
        assert len(h.service.calls) == 10


@pytest.mark.asyncio
async def test_document_is_hashed_streamed_and_scanned():
    async with Harness() as h:
        h.service.files[APK_SHA] = "dangerous"
        document = Document(
            file_id="file-1",
            file_unique_id="unique-1",
            file_name="apk.bin",
            mime_type="application/vnd.android.package-archive",
            file_size=len(APK_BYTES),
        )
        await h.send(None, document=document)

        assert h.rec.downloads == ["fake/apk.bin"]
        assert "DANGEROUS" in await h.last_text()

        scan = await h.last_scan()
        assert scan.kind == "file"
        assert scan.subject == APK_SHA


@pytest.mark.asyncio
async def test_document_too_large_is_rejected_without_download():
    async with Harness() as h:
        document = Document(
            file_id="file-big",
            file_unique_id="unique-big",
            file_name="big.apk",
            mime_type="application/vnd.android.package-archive",
            file_size=20 * 1024 * 1024 + 1,
        )
        await h.send(None, document=document)

        assert "larger than 20 MB" in await h.last_text()
        assert h.rec.downloads == []


@pytest.mark.asyncio
async def test_group_settings_requires_admin():
    async with Harness() as h:
        await h.click(
            "group:enabled",
            chat_id=GROUP_CHAT,
            chat_type="supergroup",
            user_id=GROUP_USER_ID,
        )
        assert h.rec.alerts and h.rec.alerts[-1][1] == "Admins only"
        assert h.rec.alerts[-1][2] is True


@pytest.mark.asyncio
async def test_group_settings_admin_toggle():
    async with Harness() as h:
        h.rec.admin_ids = {GROUP_USER_ID}

        await h.send(
            "/settings",
            chat_id=GROUP_CHAT,
            chat_type="supergroup",
            user_id=GROUP_USER_ID,
        )
        assert "Group protection" in await h.last_text()

        await h.click(
            "group:enabled",
            chat_id=GROUP_CHAT,
            chat_type="supergroup",
            user_id=GROUP_USER_ID,
        )
        assert "Protection: ON" in await h.last_text()
