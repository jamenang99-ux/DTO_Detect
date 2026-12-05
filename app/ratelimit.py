"""Per-user fixed-window rate limiting (10 requests/minute by default)."""

from __future__ import annotations

import time


class RateLimiter:
    def __init__(self, redis, limit: int = 10, window: int = 60) -> None:
        self._redis = redis
        self._limit = limit
        self._window = window

    async def allow(self, user_id: int) -> tuple[bool, int]:
        bucket = int(time.time()) // self._window
        key = f"rl:{user_id}:{bucket}"
        count = await self._redis.incr(key)
        if count == 1:
            await self._redis.expire(key, self._window * 2)
        return count <= self._limit, count
