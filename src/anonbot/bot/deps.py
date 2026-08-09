"""Per-update dependency container injected by the DB middleware."""

from __future__ import annotations

from dataclasses import dataclass

from anonbot.db.repositories.messages import MessageRepository
from anonbot.db.repositories.reports import ReportRepository
from anonbot.db.repositories.threads import ThreadRepository
from anonbot.db.repositories.users import UserRepository
from anonbot.services.moderation import ModerationService
from anonbot.services.relay import RelayService
from anonbot.services.thread_service import ThreadService
from anonbot.services.user_service import UserService


@dataclass(frozen=True, slots=True)
class Services:
    """Everything a handler needs, wired to the current DB session."""

    users: UserService
    threads: ThreadService
    relay: RelayService
    moderation: ModerationService
    user_repo: UserRepository
    thread_repo: ThreadRepository
    message_repo: MessageRepository
    report_repo: ReportRepository
