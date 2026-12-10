"""Prometheus metrics. No user_id or chat_id labels: their cardinality is unbounded."""

from prometheus_client import Counter, Gauge, Histogram

UPDATES = Counter("bot_updates_total", "Handled updates", ["type", "outcome"])
UPDATE_SECONDS = Histogram("bot_update_seconds", "Update handling time", ["type"])
LAST_TELEGRAM_SUCCESS = Gauge(
    "bot_telegram_last_success_timestamp_seconds", "Last successful Telegram API call"
)
