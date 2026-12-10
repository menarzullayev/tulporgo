"""Prometheus metrics of the bot. No user_id or chat_id labels: their cardinality is unbounded.

UpdateMetrics feeds UPDATES and UPDATE_SECONDS: one count per update, labelled by the update type and by the
outcome. An update is an error when the handler raised, or when an inner middleware that caught the failure
calls mark_failed() (the bot's ErrorMiddleware does). The two share a ContextVar, not the data dict: aiogram
passes the inner middlewares their own copy of the data.
"""

import time
from collections.abc import Awaitable, Callable
from contextvars import ContextVar
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject
from prometheus_client import Counter, Gauge, Histogram

UPDATES = Counter("bot_updates_total", "Handled updates", ["type", "outcome"])
UPDATE_SECONDS = Histogram("bot_update_seconds", "Update handling time", ["type"])
LAST_TELEGRAM_SUCCESS = Gauge(
    "bot_telegram_last_success_timestamp_seconds", "Last successful Telegram API call"
)

_current: ContextVar[dict[str, bool] | None] = ContextVar("update_outcome", default=None)


def mark_failed() -> None:
    """Called by an inner middleware that caught a handler failure: this update counts as an error."""
    state = _current.get()
    if state is not None:
        state["failed"] = True


class UpdateMetrics(BaseMiddleware):
    """Outer update middleware (the outermost of the bot's middlewares)."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        kind = str(getattr(event, "event_type", "unknown"))
        started = time.perf_counter()
        state: dict[str, bool] = {"failed": False}
        token = _current.set(state)
        raised = False
        try:
            return await handler(event, data)
        except Exception:
            raised = True
            raise
        finally:
            _current.reset(token)
            outcome = "error" if raised or state["failed"] else "ok"
            UPDATES.labels(type=kind, outcome=outcome).inc()
            UPDATE_SECONDS.labels(type=kind).observe(time.perf_counter() - started)
