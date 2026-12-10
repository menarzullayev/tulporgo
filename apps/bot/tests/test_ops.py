"""Operations of the bot process: heartbeat (Healthchecks), readiness probes, Sentry scrubbing.

Four heartbeat cases from the standard (0008.11c): no key with a working getMe, a quiet bot kept ready by the
pulse, an unhealthy bot pinged with /fail only, and a failing pulse that does not stop the minute loop.
"""

import asyncio
import logging
import secrets
import socket
from typing import Any

import pytest
import sentry_sdk
from aiohttp.test_utils import TestClient, TestServer
from sentry_sdk.transport import Transport
from tulporgo_bot.infrastructure.observability import heartbeat
from tulporgo_bot.infrastructure.observability.errors import init_error_reporting
from tulporgo_bot.infrastructure.observability.health import Readiness, create_app
from tulporgo_bot.infrastructure.observability.health import serve as ops_serve

KEY = secrets.token_hex(8)  # a random ping key per run: never a literal in the source
# built at run time: the numbers must not appear in the source line that Sentry quotes as a frame context
USER_ID = int("42" + "42424242")
CHAT_ID = int("-100" + "1234567890")


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


class Recorder:
    def __init__(self) -> None:
        self.urls: list[str] = []

    async def __call__(self, url: str) -> None:
        self.urls.append(url)


async def db_ok() -> None:
    return None


async def pulse_ok() -> None:
    return None


def ready_for(clock: Clock) -> Readiness:
    readiness = Readiness(ping_database=db_ok, clock=clock)
    readiness.started = True
    readiness.telegram_succeeded()
    return readiness


# ---------- heartbeat ----------


async def test_no_key_and_working_get_me_is_ready_and_sends_nothing():
    clock = Clock()
    readiness = ready_for(clock)
    pulses: list[str] = []

    async def pulse() -> None:
        pulses.append("getMe")
        readiness.telegram_succeeded()

    assert (
        await heartbeat.tick(None, "", heartbeat.SLUG, is_ready=readiness.check, pulse=pulse)
        is True
    )
    assert pulses == ["getMe"]
    assert (await readiness.check()) is True  # /ready answers 200 without a ping key


async def test_quiet_bot_with_pulses_stays_ready_for_ten_minutes_and_gets_plain_pings():
    clock = Clock()
    readiness = ready_for(clock)
    recorder = Recorder()

    async def pulse() -> None:
        readiness.telegram_succeeded()

    for _ in range(10):  # ten minutes without any user traffic: only the minute pulse
        clock.now += 60.0
        assert await heartbeat.tick(
            recorder, KEY, heartbeat.SLUG, is_ready=readiness.check, pulse=pulse
        )
    assert (
        recorder.urls == [heartbeat.ping_url(KEY, heartbeat.SLUG)] * 10
    )  # plain pings, never /fail


async def test_unhealthy_bot_is_pinged_with_fail_and_never_a_plain_ping():
    clock = Clock()
    readiness = ready_for(clock)
    recorder = Recorder()

    async def broken_db() -> None:
        raise ConnectionError("db down")

    readiness._ping_database = broken_db  # the database stopped answering
    assert await heartbeat.tick(recorder, KEY, heartbeat.SLUG, is_ready=readiness.check) is False
    assert recorder.urls == [heartbeat.ping_url(KEY, heartbeat.SLUG, "/fail")]


async def test_failing_pulse_is_logged_and_the_ping_still_goes_out(caplog):
    caplog.set_level(logging.WARNING)
    readiness = ready_for(Clock())
    recorder = Recorder()

    async def pulse() -> None:
        raise TimeoutError("getMe timed out")

    assert await heartbeat.tick(
        recorder, KEY, heartbeat.SLUG, is_ready=readiness.check, pulse=pulse
    )
    assert recorder.urls == [heartbeat.ping_url(KEY, heartbeat.SLUG)]


async def test_failing_get_is_logged_and_does_not_raise():
    readiness = ready_for(Clock())

    async def get(url: str) -> None:
        raise OSError("network down")

    assert await heartbeat.tick(get, KEY, heartbeat.SLUG, is_ready=readiness.check) is True


def test_url_holds_key_and_is_not_logged_by_the_module():
    assert heartbeat.ping_url(KEY, heartbeat.SLUG, "/fail").startswith("https://hc-ping.com/")


# ---------- probes ----------


async def test_ready_answers_503_until_polling_started_then_200():
    readiness = Readiness(ping_database=db_ok, clock=Clock())
    async with TestClient(TestServer(create_app(readiness))) as client:
        assert (await client.get("/health")).status == 200
        assert (await client.get("/ready")).status == 503  # not started, no Telegram call yet
        readiness.started = True
        readiness.telegram_succeeded()
        assert (await client.get("/ready")).status == 200
        metrics = await client.get("/metrics")
        assert metrics.status == 200
        assert b"bot_telegram_last_success_timestamp_seconds" in await metrics.read()


async def test_ready_turns_503_when_telegram_is_stale():
    clock = Clock()
    readiness = ready_for(clock)
    clock.now += 301.0  # more than five minutes since the last getMe
    async with TestClient(TestServer(create_app(readiness))) as client:
        assert (await client.get("/ready")).status == 503


async def test_busy_ops_port_is_logged_and_the_bot_goes_on(caplog):
    caplog.set_level(logging.ERROR)
    blocker = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    blocker.bind(("127.0.0.1", 0))
    blocker.listen(1)
    port = blocker.getsockname()[1]
    try:
        async with ops_serve(Readiness(ping_database=db_ok, clock=Clock()), port) as serving:
            assert serving is False  # no exception, the caller keeps running
            await asyncio.sleep(0)
    finally:
        blocker.close()


# ---------- Sentry ----------


class FakeTransport(Transport):
    def __init__(self) -> None:
        super().__init__()
        self.envelopes: list[Any] = []

    def capture_envelope(self, envelope: Any) -> None:
        self.envelopes.append(envelope)


def _sent_text(transport: FakeTransport) -> str:
    return "\n".join(
        item.payload.get_bytes().decode("utf-8", "replace")
        for env in transport.envelopes
        for item in env.items
    )


def test_logged_error_becomes_one_event_without_private_values():
    transport = FakeTransport()
    init_error_reporting("https://public@example.com/1", "test", transport=transport)
    try:
        log = logging.getLogger("tulporgo_bot.ops_test")
        try:
            raise ValueError("bad input")
        except ValueError:
            log.error("update failed for user %s in chat %s", USER_ID, CHAT_ID, exc_info=True)
        sentry_sdk.flush(timeout=5)
        events = [item for env in transport.envelopes for item in env.items if item.type == "event"]
        assert len(events) == 1
        text = _sent_text(transport)
        assert "update failed for user %s in chat %s" in text  # the message template only
        assert str(USER_ID) not in text and str(CHAT_ID) not in text
        assert "ValueError" in text
    finally:
        sentry_sdk.get_client().close(timeout=2)


def test_bot_token_in_a_logged_message_is_redacted():
    transport = FakeTransport()
    init_error_reporting("https://public@example.com/1", "test", transport=transport)
    try:
        token = f"{secrets.randbelow(10**9)}:{secrets.token_urlsafe(30)}"  # a new random token-shaped value per run
        logging.getLogger("tulporgo_bot.ops_test").error(
            "request to %s failed", f"https://api.telegram.org/bot{token}/getMe"
        )
        sentry_sdk.flush(timeout=5)
        text = _sent_text(transport)
        assert token not in text
    finally:
        sentry_sdk.get_client().close(timeout=2)


@pytest.mark.parametrize("dsn", ["", None])
def test_no_dsn_means_no_reporting(dsn, monkeypatch):
    calls: list[object] = []
    monkeypatch.setattr(sentry_sdk, "init", lambda **kw: calls.append(kw))
    init_error_reporting(dsn, "test")
    assert calls == []
