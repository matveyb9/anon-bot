"""Prometheus metrics."""

from __future__ import annotations

from prometheus_client import Counter, Histogram

UPDATES_TOTAL = Counter("anonbot_updates_total", "Handled Telegram updates", ["type"])
UPDATE_DURATION = Histogram("anonbot_update_duration_seconds", "Update handling duration", ["type"])
MESSAGES_DELIVERED = Counter(
    "anonbot_messages_delivered_total", "Anonymous messages delivered", ["direction"]
)
MESSAGES_REJECTED = Counter("anonbot_messages_rejected_total", "Rejected messages", ["reason"])
THREADS_CREATED = Counter("anonbot_threads_created_total", "Anonymous threads created")
THROTTLED = Counter("anonbot_throttled_total", "Updates dropped by the throttler")
ERRORS = Counter("anonbot_errors_total", "Unhandled handler errors")
