"""Userbot operations: the probes, the port rule and the settings names.

No network beyond 127.0.0.1, no database (the ping is a fake), no Telegram. The port tests bind throw-away sockets.
"""

import logging
import secrets
import socket

import pytest
from aiohttp.test_utils import TestClient, TestServer
from sentry_sdk.envelope import Envelope
from sentry_sdk.transport import Transport
from tulporgo_userbot.infrastructure.config import UserbotOpsSettings

from tulporgo.observability.probes import Readiness, create_app, serve

from tulporgo.observability.errors import init_error_reporting


async def _ping_ok() -> None:
    return None


async def _ping_down() -> None:
    raise ConnectionError("database is down")  # any driver error means "not ready"


async def test_not_ready_until_started_and_the_database_answers():
    readiness = Readiness(ping_database=_ping_ok)
    assert await readiness.check() is False  # the worker has not started yet
    readiness.started = True
    assert await readiness.check() is True


async def test_not_ready_when_the_database_fails():
    readiness = Readiness(ping_database=_ping_down)
    readiness.started = True
    assert await readiness.check() is False


async def test_probe_endpoints_follow_the_readiness():
    readiness = Readiness(ping_database=_ping_ok)
    async with TestClient(TestServer(create_app(readiness))) as client:
        assert (await client.get("/health")).status == 200
        not_started = await client.get("/ready")
        assert not_started.status == 503
        assert await not_started.json() == {"ready": False}
        readiness.started = True
        ready = await client.get("/ready")
        assert ready.status == 200
        assert await ready.json() == {"ready": True}
        metrics = await client.get("/metrics")
        assert metrics.status == 200
        assert metrics.headers["Content-Type"].startswith("text/plain")


async def test_a_busy_probe_port_is_logged_and_the_process_goes_on():
    busy = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    busy.bind(("127.0.0.1", 0))
    port = busy.getsockname()[1]
    try:
        async with serve(Readiness(ping_database=_ping_ok), port) as bound:
            assert bound is False
    finally:
        busy.close()


async def test_a_free_probe_port_is_served_and_released():
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    async with serve(Readiness(ping_database=_ping_ok), port) as bound:
        assert bound is True


def test_ops_settings_use_the_userbot_names(monkeypatch):
    monkeypatch.delenv("USERBOT_OPS_PORT", raising=False)
    monkeypatch.delenv("USERBOT_HC_PING_KEY", raising=False)
    defaults = UserbotOpsSettings(_env_file=None)
    assert defaults.userbot_ops_port == 8091  # the bot keeps 8090
    assert defaults.userbot_hc_ping_key == ""
    monkeypatch.setenv("USERBOT_OPS_PORT", "9123")
    monkeypatch.setenv("USERBOT_HC_PING_KEY", "placeholder-key")
    set_ = UserbotOpsSettings(_env_file=None)
    assert set_.userbot_ops_port == 9123
    assert set_.userbot_hc_ping_key == "placeholder-key"


@pytest.mark.parametrize("name", ["USERBOT_OPS_PORT", "USERBOT_HC_PING_KEY"])
def test_the_bot_names_do_not_reach_the_userbot(monkeypatch, name):
    monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv(
        "TULPORGO_USERBOT_OPS_PORT", "9999"
    )  # a prefixed name is not read: aliases are exact
    assert UserbotOpsSettings(_env_file=None).userbot_ops_port == 8091


def test_the_ping_key_is_read_from_the_unprefixed_name_only(monkeypatch):
    monkeypatch.delenv("USERBOT_HC_PING_KEY", raising=False)
    monkeypatch.setenv(
        "HC_PING_KEY", "bot-key-placeholder"
    )  # the bot's key must not reach the userbot
    monkeypatch.setenv(
        "TULPORGO_USERBOT_HC_PING_KEY", "prefixed-placeholder"
    )  # a prefixed name is not read
    assert UserbotOpsSettings(_env_file=None).userbot_hc_ping_key == ""
    monkeypatch.setenv("USERBOT_HC_PING_KEY", "userbot-key-placeholder")
    assert UserbotOpsSettings(_env_file=None).userbot_hc_ping_key == "userbot-key-placeholder"


class _FakeTransport(Transport):
    """Records the envelopes Sentry would send; nothing leaves the process."""

    def __init__(self) -> None:
        super().__init__()
        self.envelopes: list[Envelope] = []

    def capture_envelope(self, envelope: Envelope) -> None:
        self.envelopes.append(envelope)


def _leaky_call(private: str) -> None:
    raise ValueError("input rejected")  # the error type must reach Sentry; the local value must not


def test_a_logged_exception_gives_one_event_without_local_values():
    transport = _FakeTransport()
    init_error_reporting("https://public@example.com/1", "test", transport=transport)
    private = "PRIVATE-" + secrets.token_hex(8)  # a runtime value: never a literal in the source
    try:
        _leaky_call(private)
    except ValueError:
        logging.getLogger("tulporgo_userbot.test").exception("could not process the request")
    events = [item for env in transport.envelopes for item in env.items if item.type == "event"]
    assert len(events) == 1
    text = b"".join(env.serialize() for env in transport.envelopes).decode("utf-8", "replace")
    assert "ValueError" in text
    assert private not in text
