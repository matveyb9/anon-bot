"""Relaying messages between the two sides of an anonymous thread.

Anonymity hardening applied here:

* text is re-sent as a **new** plain message instead of being copied, because
  ``text_mention`` entities embed the author's Telegram user object;
* media is copied by ``file_id`` (``copyMessage``), never forwarded, and its
  caption is re-emitted without entities;
* forwarded messages are refused outright — the forward header identifies the
  original author.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from aiogram import Bot
from aiogram.exceptions import TelegramForbiddenError, TelegramNotFound
from aiogram.types import InlineKeyboardMarkup
from aiogram.types import Message as TgMessage

from anonbot.config import Settings
from anonbot.db.models import Direction, Message, Thread, User
from anonbot.db.repositories.messages import MessageRepository
from anonbot.logging import get_logger
from anonbot.metrics import MESSAGES_DELIVERED, MESSAGES_REJECTED
from anonbot.services.ratelimit import RateLimiter
from anonbot.utils.content import MEDIA_TYPES, detect_content_type, is_forwarded, plain_text

logger = get_logger(__name__)

_TEXT_PREVIEW_LIMIT = 64


@dataclass(frozen=True, slots=True)
class RelayResult:
    """Outcome of a relay attempt, expressed as an i18n key plus params."""

    ok: bool
    message_key: str
    params: dict[str, object] = field(default_factory=dict)


class RelayService:
    """Validates, rate-limits and delivers one message inside a thread."""

    def __init__(
        self,
        bot: Bot,
        settings: Settings,
        messages: MessageRepository,
        limiter: RateLimiter,
    ) -> None:
        self._bot = bot
        self._settings = settings
        self._messages = messages
        self._limiter = limiter

    async def relay(
        self,
        *,
        message: TgMessage,
        thread: Thread,
        sender: User,
        recipient: User,
        keyboard: InlineKeyboardMarkup | None,
        header: str,
    ) -> RelayResult:
        direction = thread.direction_from(sender.id)

        rejection = self._validate(message, direction=direction, recipient=recipient)
        if rejection is not None:
            MESSAGES_REJECTED.labels(reason=rejection.message_key).inc()
            return rejection

        limited = await self._check_limits(message, sender=sender, thread=thread)
        if limited is not None:
            MESSAGES_REJECTED.labels(reason=limited.message_key).inc()
            return limited

        content_type = detect_content_type(message)
        body = plain_text(message)
        try:
            delivered_id = await self._deliver(
                chat_id=recipient.id,
                message=message,
                content_type=content_type,
                body=body,
                header=header,
                keyboard=keyboard,
            )
        except (TelegramForbiddenError, TelegramNotFound):
            logger.info("relay.recipient_unavailable", thread_id=thread.id)
            MESSAGES_REJECTED.labels(reason="recipient_unavailable").inc()
            return RelayResult(ok=False, message_key="recipient_unavailable")

        await self._messages.add(
            Message(
                thread_id=thread.id,
                direction=direction,
                content_type=content_type,
                text_preview=(body or "")[:_TEXT_PREVIEW_LIMIT] or None,
                source_chat_id=message.chat.id,
                source_message_id=message.message_id,
                delivered_chat_id=recipient.id,
                delivered_message_id=delivered_id,
            )
        )
        MESSAGES_DELIVERED.labels(direction=direction.value).inc()
        logger.info("relay.delivered", thread_id=thread.id, direction=direction.value)
        return RelayResult(
            ok=True,
            message_key="delivered" if direction is Direction.TO_OWNER else "delivered.reply",
        )

    def _validate(
        self, message: TgMessage, *, direction: Direction, recipient: User
    ) -> RelayResult | None:
        if is_forwarded(message):
            return RelayResult(ok=False, message_key="error.forwarded")

        content_type = detect_content_type(message)
        if content_type not in self._settings.allowed_content_types:
            return RelayResult(
                ok=False,
                message_key="error.content_type",
                params={"allowed": ", ".join(self._settings.allowed_content_types)},
            )
        if (
            content_type in MEDIA_TYPES
            and direction is Direction.TO_OWNER
            and not recipient.allow_media
        ):
            return RelayResult(ok=False, message_key="error.media_disabled")

        body = plain_text(message)
        if content_type == "text":
            assert body is not None
            if len(body) > self._settings.max_text_length:
                return RelayResult(
                    ok=False,
                    message_key="error.too_long",
                    params={"limit": self._settings.max_text_length},
                )
            if len(body.strip()) < self._settings.min_text_length:
                return RelayResult(ok=False, message_key="error.too_short")
        return None

    async def _check_limits(
        self, message: TgMessage, *, sender: User, thread: Thread
    ) -> RelayResult | None:
        per_minute = await self._limiter.hit(
            f"send:min:{sender.id}", self._settings.messages_per_minute, 60
        )
        if not per_minute.allowed:
            return RelayResult(
                ok=False,
                message_key="error.rate_limited",
                params={"seconds": per_minute.retry_after},
            )
        per_hour = await self._limiter.hit(
            f"send:hour:{sender.id}", self._settings.messages_per_hour, 3600
        )
        if not per_hour.allowed:
            return RelayResult(
                ok=False,
                message_key="error.rate_limited",
                params={"seconds": per_hour.retry_after},
            )
        body = plain_text(message)
        if body and await self._limiter.remember_content(
            f"{sender.id}:{thread.id}", body, self._settings.duplicate_window_seconds
        ):
            return RelayResult(ok=False, message_key="error.duplicate")
        return None

    async def _deliver(
        self,
        *,
        chat_id: int,
        message: TgMessage,
        content_type: str,
        body: str | None,
        header: str,
        keyboard: InlineKeyboardMarkup | None,
    ) -> int:
        if content_type == "text":
            assert body is not None
            sent = await self._bot.send_message(
                chat_id=chat_id,
                text=f"{header}\n\n{body}",
                parse_mode=None,
                reply_markup=keyboard,
            )
            return sent.message_id

        await self._bot.send_message(chat_id=chat_id, text=header, parse_mode=None)
        copied = await self._bot.copy_message(
            chat_id=chat_id,
            from_chat_id=message.chat.id,
            message_id=message.message_id,
            caption=body,
            caption_entities=None,
            parse_mode=None,
            reply_markup=keyboard,
        )
        return copied.message_id
