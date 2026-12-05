"""Known URL shorteners. Only these are expanded (with a redirect limit)."""

SHORTENERS = {
    "bit.ly",
    "t.co",
    "tinyurl.com",
    "tiny.cc",
    "is.gd",
    "cutt.ly",
    "ow.ly",
    "buff.ly",
    "rebrand.ly",
    "shorturl.at",
    "vo.la",
    "rb.gy",
    "short.link",
    "t.ly",
    "bit.do",
    "wdl.ms",
    "shorte.st",
    "adf.ly",
    "bl.ink",
    "s.id",
    "lnk.to",
    "qrey.it",
    "da.t",
    "u.to",
}


def is_shortener(host: str) -> bool:
    return host in SHORTENERS or any(host.endswith("." + s) for s in SHORTENERS)
