from app.normalize import normalize_url


def test_strips_tracking_parameters_keeps_path():
    norm = normalize_url(
        "https://Example.COM/p?a=1&utm_source=x&fbclid=abc#frag",
        strip_all_query=False,
    )
    assert norm is not None
    assert norm.host == "example.com"
    assert norm.url == "https://example.com/p?a=1"


def test_strips_all_query_parameters_by_default():
    norm = normalize_url("https://example.com/p?a=1&b=2&token=secret&utm_source=x")
    assert norm is not None
    assert norm.url == "https://example.com/p"


def test_keeps_query_when_strip_disabled():
    norm = normalize_url(
        "https://example.com/p?a=1&utm_source=x", strip_all_query=False
    )
    assert norm is not None
    assert norm.url == "https://example.com/p?a=1"


def test_registrable_domain_uses_multi_part_suffix():
    norm = normalize_url("https://sub.example.co.uk/path")
    assert norm is not None
    assert norm.registrable == "example.co.uk"


def test_punycode_and_unicode_host():
    norm = normalize_url("http://пример.рф/login")
    assert norm is not None
    assert norm.has_punycode
    assert norm.host.startswith("xn--")
    assert "пример" in norm.host_unicode


def test_homoglyph_detected():
    # Cyrillic 'а' inside a Latin-looking domain.
    norm = normalize_url("http://facebаok.com/login")
    assert norm is not None
    assert norm.has_homoglyph


def test_ip_literal():
    norm = normalize_url("http://192.0.2.10/x")
    assert norm is not None
    assert norm.is_ip
    assert norm.host == "192.0.2.10"


def test_invalid_returns_none():
    assert normalize_url("not a url") is None
    assert normalize_url("") is None
