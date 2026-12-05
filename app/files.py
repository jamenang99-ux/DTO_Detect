"""Streaming SHA-256 for Telegram downloads. Never writes the file to disk."""

from __future__ import annotations

import hashlib

from aiogram import Bot
from aiogram.types import File


class FileTooLarge(Exception):
    pass


class HashSink:
    """Minimal write-only sink that hashes as data flows through."""

    def __init__(self, limit: int) -> None:
        self._limit = limit
        self._hash = hashlib.sha256()
        self.size = 0

    def write(self, chunk: bytes) -> int:
        self.size += len(chunk)
        if self.size > self._limit:
            raise FileTooLarge(f"file exceeds {self._limit} bytes")
        self._hash.update(chunk)
        return len(chunk)

    def flush(self) -> None:  # pragma: no cover - interface compatibility
        return None

    def tell(self) -> int:
        return self.size

    @property
    def hexdigest(self) -> str:
        return self._hash.hexdigest()


async def hash_downloaded_file(bot: Bot, file: File, limit: int) -> tuple[str, int]:
    if file.file_size is not None and file.file_size > limit:
        raise FileTooLarge(f"file is {file.file_size} bytes (limit {limit})")
    tg_file = await bot.get_file(file.file_id)
    if not tg_file.file_path:
        raise ValueError("Telegram did not return a file path")
    sink = HashSink(limit)
    await bot.download_file(tg_file.file_path, sink)
    return sink.hexdigest, sink.size
