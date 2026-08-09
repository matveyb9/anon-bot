"""Lightweight stand-ins for the Telegram API used by the relay tests."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class SentMessage:
    chat_id: int
    text: str | None = None
    caption: str | None = None
    from_chat_id: int | None = None
    source_message_id: int | None = None
    message_id: int = 0


class StubBot:
    """Records outgoing calls instead of talking to Telegram."""

    def __init__(self) -> None:
        self.sent: list[SentMessage] = []
        self._next_id = 1000

    def _allocate(self) -> int:
        self._next_id += 1
        return self._next_id

    async def send_message(self, chat_id: int, text: str, **kwargs: Any) -> SentMessage:
        sent = SentMessage(chat_id=chat_id, text=text, message_id=self._allocate())
        self.sent.append(sent)
        return sent

    async def copy_message(
        self, chat_id: int, from_chat_id: int, message_id: int, **kwargs: Any
    ) -> SentMessage:
        sent = SentMessage(
            chat_id=chat_id,
            caption=kwargs.get("caption"),
            from_chat_id=from_chat_id,
            source_message_id=message_id,
            message_id=self._allocate(),
        )
        self.sent.append(sent)
        return sent


@dataclass
class StubChat:
    id: int


@dataclass
class StubMessage:
    """Duck-typed subset of :class:`aiogram.types.Message`."""

    chat: StubChat
    message_id: int = 1
    text: str | None = None
    caption: str | None = None
    photo: list[str] | None = None
    video: object | None = None
    voice: object | None = None
    video_note: object | None = None
    animation: object | None = None
    sticker: str | None = None
    audio: object | None = None
    document: str | None = None
    location: object | None = None
    contact: object | None = None
    poll: object | None = None
    dice: object | None = None
    venue: object | None = None
    game: object | None = None
    invoice: object | None = None
    story: object | None = None
    paid_media: object | None = None
    forward_origin: object | None = None
    answers: list[str] = field(default_factory=list)
    reply_to_message: StubMessage | None = None

    async def answer(self, text: str, **kwargs: Any) -> None:
        self.answers.append(text)
