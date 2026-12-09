"""Bind the update context to every log line of a Telethon handler (decision 0008.76).

    @log_context
    async def on_message(event) -> None: ...   # registered with add_event_handler

Telethon passes the event first and exposes its ids as `id`, `sender_id` and `chat_id`
(the names used across this repository). Only numeric ids are bound: no username, phone or text.
"""

import functools
from collections.abc import Awaitable, Callable
from typing import Any

import structlog


def _event_ids(event: Any) -> dict[str, Any]:
    return {
        "update_id": getattr(event, "id", None),
        "user_id": getattr(event, "sender_id", None),
        "chat_id": getattr(event, "chat_id", None),
    }


def log_context[**P, R](func: Callable[P, Awaitable[R]]) -> Callable[P, Awaitable[R]]:
    """Wrap a Telethon handler `(event, ...)`: clean context, ids and handler name for the call."""

    @functools.wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        event = args[0] if args else None
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(
            handler=f"{func.__module__}.{func.__qualname__}", **_event_ids(event)
        )
        result = await func(*args, **kwargs)
        # On an error the context stays: the framework logs the exception after this frame, and the
        # next event starts clean.
        structlog.contextvars.clear_contextvars()
        return result

    return wrapper
