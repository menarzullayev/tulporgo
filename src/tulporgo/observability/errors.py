"""Error reporting to Sentry, without tokens, user ids or message text."""

import logging
import re
from collections.abc import Iterable
from functools import partial
from typing import Any

import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.types import Event, Hint

# Bot tokens appear in Bot API URLs, which network errors quote.
_TOKEN = re.compile(r"\d{6,}:[A-Za-z0-9_-]{30,}")
# Passwords in URLs: postgresql://user:password@host and redis://:password@host.
_URL_PASSWORD = re.compile(r"(://[^:/@\s]*:)[^@\s/]+(@)")
MIN_SECRET_LENGTH = 8  # shorter literal values would redact ordinary words


def _redact(value: Any, secrets: tuple[str, ...] = ()) -> Any:
    if isinstance(value, str):
        text = _TOKEN.sub("[token]", value)
        text = _URL_PASSWORD.sub(r"\1[password]\2", text)
        for secret in secrets:
            text = text.replace(secret, "[secret]")
        return text
    if isinstance(value, dict):
        return {key: _redact(item, secrets) for key, item in value.items()}
    if isinstance(value, list):
        return [_redact(item, secrets) for item in value]
    return value


def scrub(event: Event, hint: Hint, secrets: tuple[str, ...] = ()) -> Event:
    # Log arguments carry user and chat ids: keep only the message template. A structlog record
    # holds its whole event dict as the message, so keep only the event name there.
    entry = event.get("logentry")
    if entry:
        record = hint.get("log_record")
        if record is not None and isinstance(record.msg, dict):
            message = str(record.msg.get("event", ""))
        else:
            message = str(entry.get("message", ""))
        event["logentry"] = {"message": message}
    event.pop("extra", None)
    cleaned: Event = _redact(event, secrets)
    return cleaned


def init_error_reporting(
    dsn: str | None,
    environment: str,
    transport: Any = None,
    secrets: Iterable[str | None] = (),
) -> None:
    """`secrets`: literal values (keys, passwords) that must never reach Sentry. Empty or
    shorter than MIN_SECRET_LENGTH values are skipped, so an unset setting never stops the start."""
    if not dsn:
        return
    literal = tuple(s for s in secrets if s and len(s) >= MIN_SECRET_LENGTH)
    sentry_sdk.init(
        dsn=dsn,
        environment=environment,
        before_send=partial(scrub, secrets=literal),
        # Handlers and aiogram log and swallow errors; sentry-sdk 3 sends log records only when
        # asked.
        integrations=[LoggingIntegration(level=None, event_level=logging.ERROR)],
        # No local variables, breadcrumbs, request data or automatic HTTP integrations.
        data_collection={
            "user_info": False,
            "stack_frame_variables": False,
            "frame_context_lines": 0,
            "http_headers": {"request": {"mode": "off"}},
            "http_bodies": [],
            "cookies": {"mode": "off"},
            "url_query_params": {"mode": "off"},
            "graphql": {"document": False, "variables": False},
            "gen_ai": {"inputs": False, "outputs": False},
            "mcp": {"inputs": False, "outputs": False},
            "database_query_data": False,
            "queues": False,
        },
        max_breadcrumbs=0,
        auto_enabling_integrations=False,
        # None in production; tests pass a fake transport to see what would be sent.
        transport=transport,
    )
