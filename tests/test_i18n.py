from __future__ import annotations

import string

from anonbot.i18n import LANGUAGES, get_translator, normalize_language


def _placeholders(template: str) -> set[str]:
    return {name for _, name, _, _ in string.Formatter().parse(template) if name}


def test_languages_have_identical_keys() -> None:
    assert set(LANGUAGES["ru"]) == set(LANGUAGES["en"])


def test_placeholders_match_across_languages() -> None:
    for key, ru_template in LANGUAGES["ru"].items():
        assert _placeholders(ru_template) == _placeholders(LANGUAGES["en"][key]), key


def test_translator_falls_back_to_default_language() -> None:
    translate = get_translator("en")
    assert translate("missing.key") == "missing.key"
    assert "Reply" in translate("button.reply", code="abcdef")


def test_language_normalisation() -> None:
    assert normalize_language("ru-RU") == "ru"
    assert normalize_language("en-GB") == "en"
    assert normalize_language("de") == "ru"
    assert normalize_language(None) == "ru"
