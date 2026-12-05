from app.pipeline import ScanService
from app.providers import UrlProvider


class FixedProvider(UrlProvider):
    name = "fixed"

    def __init__(self, result: str) -> None:
        self.result = result

    async def check(self, url: str) -> str:
        return self.result


CASES = [
    # url, provider verdict, expected verdict
    ("https://example.com", "clean", "clean"),
    ("https://www.example.com", "clean", "clean"),
    ("https://example.com/path?a=1&utm_source=x", "clean", "clean"),
    ("https://sub.example.co.uk/path", "clean", "clean"),
    ("https://www.instagram.com", "clean", "clean"),
    ("https://t.me/somechannel", "clean", "clean"),
    ("https://api.example.com/v1/clean", "clean", "clean"),
    ("https://www.pytorch.org", "clean", "clean"),
    ("http://faceb0ok.com/login", "clean", "suspicious"),
    ("https://sub.scam.example/login", "clean", "clean"),
    ("http://xn--e1afmkfd.xn--p1ai/", "clean", "suspicious"),
    ("http://facebаok.com/", "clean", "suspicious"),
    ("http://192.0.2.10/x", "clean", "suspicious"),
    ("https://micros0ft.com/login", "clean", "suspicious"),
    ("https://paypa1.com/", "clean", "suspicious"),
    ("https://foo.bar.xyz/", "clean", "suspicious"),
    ("https://secure-login.example/", "clean", "clean"),
    ("https://facebook.com.evil.example/", "clean", "suspicious"),
    ("https://bit.ly/abc", "clean", "clean"),
    ("https://evil.example/login", "malicious", "dangerous"),
    ("https://sus.example/path?x=1", "suspicious", "suspicious"),
    ("https://bad.host/", "malicious", "dangerous"),
]


async def test_url_corpus() -> None:
    async def expand(url: str) -> str | None:
        if "bit.ly" in url:
            return "https://example.com/landing"
        return None

    for url, provider_result, expected in CASES:
        service = ScanService(
            url_provider=FixedProvider(provider_result),
            expand=expand,
            use_blocklist=False,
        )
        outcome = await service.check_url(None, url)
        assert outcome.verdict == expected, (url, outcome.verdict, outcome.reasons)


def test_url_corpus_has_coverage() -> None:
    verdicts = {expected for _, _, expected in CASES}
    assert verdicts == {"clean", "suspicious", "dangerous"}
    assert len(CASES) >= 20
    assert any("xn--" in url for url, _, _ in CASES)
    assert any("bit.ly" in url for url, _, _ in CASES)
