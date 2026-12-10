"""Operations hardening: shared variable names, Sentry redaction of passwords and literal secrets, the update
metrics through a real Dispatcher, and the log line of a failing handler (rule 13).

Secrets are built at run time so that the source of this file never contains them.
"""

import contextlib
import io
import json
import logging

import sentry_sdk
from aiogram import F, Router
from bot_harness import Env
from prometheus_client import REGISTRY
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport
from tulporgo_bot.infrastructure.config import BotExtra
from tulporgo_bot.infrastructure.observability.errors import init_error_reporting

from tulporgo.observability.logging import configure_logging


def _secret(*parts: str) -> str:
    return "".join(parts)


class FakeTransport(Transport):
    def __init__(self) -> None:
        super().__init__()
        self.envelopes: list[Envelope] = []

    def capture_envelope(self, envelope: Envelope) -> None:
        self.envelopes.append(envelope)


def _sent(transport: FakeTransport) -> str:
    return "\n".join(
        item.payload.get_bytes().decode("utf-8", "replace")
        for env in transport.envelopes
        for item in env.items
    )


def _events(transport: FakeTransport) -> int:
    return sum(1 for env in transport.envelopes for item in env.items if item.type == "event")


# ---------- shared variable names ----------


def test_ping_key_and_dsn_use_the_shared_names_not_the_prefixed_ones(monkeypatch):
    monkeypatch.setenv("HC_PING_KEY", "shared-ping-key-value")
    monkeypatch.setenv("SENTRY_DSN", "https://public@example.com/9")
    monkeypatch.setenv("TULPORGO_HC_PING_KEY", "prefixed-value-must-not-win")
    extra = BotExtra()
    assert extra.hc_ping_key == "shared-ping-key-value"
    assert extra.sentry_dsn == "https://public@example.com/9"


def test_ops_port_keeps_the_prefix(monkeypatch):
    monkeypatch.setenv("TULPORGO_OPS_PORT", "9123")
    assert BotExtra().ops_port == 9123


# ---------- Sentry redaction ----------


def test_password_in_a_database_url_inside_a_logged_message_is_redacted():
    transport = FakeTransport()
    init_error_reporting("https://public@example.com/1", "test", transport=transport)
    try:
        password = _secret("pw-", "run-", "time-value")
        url = f"postgresql+asyncpg://app:{password}@db.internal:5432/tulporgo"
        logging.getLogger("tulporgo_bot.redaction_test").error(f"connect to {url} failed")
        sentry_sdk.flush(timeout=5)
        text = _sent(transport)
        assert password not in text
        assert "[password]" in text
    finally:
        sentry_sdk.get_client().close(timeout=2)


def test_redis_url_without_user_is_redacted():
    transport = FakeTransport()
    init_error_reporting("https://public@example.com/1", "test", transport=transport)
    try:
        password = _secret("rds", "-", "secret", "-value")
        logging.getLogger("tulporgo_bot.redaction_test").error(
            f"redis redis://:{password}@cache:6379/0 down"
        )
        sentry_sdk.flush(timeout=5)
        text = _sent(transport)
        assert password not in text
    finally:
        sentry_sdk.get_client().close(timeout=2)


def test_literal_secret_values_are_redacted_and_short_ones_are_not_used():
    transport = FakeTransport()
    key = _secret("click", "-key-", "run-time-9911")
    short = "abc"  # below the minimum: skipped, the start is not stopped
    init_error_reporting(
        "https://public@example.com/1",
        "test",
        transport=transport,
        secrets=[key, short, None, ""],
    )
    try:
        logging.getLogger("tulporgo_bot.redaction_test").error(f"callback with {key} rejected")
        sentry_sdk.flush(timeout=5)
        text = _sent(transport)
        assert key not in text
        assert "[secret]" in text
    finally:
        sentry_sdk.get_client().close(timeout=2)


def test_unset_secrets_do_not_stop_the_start():
    transport = FakeTransport()
    init_error_reporting(
        "https://public@example.com/1", "test", transport=transport, secrets=[None, "", "x"]
    )
    try:
        logging.getLogger("tulporgo_bot.redaction_test").error("still reporting")
        sentry_sdk.flush(timeout=5)
        assert _events(transport) == 1
    finally:
        sentry_sdk.get_client().close(timeout=2)


# ---------- metrics through a real Dispatcher ----------


def _count(outcome: str) -> float:
    value = REGISTRY.get_sample_value("bot_updates_total", {"type": "message", "outcome": outcome})
    return value or 0.0


async def test_metrics_count_ok_and_failing_updates_through_the_real_dispatcher(tmp_path):
    probe = Router(name="probe")

    @probe.message(F.text == "boom")
    async def boom(message):  # the handler fails outside the bot's own error middleware
        raise RuntimeError("handler failure for the metrics test")

    @probe.message(F.text == "fine")
    async def fine(message):
        return None

    env = await Env(tmp_path).start(probe=probe)
    try:
        await env.user(1, name="Metrics")
        ok_before, error_before = _count("ok"), _count("error")
        await env.say(1, "fine")
        with contextlib.suppress(
            RuntimeError
        ):  # the harness re-raises what the dispatcher could not handle
            await env.say(1, "boom")
        assert _count("ok") == ok_before + 1
        assert _count("error") == error_before + 1
    finally:
        await env.stop()


# ---------- rule 13: one error line of a failing handler carries the context ----------


async def test_failing_handler_writes_one_error_line_with_update_context(tmp_path, monkeypatch):
    probe = Router(name="probe_log")

    @probe.message(F.text == "explode")
    async def explode(message):
        raise ValueError("planted failure for the log-context test")

    root = logging.getLogger()
    saved_handlers, saved_level = root.handlers[:], root.level
    buffer = io.StringIO()
    monkeypatch.setattr("sys.stdout", buffer)
    env = None
    try:
        configure_logging("INFO")
        env = await Env(tmp_path).start(probe=probe)
        await env.user(7, name="Logger")
        with contextlib.suppress(ValueError):
            await env.say(7, "explode")
    finally:
        if env is not None:
            await env.stop()
        root.handlers = saved_handlers
        root.setLevel(saved_level)
    lines = [json.loads(line) for line in buffer.getvalue().splitlines() if line.startswith("{")]
    # aiogram logs the escaped exception once, inside the update's context: that line is the one error line
    errors = [
        line
        for line in lines
        if line.get("level") == "error" and "planted failure" in json.dumps(line)
    ]
    assert len(errors) == 1, [(e.get("event"), e.get("logger")) for e in errors]
    line = errors[0]
    assert line.get("update_id") is not None
    assert line.get("user_id") == 7
    assert line.get("chat_id") is not None
    assert "explode" in str(line.get("handler", ""))
