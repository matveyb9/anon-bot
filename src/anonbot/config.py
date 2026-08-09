"""Application configuration, loaded from environment variables."""

from __future__ import annotations

from typing import Literal

from pydantic import SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

RunMode = Literal["polling", "webhook"]

DEFAULT_ALLOWED_CONTENT_TYPES = (
    "text",
    "photo",
    "video",
    "voice",
    "video_note",
    "animation",
    "sticker",
)


class Settings(BaseSettings):
    """Runtime settings. Every value comes from the environment (or .env)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        env_nested_delimiter="__",
        extra="ignore",
    )

    # --- Telegram ---
    bot_token: SecretStr
    bot_username: str | None = None
    admin_ids: tuple[int, ...] = ()

    # --- Transport ---
    mode: RunMode = "polling"
    webhook_base_url: str | None = None
    webhook_path: str = "/tg/webhook"
    webhook_secret: SecretStr | None = None
    web_host: str = "0.0.0.0"  # noqa: S104 - container listens on all interfaces
    web_port: int = 8080

    # --- Storage ---
    database_url: str = "postgresql+asyncpg://anonbot:anonbot@localhost:5432/anonbot"
    redis_url: str = "redis://localhost:6379/0"
    db_echo: bool = False

    # --- Behaviour ---
    default_language: Literal["ru", "en"] = "ru"
    allowed_content_types: tuple[str, ...] = DEFAULT_ALLOWED_CONTENT_TYPES
    max_text_length: int = 2000
    min_text_length: int = 2
    message_retention_days: int = 90
    retention_interval_seconds: int = 3600

    # --- Rate limiting / anti-spam ---
    throttle_updates: int = 20
    throttle_window_seconds: int = 10
    messages_per_minute: int = 5
    messages_per_hour: int = 40
    new_threads_per_day: int = 20
    duplicate_window_seconds: int = 600
    reports_to_autoblock: int = 3

    # --- Observability ---
    log_level: str = "INFO"
    log_json: bool = True
    metrics_enabled: bool = True

    @field_validator("admin_ids", "allowed_content_types", mode="before")
    @classmethod
    def _split_csv(cls, value: object) -> object:
        if isinstance(value, str):
            return tuple(part.strip() for part in value.split(",") if part.strip())
        return value

    @model_validator(mode="after")
    def _check_webhook(self) -> Settings:
        if self.mode == "webhook" and not self.webhook_base_url:
            raise ValueError("webhook_base_url is required when mode='webhook'")
        return self

    @property
    def webhook_url(self) -> str:
        assert self.webhook_base_url is not None
        return self.webhook_base_url.rstrip("/") + self.webhook_path

    def is_admin(self, user_id: int) -> bool:
        return user_id in self.admin_ids


_settings: Settings | None = None


def get_settings() -> Settings:
    """Return the process-wide settings singleton."""
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
