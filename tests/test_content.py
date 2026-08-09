from __future__ import annotations

from anonbot.utils.content import detect_content_type, is_forwarded, plain_text
from tests.stubs import StubChat, StubMessage


def test_detects_text_and_media() -> None:
    assert detect_content_type(StubMessage(chat=StubChat(1), text="hi")) == "text"  # type: ignore[arg-type]
    assert detect_content_type(StubMessage(chat=StubChat(1), photo=["f"])) == "photo"  # type: ignore[arg-type]
    assert detect_content_type(StubMessage(chat=StubChat(1))) == "unknown"  # type: ignore[arg-type]


def test_forward_detection_and_plain_text() -> None:
    forwarded = StubMessage(chat=StubChat(1), text="hi", forward_origin=object())
    assert is_forwarded(forwarded)  # type: ignore[arg-type]
    assert plain_text(forwarded) == "hi"  # type: ignore[arg-type]
    assert plain_text(StubMessage(chat=StubChat(1), photo=["f"], caption="cap")) == "cap"  # type: ignore[arg-type]
