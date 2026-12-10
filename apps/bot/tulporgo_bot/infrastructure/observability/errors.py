"""Sentry error reporting for the bot: the shared scrubber in `tulporgo.observability.errors` (one copy for every process)."""

from tulporgo.observability.errors import init_error_reporting

__all__ = ["init_error_reporting"]
