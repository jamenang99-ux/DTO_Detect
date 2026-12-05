"""Threat-intelligence providers (pluggable). Verdicts: clean/suspicious/malicious/unknown."""

from __future__ import annotations

import asyncio
import logging
from enum import Enum

import httpx

log = logging.getLogger("scanbot.providers")

RETRIES = 2
BACKOFF = 0.5


class UrlVerdict(str, Enum):
    CLEAN = "clean"
    SUSPICIOUS = "suspicious"
    MALICIOUS = "malicious"
    UNAVAILABLE = "unavailable"


class HashVerdict(str, Enum):
    CLEAN = "clean"
    SUSPICIOUS = "suspicious"
    MALICIOUS = "malicious"
    UNKNOWN = "unknown"


class ProviderError(RuntimeError):
    pass


class UrlProvider:
    name = "base"

    async def check(self, url: str) -> str:
        raise NotImplementedError

    async def close(self) -> None:
        return None


class HashProvider:
    name = "base"

    async def check(self, sha256: str) -> str:
        raise NotImplementedError

    async def close(self) -> None:
        return None


class _Retrying:
    retries = RETRIES

    async def _wait(self, attempt: int, response: httpx.Response | None = None) -> None:
        delay = BACKOFF * (2**attempt)
        if response is not None:
            retry_after = response.headers.get("retry-after")
            if retry_after and retry_after.isdigit():
                delay = max(delay, min(int(retry_after), 10))
        await asyncio.sleep(delay)


class WebRiskProvider(_Retrying, UrlProvider):
    name = "web_risk"

    def __init__(self, http: httpx.AsyncClient, api_key: str) -> None:
        self._http = http
        self._key = api_key

    async def check(self, url: str) -> str:
        params = {
            "threatTypes": "MALWARE,SOCIAL_ENGINEERING,UNWANTED_SOFTWARE",
            "uri": url,
            "key": self._key,
        }
        for attempt in range(self.retries + 1):
            try:
                response = await self._http.get(
                    "https://webrisk.googleapis.com/v1/uris:search",
                    params=params,
                    timeout=5.0,
                )
            except httpx.HTTPError as exc:
                if attempt == self.retries:
                    raise ProviderError(str(exc)) from exc
                await self._wait(attempt)
                continue
            if response.status_code == 200:
                threat = response.json().get("threat") or {}
                types = threat.get("threatTypes") or []
                if types:
                    return UrlVerdict.MALICIOUS.value
                return UrlVerdict.CLEAN.value
            if response.status_code in (429, 500, 502, 503, 504):
                if attempt == self.retries:
                    raise ProviderError(f"web_risk HTTP {response.status_code}")
                await self._wait(attempt, response)
                continue
            # 4xx (bad key, bad request) is a configuration problem, not a transient one.
            raise ProviderError(f"web_risk HTTP {response.status_code}")
        return UrlVerdict.UNAVAILABLE.value


class SafeBrowsingProvider(_Retrying, UrlProvider):
    name = "safe_browsing"

    def __init__(self, http: httpx.AsyncClient, api_key: str) -> None:
        self._http = http
        self._key = api_key

    async def check(self, url: str) -> str:
        payload = {
            "client": {"clientId": "scanbot", "clientVersion": "0.1.0"},
            "threatInfo": {
                "threatTypes": ["MALWARE", "SOCIAL_ENGINEERING"],
                "platformTypes": ["ANY_PLATFORM"],
                "urls": [url],
            },
        }
        for attempt in range(self.retries + 1):
            try:
                response = await self._http.post(
                    "https://safebrowsing.googleapis.com/v4/threatMatches:find",
                    params={"key": self._key},
                    json=payload,
                    timeout=5.0,
                )
            except httpx.HTTPError as exc:
                if attempt == self.retries:
                    raise ProviderError(str(exc)) from exc
                await self._wait(attempt)
                continue
            if response.status_code == 200:
                if response.json().get("matches"):
                    return UrlVerdict.MALICIOUS.value
                return UrlVerdict.CLEAN.value
            if response.status_code in (429, 500, 502, 503, 504):
                if attempt == self.retries:
                    raise ProviderError(f"safe_browsing HTTP {response.status_code}")
                await self._wait(attempt, response)
                continue
            raise ProviderError(f"safe_browsing HTTP {response.status_code}")
        return UrlVerdict.UNAVAILABLE.value


class VirusTotalProvider(_Retrying, HashProvider):
    name = "virustotal"

    def __init__(self, http: httpx.AsyncClient, api_key: str) -> None:
        self._http = http
        self._key = api_key

    async def check(self, sha256: str) -> str:
        for attempt in range(self.retries + 1):
            try:
                response = await self._http.get(
                    f"https://www.virustotal.com/api/v3/files/{sha256}",
                    headers={"x-apikey": self._key},
                    timeout=10.0,
                )
            except httpx.HTTPError as exc:
                if attempt == self.retries:
                    raise ProviderError(str(exc)) from exc
                await self._wait(attempt)
                continue
            if response.status_code == 404:
                # Unknown hash: not evidence of cleanliness.
                return HashVerdict.UNKNOWN.value
            if response.status_code == 200:
                stats = (
                    response.json()
                    .get("data", {})
                    .get("attributes", {})
                    .get("last_analysis_stats", {})
                )
                if stats.get("malicious", 0) > 0:
                    return HashVerdict.MALICIOUS.value
                if stats.get("suspicious", 0) > 0:
                    return HashVerdict.SUSPICIOUS.value
                return HashVerdict.CLEAN.value
            if response.status_code in (429, 500, 502, 503, 504):
                if attempt == self.retries:
                    raise ProviderError(f"virustotal HTTP {response.status_code}")
                await self._wait(attempt, response)
                continue
            raise ProviderError(f"virustotal HTTP {response.status_code}")
        return HashVerdict.UNKNOWN.value


class NullUrlProvider(UrlProvider):
    name = "none"

    async def check(self, url: str) -> str:
        return UrlVerdict.UNAVAILABLE.value


class NullHashProvider(HashProvider):
    name = "none"

    async def check(self, sha256: str) -> str:
        return HashVerdict.UNKNOWN.value


def build_providers(
    http: httpx.AsyncClient, settings
) -> tuple[UrlProvider, HashProvider]:
    if settings.ti_url_provider == "web_risk":
        return WebRiskProvider(http, settings.google_web_risk_api_key), _hash_provider(
            http, settings
        )
    if settings.ti_url_provider == "safe_browsing":
        return SafeBrowsingProvider(
            http, settings.safe_browsing_api_key
        ), _hash_provider(http, settings)
    return NullUrlProvider(), _hash_provider(http, settings)


def _hash_provider(http: httpx.AsyncClient, settings) -> HashProvider:
    if settings.ti_hash_provider == "virustotal":
        return VirusTotalProvider(http, settings.virustotal_api_key)
    return NullHashProvider()
