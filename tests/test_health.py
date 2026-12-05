from aiohttp import web
from aiohttp.test_utils import TestClient, TestServer

from app import main


def _app() -> web.Application:
    app = web.Application()
    app.router.add_get("/health", main.health)
    return app


async def test_health_ok_when_db_and_redis_are_up(monkeypatch):
    async def ok():
        return None

    monkeypatch.setattr(main, "ping", ok)
    monkeypatch.setattr(main, "ping_redis", ok)

    async with TestClient(TestServer(_app())) as client:
        response = await client.get("/health")
        assert response.status == 200
        assert await response.json() == {
            "status": "ok",
            "db": "ok",
            "redis": "ok",
        }


async def test_health_reports_redis_error(monkeypatch):
    async def ok():
        return None

    async def broken():
        raise RuntimeError("redis down")

    monkeypatch.setattr(main, "ping", ok)
    monkeypatch.setattr(main, "ping_redis", broken)

    async with TestClient(TestServer(_app())) as client:
        response = await client.get("/health")
        assert response.status == 503
        body = await response.json()
        assert body["db"] == "ok"
        assert body["redis"] == "error"
        assert body["status"] == "degraded"
