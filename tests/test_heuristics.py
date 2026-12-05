from datetime import UTC, datetime, timedelta

from app.heuristics import detect, levenshtein, lookalike_brand
from app.normalize import NormalizedUrl, normalize_url


def test_levenshtein_basic():
    assert levenshtein("facebook", "faceb0ok") == 1
    assert levenshtein("facebook", "facebook") == 0
    assert levenshtein("", "abc") == 3


def test_tld_risk():
    norm = NormalizedUrl(
        raw="http://bad.tk/",
        url="http://bad.tk/",
        host="bad.tk",
        host_unicode="bad.tk",
        registrable="bad.tk",
        is_ip=False,
        has_punycode=False,
        has_homoglyph=False,
    )
    assert "tld_risk" in __import__("asyncio").run(detect(norm))


def test_punycode_and_homoglyph_flags():
    puny = normalize_url("http://xn--e1afmkfd.xn--p1ai/")
    assert puny is not None
    assert "punycode" in __import__("asyncio").run(detect(puny))

    homoglyph = normalize_url("http://facebаok.com/")
    assert homoglyph is not None
    found = __import__("asyncio").run(detect(homoglyph))
    assert "homoglyph" in found


def test_lookalike_brand_levenshtein():
    norm = normalize_url("http://faceb0ok.com/login")
    assert norm is not None
    assert lookalike_brand(norm) == "facebook"
    assert "brand_lookalike" in __import__("asyncio").run(detect(norm))


def test_domain_new_flag():
    norm = normalize_url("https://example.com/")
    recent = datetime.now(UTC) - timedelta(days=10)

    async def rdap(_host):
        return recent

    assert "domain_new" in __import__("asyncio").run(detect(norm, rdap))


def test_old_domain_not_new():
    norm = normalize_url("https://example.com/")
    old = datetime.now(UTC) - timedelta(days=400)

    async def rdap(_host):
        return old

    assert __import__("asyncio").run(detect(norm, rdap)) == []


def test_ip_literal():
    norm = normalize_url("http://203.0.113.9/x")
    assert norm is not None
    assert "ip_literal" in __import__("asyncio").run(detect(norm))
