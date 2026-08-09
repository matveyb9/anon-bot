from __future__ import annotations

import pytest
from pydantic import ValidationError

from anonbot.config import Settings


def test_csv_environment_values_are_parsed() -> None:
    settings = Settings(
        bot_token="1:x",  # type: ignore[arg-type]
        admin_ids="1, 2 ,3",  # type: ignore[arg-type]
        allowed_content_types="text, photo",  # type: ignore[arg-type]
    )
    assert settings.admin_ids == (1, 2, 3)
    assert settings.allowed_content_types == ("text", "photo")
    assert settings.is_admin(2)
    assert not settings.is_admin(9)


def test_webhook_mode_requires_a_base_url() -> None:
    with pytest.raises(ValidationError):
        Settings(bot_token="1:x", mode="webhook")  # type: ignore[arg-type]


def test_webhook_url_is_joined_without_double_slash() -> None:
    settings = Settings(
        bot_token="1:x",  # type: ignore[arg-type]
        mode="webhook",
        webhook_base_url="https://example.com/",
        webhook_path="/tg/webhook",
    )
    assert settings.webhook_url == "https://example.com/tg/webhook"
