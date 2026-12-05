from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    bot_token: str = ""
    bot_mode: Literal["webhook", "polling"] = "polling"
    webhook_url: str = ""
    webhook_secret: str = ""

    database_url: str = "postgresql+asyncpg://komnot:komnot@postgres:5432/komnot"
    redis_url: str = "redis://redis:6379/0"

    ti_url_provider: Literal["web_risk", "safe_browsing", "none"] = "web_risk"
    ti_hash_provider: Literal["virustotal", "none"] = "virustotal"
    google_web_risk_api_key: str = ""
    safe_browsing_api_key: str = ""
    virustotal_api_key: str = ""

    file_limit_bytes: int = 20 * 1024 * 1024
    http_timeout_seconds: float = 5.0
    max_redirects: int = 5
    strip_all_query: bool = True
    log_level: str = "INFO"
    environment: str = "dev"

    @property
    def db_is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    def validate(self) -> None:
        if self.bot_mode not in {"webhook", "polling"}:
            raise ValueError("BOT_MODE must be 'webhook' or 'polling'")
        if self.bot_mode == "webhook" and not self.webhook_url.startswith("https://"):
            raise ValueError("WEBHOOK_URL must be https:// when BOT_MODE=webhook")
        if self.bot_mode == "webhook" and len(self.webhook_secret) < 32:
            raise ValueError("WEBHOOK_SECRET must be at least 32 characters")
        if not self.bot_token:
            raise ValueError("BOT_TOKEN is not set")
        if self.ti_url_provider == "web_risk" and not self.google_web_risk_api_key:
            raise ValueError(
                "GOOGLE_WEB_RISK_API_KEY is required for web_risk provider"
            )
        if self.ti_url_provider == "safe_browsing" and not self.safe_browsing_api_key:
            raise ValueError(
                "SAFEBROWSING_API_KEY is required for safe_browsing provider"
            )
        if self.ti_hash_provider == "virustotal" and not self.virustotal_api_key:
            raise ValueError("VIRUSTOTAL_API_KEY is required for virustotal provider")


@lru_cache
def get_settings() -> Settings:
    return Settings()
