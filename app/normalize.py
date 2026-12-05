"""Normalization: IDNA, tracking-parameter stripping, punycode/homoglyph flags."""

from __future__ import annotations

import ipaddress
import re
from dataclasses import dataclass
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

_TRACKING = re.compile(
    r"^(utm_[a-z_]+|fbclid|gclid|igshid|mc_cid|mc_eid|ref_src|share_id|spm)$",
    re.IGNORECASE,
)

# Deliberately small; a production build should ship the full public suffix list.
_MULTI_PART_SUFFIXES = {
    "co.uk",
    "org.uk",
    "ac.uk",
    "com.au",
    "net.au",
    "co.th",
    "co.kr",
    "com.br",
    "co.jp",
    "com.cn",
    "co.id",
    "com.sg",
    "com.hk",
    "co.za",
}


@dataclass(frozen=True)
class NormalizedUrl:
    raw: str
    url: str  # normalized, tracking stripped, safe to send to a TI provider
    host: str  # punycode, lowercase
    host_unicode: str
    registrable: str
    is_ip: bool
    has_punycode: bool
    has_homoglyph: bool

    @property
    def cache_key(self) -> str:
        return self.host


def _script(ch: str) -> str | None:
    cp = ord(ch)
    if 0x300 <= cp <= 0x036F:
        return None
    if ch.isascii():
        return "latin" if ch.isalpha() else None
    if 0x0400 <= cp <= 0x04FF:
        return "cyrillic"
    if 0x0370 <= cp <= 0x03FF:
        return "greek"
    if 0x0530 <= cp <= 0x058F:
        return "armenian"
    if 0x0600 <= cp <= 0x06FF:
        return "arabic"
    return None


def _has_homoglyph(host_unicode: str) -> bool:
    scripts = {s for ch in host_unicode if (s := _script(ch))}
    return len(scripts) > 1


def _to_punycode(host: str) -> str:
    try:
        return host.encode("idna").decode("ascii")
    except (UnicodeError, ValueError):
        return host


def _from_punycode(host: str) -> str:
    try:
        return host.encode("ascii").decode("idna")
    except (UnicodeError, ValueError):
        return host


def _registrable(host: str) -> str:
    labels = host.split(".")
    if len(labels) <= 2:
        return host
    if ".".join(labels[-2:]) in _MULTI_PART_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def normalize_url(raw: str, strip_all_query: bool = True) -> NormalizedUrl | None:
    """Normalize a URL.

    By default every query parameter is removed before the URL is used for a
    provider lookup or cached, so tracking/session data never leaves the
    bot. Set strip_all_query=False to keep non-tracking parameters.
    """
    candidate = (raw or "").strip().strip("<>")
    if not candidate:
        return None
    if not re.match(r"^https?://", candidate, re.IGNORECASE):
        if re.match(r"^[^\s/]+\.[^\s/]{2,}(?:/\S*)?$", candidate):
            candidate = "https://" + candidate
        else:
            return None

    try:
        parts = urlsplit(candidate)
        host = parts.hostname
        if not host:
            return None
        port = parts.port
    except ValueError:
        return None

    scheme = parts.scheme.lower()
    host_unicode = _from_punycode(host)
    host_puny = _to_punycode(host_unicode)
    if port in (80, 443):
        port = None

    path = parts.path or "/"
    query = ""
    if parts.query and not strip_all_query:
        kept = [
            (k, v)
            for k, v in parse_qsl(parts.query, keep_blank_values=True)
            if not _TRACKING.match(k)
        ]
        query = urlencode(kept)

    netloc = host_puny
    if port:
        netloc = f"{host_puny}:{port}"
    normalized = urlunsplit((scheme, netloc, path, query, ""))

    try:
        ip = ipaddress.ip_address(host_puny)
        is_ip = True
        host_puny = str(ip)
        host_unicode = host_puny
    except ValueError:
        is_ip = False

    return NormalizedUrl(
        raw=raw,
        url=normalized,
        host=host_puny,
        host_unicode=host_unicode,
        registrable=_registrable(host_puny),
        is_ip=is_ip,
        has_punycode="xn--" in host_puny,
        has_homoglyph=_has_homoglyph(host_unicode),
    )
