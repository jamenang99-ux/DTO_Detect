"""Deterministic heuristics. None of these can produce a 'dangerous' verdict alone."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta

import httpx

from app.normalize import NormalizedUrl

TLD_RISK = {
    "tk",
    "ml",
    "ga",
    "cf",
    "gq",
    "xyz",
    "top",
    "zip",
    "mov",
    "work",
    "click",
    "loan",
    "download",
    "review",
    "country",
    "kim",
    "cam",
    "gdn",
    "mom",
    "bid",
    "party",
}

BRANDS = (
    "facebook",
    "instagram",
    "telegram",
    "whatsapp",
    "tiktok",
    "google",
    "microsoft",
    "paypal",
    "netflix",
    "amazon",
    "apple",
    "bank",
    "aba",
    "wing",
    "roblox",
    "steam",
)

RdapLookup = Callable[[str], Awaitable[datetime | None]]


def levenshtein(left: str, right: str) -> int:
    if left == right:
        return 0
    if not left:
        return len(right)
    if not right:
        return len(left)
    previous = list(range(len(right) + 1))
    for i, lc in enumerate(left, start=1):
        current = [i]
        for j, rc in enumerate(right, start=1):
            current.append(
                min(
                    previous[j] + 1,
                    current[j - 1] + 1,
                    previous[j - 1] + (lc != rc),
                )
            )
        previous = current
    return previous[-1]


def lookalike_brand(norm: NormalizedUrl) -> str | None:
    host = norm.host_unicode if not norm.has_punycode else norm.host
    labels = [label for label in host.lower().split(".") if label]
    for brand in BRANDS:
        if norm.registrable in (brand, f"{brand}.com"):
            continue
        for label in labels:
            if label == brand and len(brand) >= 5:
                return brand
            if len(label) >= 5 and levenshtein(label, brand) <= 2:
                return brand
    return None


async def detect(
    norm: NormalizedUrl,
    rdap_lookup: RdapLookup | None = None,
    *,
    now: datetime | None = None,
) -> list[str]:
    reasons: list[str] = []
    if norm.is_ip:
        reasons.append("ip_literal")
    if norm.has_punycode:
        reasons.append("punycode")
    if norm.has_homoglyph:
        reasons.append("homoglyph")

    tld = norm.registrable.rsplit(".", 1)[-1].lower()
    if tld in TLD_RISK:
        reasons.append("tld_risk")

    if lookalike_brand(norm):
        reasons.append("brand_lookalike")

    if rdap_lookup is not None:
        created = await rdap_lookup(norm.host)
        if created is not None:
            now = now or datetime.now(UTC)
            if created.tzinfo is None:
                created = created.replace(tzinfo=UTC)
            if now - created < timedelta(days=30):
                reasons.append("domain_new")
    return reasons


async def rdap_creation_date(
    http: httpx.AsyncClient, host: str, timeout: float = 4.0
) -> datetime | None:
    try:
        response = await http.get(
            f"https://rdap.org/domain/{host}",
            timeout=timeout,
            follow_redirects=True,
        )
        if response.status_code != 200:
            return None
        for event in response.json().get("events", []):
            if event.get("eventAction") == "registration":
                return datetime.fromisoformat(event["eventDate"])
    except (httpx.HTTPError, ValueError, KeyError):
        return None
    return None


async def no_rdap(host: str) -> None:
    await asyncio.sleep(0)
