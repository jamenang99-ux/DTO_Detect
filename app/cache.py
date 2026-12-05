"""Redis verdict cache with per-verdict TTLs."""

from __future__ import annotations

import json

TTL_SECONDS = {
    "clean": 2 * 60 * 60,  # 2h
    "suspicious": 12 * 60 * 60,  # 12h
    "dangerous": 7 * 24 * 60 * 60,  # 7d
}


class ScanCache:
    def __init__(self, redis) -> None:
        self._redis = redis

    @staticmethod
    def _key(namespace: str, key: str) -> str:
        return f"scan:{namespace}:{key}"

    async def get(self, namespace: str, key: str) -> tuple[str, list[str]] | None:
        raw = await self._redis.get(self._key(namespace, key))
        if raw is None:
            return None
        try:
            data = json.loads(raw)
            return str(data["verdict"]), [str(code) for code in data["reasons"]]
        except (ValueError, KeyError, TypeError):
            return None

    async def set(
        self, namespace: str, key: str, verdict: str, reasons: list[str]
    ) -> None:
        await self._redis.set(
            self._key(namespace, key),
            json.dumps({"verdict": verdict, "reasons": reasons}),
            ex=TTL_SECONDS.get(verdict, 3600),
        )
