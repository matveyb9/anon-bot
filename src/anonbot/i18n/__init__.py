"""Minimal dict-based i18n (ru + en)."""

from __future__ import annotations

from anonbot.i18n.en import EN
from anonbot.i18n.ru import RU

DEFAULT_LANGUAGE = "ru"
LANGUAGES: dict[str, dict[str, str]] = {"ru": RU, "en": EN}


def normalize_language(code: str | None) -> str:
    """Map a Telegram ``language_code`` to a supported language."""
    if code and code.lower().startswith("ru"):
        return "ru"
    if code and code.lower().startswith("en"):
        return "en"
    return DEFAULT_LANGUAGE


class Translator:
    """Bound translator for a single language."""

    __slots__ = ("language",)

    def __init__(self, language: str) -> None:
        self.language = language if language in LANGUAGES else DEFAULT_LANGUAGE

    def __call__(self, key: str, /, **kwargs: object) -> str:
        table = LANGUAGES[self.language]
        template = table.get(key) or LANGUAGES[DEFAULT_LANGUAGE].get(key)
        if template is None:
            return key
        return template.format(**kwargs) if kwargs else template


def get_translator(language: str | None) -> Translator:
    return Translator(language or DEFAULT_LANGUAGE)
