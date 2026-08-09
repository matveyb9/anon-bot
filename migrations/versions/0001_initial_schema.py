"""initial schema

Revision ID: 696d61fd595e
Revises:
Create Date: 2026-08-09 00:27:48.069218+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "696d61fd595e"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), autoincrement=False, nullable=False),
        sa.Column("slug", sa.String(length=16), nullable=False),
        sa.Column("language", sa.String(length=2), nullable=False),
        sa.Column("accepting_messages", sa.Boolean(), nullable=False),
        sa.Column("allow_media", sa.Boolean(), nullable=False),
        sa.Column("notify_enabled", sa.Boolean(), nullable=False),
        sa.Column("is_banned", sa.Boolean(), nullable=False),
        sa.Column("active_thread_id", sa.BigInteger(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_slug"), "users", ["slug"], unique=True)
    op.create_table(
        "threads",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("code", sa.String(length=16), nullable=False),
        sa.Column("owner_id", sa.BigInteger(), nullable=False),
        sa.Column("sender_id", sa.BigInteger(), nullable=False),
        sa.Column("blocked_by_owner", sa.Boolean(), nullable=False),
        sa.Column("messages_count", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("last_message_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["owner_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["sender_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("owner_id", "sender_id", name="uq_threads_owner_sender"),
    )
    op.create_index(op.f("ix_threads_code"), "threads", ["code"], unique=True)
    op.create_index(op.f("ix_threads_owner_id"), "threads", ["owner_id"], unique=False)
    op.create_index(
        "ix_threads_owner_last", "threads", ["owner_id", "last_message_at"], unique=False
    )
    op.create_index(op.f("ix_threads_sender_id"), "threads", ["sender_id"], unique=False)
    op.create_foreign_key(
        "fk_users_active_thread_id",
        "users",
        "threads",
        ["active_thread_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_table(
        "messages",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("thread_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "direction",
            sa.Enum("TO_OWNER", "TO_SENDER", name="direction", native_enum=False),
            nullable=False,
        ),
        sa.Column("content_type", sa.String(length=32), nullable=False),
        sa.Column("text_preview", sa.Text(), nullable=True),
        sa.Column("source_chat_id", sa.BigInteger(), nullable=False),
        sa.Column("source_message_id", sa.BigInteger(), nullable=False),
        sa.Column("delivered_chat_id", sa.BigInteger(), nullable=False),
        sa.Column("delivered_message_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["thread_id"], ["threads.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_messages_created_at"), "messages", ["created_at"], unique=False)
    op.create_index(
        "ix_messages_delivered",
        "messages",
        ["delivered_chat_id", "delivered_message_id"],
        unique=True,
    )
    op.create_index(
        "ix_messages_thread_created", "messages", ["thread_id", "created_at"], unique=False
    )
    op.create_index(op.f("ix_messages_thread_id"), "messages", ["thread_id"], unique=False)
    op.create_table(
        "reports",
        sa.Column("id", sa.BigInteger(), nullable=False),
        sa.Column("thread_id", sa.BigInteger(), nullable=False),
        sa.Column("message_id", sa.BigInteger(), nullable=True),
        sa.Column("reporter_id", sa.BigInteger(), nullable=False),
        sa.Column("reported_id", sa.BigInteger(), nullable=False),
        sa.Column(
            "status",
            sa.Enum("OPEN", "RESOLVED", "REJECTED", name="reportstatus", native_enum=False),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["message_id"], ["messages.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["thread_id"], ["threads.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("thread_id", "reporter_id", "message_id", name="uq_reports_once"),
    )
    op.create_index(op.f("ix_reports_thread_id"), "reports", ["thread_id"], unique=False)


def downgrade() -> None:
    op.drop_constraint("fk_users_active_thread_id", "users", type_="foreignkey")
    op.drop_index(op.f("ix_reports_thread_id"), table_name="reports")
    op.drop_table("reports")
    op.drop_index(op.f("ix_messages_thread_id"), table_name="messages")
    op.drop_index("ix_messages_thread_created", table_name="messages")
    op.drop_index("ix_messages_delivered", table_name="messages")
    op.drop_index(op.f("ix_messages_created_at"), table_name="messages")
    op.drop_table("messages")
    op.drop_index(op.f("ix_threads_sender_id"), table_name="threads")
    op.drop_index("ix_threads_owner_last", table_name="threads")
    op.drop_index(op.f("ix_threads_owner_id"), table_name="threads")
    op.drop_index(op.f("ix_threads_code"), table_name="threads")
    op.drop_table("threads")
    op.drop_index(op.f("ix_users_slug"), table_name="users")
    op.drop_table("users")
