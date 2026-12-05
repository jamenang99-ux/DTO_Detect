import asyncio

from app.cache import ScanCache
from app.models import BlocklistEntry
from app.pipeline import ScanService
from app.providers import HashProvider, UrlProvider


class FakeUrlProvider(UrlProvider):
    name = "fake"

    def __init__(self, mapping: dict[str, str] | None = None) -> None:
        self.mapping = mapping or {}
        self.calls: list[str] = []

    async def check(self, url: str) -> str:
        self.calls.append(url)
        for key, verdict in self.mapping.items():
            if key in url:
                return verdict
        return "clean"


class FakeHashProvider(HashProvider):
    name = "fake-hash"

    def __init__(self, result: str) -> None:
        self.result = result
        self.calls: list[str] = []

    async def check(self, sha256: str) -> str:
        self.calls.append(sha256)
        return self.result


class FakeRedis:
    def __init__(self) -> None:
        self.store: dict[str, str] = {}

    async def get(self, key):
        return self.store.get(key)

    async def set(self, key, value, ex=None):
        self.store[key] = value


def make_service(**kwargs) -> ScanService:
    kwargs.setdefault("url_provider", FakeUrlProvider())
    kwargs.setdefault("use_blocklist", False)
    return ScanService(**kwargs)


def test_threat_intel_malicious_is_dangerous():
    provider = FakeUrlProvider({"example.com": "malicious"})
    service = make_service(url_provider=provider)
    outcome = asyncio.run(service.check_url(None, "https://example.com/x"))
    assert outcome.verdict == "dangerous"
    assert "ti_malicious" in outcome.reasons


def test_heuristics_only_is_suspicious_not_dangerous():
    provider = FakeUrlProvider({"faceb0ok.com": "clean"})
    service = make_service(url_provider=provider)
    outcome = asyncio.run(service.check_url(None, "https://faceb0ok.com/login"))
    assert outcome.verdict == "suspicious"
    assert "brand_lookalike" in outcome.reasons


def test_clean_url():
    service = make_service()
    outcome = asyncio.run(service.check_url(None, "https://example.com/page"))
    assert outcome.verdict == "clean"
    assert outcome.reasons == []


def test_unparseable_url_is_suspicious():
    service = make_service()
    outcome = asyncio.run(service.check_url(None, "not a url"))
    assert outcome.verdict == "suspicious"
    assert "unparseable_url" in outcome.reasons


def test_shortener_expanded_before_checking():
    provider = FakeUrlProvider({"example.com": "clean"})

    async def expand(url: str) -> str | None:
        return "https://example.com/landing"

    service = make_service(url_provider=provider, expand=expand)
    outcome = asyncio.run(service.check_url(None, "https://bit.ly/abc"))
    assert outcome.verdict == "clean"
    assert provider.calls == ["https://example.com/landing"]


def test_provider_receives_query_stripped_url():
    provider = FakeUrlProvider()
    service = make_service(url_provider=provider)
    asyncio.run(
        service.check_url(None, "https://example.com/p?token=secret&utm_source=embed")
    )
    assert provider.calls == ["https://example.com/p"]


def test_provider_receives_query_when_strip_disabled():
    provider = FakeUrlProvider()
    service = make_service(url_provider=provider, strip_all_query=False)
    asyncio.run(service.check_url(None, "https://example.com/p?a=1&utm_source=embed"))
    assert provider.calls == ["https://example.com/p?a=1"]


def test_expanded_url_query_stripped_before_provider():
    provider = FakeUrlProvider()

    async def expand(url: str) -> str | None:
        return "https://example.com/landing?token=secret"

    service = make_service(url_provider=provider, expand=expand)
    asyncio.run(service.check_url(None, "https://bit.ly/abc"))
    assert provider.calls == ["https://example.com/landing"]


def test_unresolved_shortener_is_suspicious():
    async def expand(url: str) -> str | None:
        return None

    service = make_service(expand=expand)
    outcome = asyncio.run(service.check_url(None, "https://bit.ly/abc"))
    assert outcome.verdict == "suspicious"
    assert "shortener_unresolved" in outcome.reasons


def test_cache_avoids_second_provider_call():
    provider = FakeUrlProvider()
    service = make_service(url_provider=provider, cache=ScanCache(FakeRedis()))
    asyncio.run(service.check_url(None, "https://example.com/one"))
    asyncio.run(service.check_url(None, "https://example.com/two"))
    assert len(provider.calls) == 1


async def test_blocklist_hit_is_dangerous(session):
    session.add(
        BlocklistEntry(
            id=1, pattern="blocked.example", match_type="domain", reason="test"
        )
    )
    await session.commit()

    service = make_service(use_blocklist=True)
    outcome = await service.check_url(session, "https://sub.blocked.example/x")
    assert outcome.verdict == "dangerous"
    assert outcome.reasons == ["blocklist_hit"]


def test_hash_malicious_is_dangerous():
    service = make_service(hash_provider=FakeHashProvider("malicious"))
    outcome = asyncio.run(service.check_file("a" * 64))
    assert outcome.verdict == "dangerous"
    assert "hash_malicious" in outcome.reasons


def test_unknown_hash_is_suspicious():
    service = make_service(hash_provider=FakeHashProvider("unknown"))
    outcome = asyncio.run(service.check_file("b" * 64))
    assert outcome.verdict == "suspicious"
    assert "hash_unknown" in outcome.reasons


def test_hash_provider_failure_is_not_dangerous():
    class Broken(FakeHashProvider):
        async def check(self, sha256: str) -> str:
            raise RuntimeError("upstream down")

    service = make_service(hash_provider=Broken("clean"))
    outcome = asyncio.run(service.check_file("c" * 64))
    assert outcome.verdict == "suspicious"


def test_build_deps_propagates_query_policy():
    from app.bot_deps import build_deps
    from app.config import Settings

    settings = Settings(
        bot_token="123:TEST",
        ti_url_provider="none",
        ti_hash_provider="none",
        strip_all_query=False,
    )
    deps = build_deps(settings)
    assert deps.service.strip_all_query is False
