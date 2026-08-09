"""Content-type detection and anonymity-preserving sanitisation."""

from __future__ import annotations

from aiogram.types import Message

CONTENT_TYPES = (
    "text",
    "photo",
    "video",
    "voice",
    "video_note",
    "animation",
    "sticker",
    "audio",
    "document",
    "location",
    "contact",
    "poll",
    "dice",
    "venue",
    "game",
    "invoice",
    "story",
    "paid_media",
)

MEDIA_TYPES = frozenset(
    {"photo", "video", "voice", "video_note", "animation", "sticker", "audio", "document"}
)


def detect_content_type(message: Message) -> str:
    """Return the content type of ``message`` (``"unknown"`` if unsupported)."""
    candidates: tuple[tuple[str, object | None], ...] = (
        ("text", message.text),
        ("photo", message.photo),
        ("video", message.video),
        ("voice", message.voice),
        ("video_note", message.video_note),
        ("animation", message.animation),
        ("sticker", message.sticker),
        ("audio", message.audio),
        ("document", message.document),
        ("location", message.location),
        ("contact", message.contact),
        ("poll", message.poll),
        ("dice", message.dice),
        ("venue", message.venue),
        ("game", message.game),
        ("invoice", message.invoice),
        ("story", message.story),
        ("paid_media", message.paid_media),
    )
    for name, value in candidates:
        if value is not None:
            return name
    return "unknown"


def is_forwarded(message: Message) -> bool:
    """Forwards can carry the original author, so they are never relayed."""
    return message.forward_origin is not None


def plain_text(message: Message) -> str | None:
    """Text or caption with all formatting entities dropped.

    Entities are stripped deliberately: a ``text_mention`` entity embeds the
    author's Telegram user object and would deanonymise the sender.
    """
    return message.text or message.caption
