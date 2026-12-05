import logging
import re

_TOKENY = re.compile(r"(token|key|secret|password)\s*=\s*\S+", re.IGNORECASE)


class RedactFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.msg, str):
            record.msg = _TOKENY.sub(r"\1=***", record.msg)
        if record.args:
            record.args = tuple(
                _TOKENY.sub(r"\1=***", str(a)) if isinstance(a, str) else a
                for a in record.args
            )
        return True


def configure_logging(level: str = "INFO") -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(
        logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    )
    handler.addFilter(RedactFilter())
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level.upper())
    for noisy in ("httpx", "httpcore", "aiogram.client.session.aiohttp"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
