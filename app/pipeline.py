"""Scan orchestration: shortener expansion -> blocklist -> TI -> heuristics -> verdict."""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime

import httpx

from app.blocklist import check_blocklist
from app.cache import ScanCache
from app.heuristics import RdapLookup, detect
from app.normalize import NormalizedUrl, normalize_url
from app.providers import HashProvider, UrlProvider
from app.scorer import combine
from app.shorteners import is_shortener

ExpandFn = Callable[[str], Awaitable[str | None]]


@dataclass
class Outcome:
    verdict: str
    reasons: list[str]
    subject: str
    cached: bool = False


@dataclass
class ScanService:
    url_provider: UrlProvider
    hash_provider: HashProvider | None = None
    http: httpx.AsyncClient | None = None
    cache: ScanCache | None = None
    rdap_lookup: RdapLookup | None = None
    expand: ExpandFn | None = None
    use_blocklist: bool = True
    strip_all_query: bool = True

    def __post_init__(self) -> None:
        if self.rdap_lookup is None and self.http is not None:
            from app.heuristics import rdap_creation_date

            async def _default(host: str) -> datetime | None:
                return await rdap_creation_date(self.http, host)

            self.rdap_lookup = _default

    async def _expand(self, norm: NormalizedUrl) -> tuple[NormalizedUrl, bool]:
        expand = self.expand or self._http_expand
        final = await expand(norm.url)
        if final:
            expanded = normalize_url(final, strip_all_query=self.strip_all_query)
            if expanded is not None:
                return expanded, False
        return norm, True

    async def _http_expand(self, url: str) -> str | None:
        if self.http is None:
            return None
        try:
            response = await self.http.get(
                url,
                follow_redirects=True,
                timeout=5.0,
            )
            return str(response.url) if response.url else None
        except httpx.HTTPError:
            return None

    def _heuristic_list(self, codes: list[str]) -> list[tuple[str, dict]]:
        return [(code, {}) for code in codes]

    async def check_url(self, session, url: str) -> Outcome:
        original = normalize_url(url, strip_all_query=self.strip_all_query)
        if original is None:
            return Outcome("suspicious", ["unparseable_url"], (url or "")[:2048])

        cache_key = original.cache_key
        if self.cache is not None:
            cached = await self.cache.get("url", cache_key)
            if cached is not None:
                verdict, reasons = cached
                return Outcome(verdict, reasons, cache_key, cached=True)

        norm = original
        unresolved = False
        if is_shortener(original.host):
            norm, unresolved = await self._expand(original)

        blocked = False
        if self.use_blocklist:
            blocked, _reason = await check_blocklist(session, norm)

        if blocked:
            outcome = Outcome("dangerous", ["blocklist_hit"], norm.cache_key)
        else:
            try:
                ti = await self.url_provider.check(norm.url)
            except Exception:  # noqa: BLE001 - outage must not fail the scan
                # Provider outage is not a detection and not a clean bill of
                # health; heuristics still run, but we do not fail the scan.
                ti = None
            codes = await detect(norm, self.rdap_lookup)
            if unresolved:
                codes.append("shortener_unresolved")
            heuristics = self._heuristic_list(codes)
            verdict, reasons = combine(ti=ti, heuristics=heuristics)
            outcome = Outcome(verdict, reasons, norm.cache_key)

        if self.cache is not None:
            await self.cache.set("url", cache_key, outcome.verdict, outcome.reasons)
        return outcome

    async def check_file(self, sha256: str, *, size: int | None = None) -> Outcome:
        key = f"file:{sha256}"
        if self.cache is not None:
            cached = await self.cache.get("file", sha256)
            if cached is not None:
                verdict, reasons = cached
                return Outcome(verdict, reasons, key, cached=True)

        if self.hash_provider is None:
            return Outcome("suspicious", ["hash_unknown"], key)

        try:
            result = await self.hash_provider.check(sha256)
        except Exception:  # noqa: BLE001 - provider failure is not a verdict
            # Provider failure is not evidence of safety, but it is also not a
            # detection: keep the verdict out of "dangerous".
            result = "unknown"

        verdict, reasons = combine(hash_result=result)
        outcome = Outcome(verdict, reasons, key)
        if self.cache is not None:
            await self.cache.set("file", sha256, outcome.verdict, outcome.reasons)
        return outcome
