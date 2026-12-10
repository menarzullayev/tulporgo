"""Healthchecks.io heartbeat of the bot: the shared loop in `tulporgo.observability.heartbeat`, slug `tulporgo-bot`."""

import asyncio
from collections.abc import Awaitable, Callable

from tulporgo.observability.heartbeat import ping_url, stop_heartbeat, tick
from tulporgo.observability.heartbeat import start_heartbeat as _start

SLUG = "tulporgo-bot"

__all__ = ["SLUG", "ping_url", "start_heartbeat", "stop_heartbeat", "tick"]


def start_heartbeat(
    key: str,
    *,
    is_ready: Callable[[], Awaitable[bool]],
    pulse: Callable[[], Awaitable[None]] | None,
    slug: str = SLUG,
) -> asyncio.Task[None] | None:
    return _start(key, is_ready=is_ready, pulse=pulse, slug=slug)
