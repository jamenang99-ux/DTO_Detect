"""Telegram entrypoint: polling or webhook, plus a /health endpoint."""

from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.webhook.aiohttp_server import SimpleRequestHandler
from aiohttp import web

from app.bot_deps import build_deps, close_deps
from app.config import get_settings
from app.db import ping, ping_redis
from app.handlers import router
from app.logging_conf import configure_logging

log = logging.getLogger("scanbot")


async def health(_: web.Request) -> web.Response:
    try:
        await ping()
        db = "ok"
    except Exception:  # noqa: BLE001 - never leak details to the probe
        db = "error"
    try:
        await ping_redis()
        redis = "ok"
    except Exception:  # noqa: BLE001 - never leak details to the probe
        redis = "error"
    ok = db == "ok" and redis == "ok"
    return web.json_response(
        {"status": "ok" if ok else "degraded", "db": db, "redis": redis},
        status=200 if ok else 503,
    )


def build_dispatcher() -> Dispatcher:
    dp = Dispatcher()
    dp.include_router(router)
    return dp


async def _webhook(settings, bot: Bot, dp: Dispatcher) -> None:
    app = web.Application()
    app.router.add_get("/health", health)
    SimpleRequestHandler(
        dispatcher=dp, bot=bot, secret_token=settings.webhook_secret
    ).register(app, path="/webhook")
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", 8080).start()
    await bot.set_webhook(
        url=settings.webhook_url,
        secret_token=settings.webhook_secret,
        allowed_updates=["message", "callback_query"],
    )
    log.info("webhook armed at %s", settings.webhook_url)
    try:
        await asyncio.Event().wait()
    finally:
        await bot.delete_webhook(drop_pending_updates=True)
        await runner.cleanup()


async def _polling(bot: Bot, dp: Dispatcher) -> None:
    await bot.delete_webhook(drop_pending_updates=False)
    log.info("polling started")
    await dp.start_polling(bot, allowed_updates=["message", "callback_query"])


async def run(settings) -> None:
    await ping()
    deps = build_deps(settings)
    bot = Bot(
        settings.bot_token,
        default=DefaultBotProperties(
            parse_mode="HTML", link_preview_options={"is_disabled": True}
        ),
    )
    dp = build_dispatcher()
    dp["deps"] = deps
    try:
        if settings.bot_mode == "webhook":
            await _webhook(settings, bot, dp)
        else:
            await _polling(bot, dp)
    finally:
        await close_deps(deps)
        await bot.session.close()


def main() -> None:
    settings = get_settings()
    settings.validate()
    configure_logging(settings.log_level)
    try:
        asyncio.run(run(settings))
    except (KeyboardInterrupt, SystemExit):
        pass


if __name__ == "__main__":
    main()
