"""URL extraction from Telegram entities + raw text.

Telegram entity offsets are UTF-16 code units, not Python code points, so they
must be converted before slicing (important for Khmer text).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

_URL_RE = re.compile(r"https?://[^\s<>\"'\]\\\u200b]+", re.IGNORECASE)
_TRAILING = ".,;:!?)]}\"'»”’"


def _slice_utf16(text: str, offset: int, length: int) -> str:
    raw = text.encode("utf-16-le")
    start = max(0, offset * 2)
    end = min(len(raw), start + max(0, length) * 2)
    return raw[start:end].decode("utf-16-le", errors="ignore")


def _from_entities(text: str, entities: Iterable[Any] | None) -> list[str]:
    found: list[str] = []
    for entity in entities or ():
        kind = getattr(entity, "type", None)
        if kind == "url":
            found.append(_slice_utf16(text, entity.offset, entity.length))
        elif kind == "text_link":
            url = getattr(entity, "url", None)
            if url:
                found.append(url)
    return found


def _clean(url: str) -> str:
    return url.rstrip(_TRAILING).strip()


def extract_urls(
    text: str | None = None,
    entities: Iterable[Any] | None = None,
    caption: str | None = None,
    caption_entities: Iterable[Any] | None = None,
) -> list[str]:
    """Return unique URLs in order: entities first, then bare links in text/caption."""
    found: list[str] = []
    if text:
        found.extend(_from_entities(text, entities))
        found.extend(_URL_RE.findall(text))
    if caption:
        found.extend(_from_entities(caption, caption_entities))
        found.extend(_URL_RE.findall(caption))

    seen: set[str] = set()
    result: list[str] = []
    for raw in found:
        url = _clean(raw)
        if not url or url in seen:
            continue
        seen.add(url)
        result.append(url)
    return result
