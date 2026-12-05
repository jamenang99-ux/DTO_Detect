from app.ratelimit import RateLimiter


class FakeRateRedis:
    def __init__(self) -> None:
        self.store: dict[str, int] = {}
        self.expiries: dict[str, int] = {}

    async def incr(self, key: str) -> int:
        self.store[key] = self.store.get(key, 0) + 1
        return self.store[key]

    async def expire(self, key: str, ttl: int) -> bool:
        self.expiries[key] = ttl
        return True


async def test_allows_up_to_limit():
    redis = FakeRateRedis()
    limiter = RateLimiter(redis, limit=10, window=60)
    results = [await limiter.allow(42) for _ in range(11)]
    assert results[:10] == [(True, i + 1) for i in range(10)]
    assert results[10] == (False, 11)
    assert redis.expiries


async def test_different_users_have_separate_counters():
    redis = FakeRateRedis()
    limiter = RateLimiter(redis, limit=2, window=60)
    await limiter.allow(1)
    await limiter.allow(1)
    allowed, _ = await limiter.allow(2)
    assert allowed is True
