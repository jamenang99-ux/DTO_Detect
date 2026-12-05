"""Runtime dependencies shared by the dispatcher."""

from __future__ import annotations

from dataclasses import dataclass

import httpx
from redis.asyncio import Redis

from app.cache import ScanCache
from app.config import Settings
from app.pipeline import ScanService
from app.providers import build_providers
from app.ratelimit import RateLimiter


@dataclass
class Deps:
    settings: Settings
    redis: Redis
    http: httpx.AsyncClient
    cache: ScanCache
    limiter: RateLimiter
    service: ScanService


def build_deps(settings: Settings) -> Deps:
    redis = Redis.from_url(settings.redis_url, decode_responses=True)
    http = httpx.AsyncClient(
        timeout=settings.http_timeout_seconds,
        max_redirects=5,
        follow_redirects=False,
        headers={"User-Agent": "ScanBot/0.1"},
    )
    url_provider, hash_provider = build_providers(http, settings)
    cache = ScanCache(redis)
    limiter = RateLimiter(redis)
    service = ScanService(
        url_provider=url_provider,
        hash_provider=hash_provider,
        http=http,
        cache=cache,
        strip_all_query=settings.strip_all_query,
    )
    return Deps(
        settings=settings,
        redis=redis,
        http=http,
        cache=cache,
        limiter=limiter,
        service=service,
    )


async def close_deps(deps: Deps) -> None:
    await deps.http.aclose()
    await deps.redis.aclose()
