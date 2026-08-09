"""ORM models.

Privacy invariant: ``Thread.sender_id`` identifies the anonymous sender and
must never be rendered into any user-facing text. The public handle for a
conversation is ``Thread.code``.
"""

from __future__ import annotations

import enum
from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from anonbot.db.base import Base


class Direction(enum.StrEnum):
    """Direction of an anonymous message inside a thread."""

    TO_OWNER = "to_owner"
    TO_SENDER = "to_sender"


class ReportStatus(enum.StrEnum):
    OPEN = "open"
    RESOLVED = "resolved"
    REJECTED = "rejected"


def _utcnow() -> datetime:
    from datetime import UTC

    return datetime.now(UTC)


class User(Base):
    """A Telegram user known to the bot (may be an owner, a sender, or both)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=False)
    slug: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    language: Mapped[str] = mapped_column(String(2), default="ru")
    accepting_messages: Mapped[bool] = mapped_column(Boolean, default=True)
    allow_media: Mapped[bool] = mapped_column(Boolean, default=True)
    notify_enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    is_banned: Mapped[bool] = mapped_column(Boolean, default=False)
    # use_alter breaks the users <-> threads FK cycle at DDL time.
    active_thread_id: Mapped[int | None] = mapped_column(
        BigInteger,
        ForeignKey(
            "threads.id",
            ondelete="SET NULL",
            use_alter=True,
            name="fk_users_active_thread_id",
        ),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:  # pragma: no cover - debug helper
        return f"<User slug={self.slug}>"


class Thread(Base):
    """A conversation between one owner and one anonymous sender."""

    __tablename__ = "threads"
    __table_args__ = (
        UniqueConstraint("owner_id", "sender_id", name="uq_threads_owner_sender"),
        Index("ix_threads_owner_last", "owner_id", "last_message_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, index=True)
    owner_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    sender_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    blocked_by_owner: Mapped[bool] = mapped_column(Boolean, default=False)
    messages_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_message_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    owner: Mapped[User] = relationship(foreign_keys=[owner_id], lazy="raise")
    sender: Mapped[User] = relationship(foreign_keys=[sender_id], lazy="raise")

    def counterpart_of(self, user_id: int) -> int:
        """Return the other participant's Telegram id."""
        if user_id == self.owner_id:
            return self.sender_id
        if user_id == self.sender_id:
            return self.owner_id
        raise ValueError("user is not a participant of this thread")

    def direction_from(self, user_id: int) -> Direction:
        return Direction.TO_OWNER if user_id == self.sender_id else Direction.TO_SENDER


class Message(Base):
    """A delivered anonymous message.

    ``delivered_chat_id`` / ``delivered_message_id`` are what lets us map a
    native Telegram reply back to its thread without any FSM state.
    """

    __tablename__ = "messages"
    __table_args__ = (
        Index(
            "ix_messages_delivered",
            "delivered_chat_id",
            "delivered_message_id",
            unique=True,
        ),
        Index("ix_messages_thread_created", "thread_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    thread_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("threads.id", ondelete="CASCADE"), index=True
    )
    direction: Mapped[Direction] = mapped_column(Enum(Direction, native_enum=False))
    content_type: Mapped[str] = mapped_column(String(32))
    text_preview: Mapped[str | None] = mapped_column(Text, nullable=True)
    source_chat_id: Mapped[int] = mapped_column(BigInteger)
    source_message_id: Mapped[int] = mapped_column(BigInteger)
    delivered_chat_id: Mapped[int] = mapped_column(BigInteger)
    delivered_message_id: Mapped[int] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )


class Report(Base):
    """Abuse report filed by a thread participant."""

    __tablename__ = "reports"
    __table_args__ = (
        UniqueConstraint("thread_id", "reporter_id", "message_id", name="uq_reports_once"),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True)
    thread_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("threads.id", ondelete="CASCADE"), index=True
    )
    message_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("messages.id", ondelete="SET NULL"), nullable=True
    )
    reporter_id: Mapped[int] = mapped_column(BigInteger)
    reported_id: Mapped[int] = mapped_column(BigInteger)
    status: Mapped[ReportStatus] = mapped_column(
        Enum(ReportStatus, native_enum=False), default=ReportStatus.OPEN
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
