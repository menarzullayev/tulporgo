"""The worker's real `run()` configures the logging, and a group handler's lines go through that configuration with the
message's ids bound.

No network and no Telegram: the fake client only records the handler that Telethon would call; the worker loop is
replaced by a no-op. The bot token is a placeholder that no request uses.
"""

import json
from types import SimpleNamespace
from typing import Any, cast

import pytest
import structlog
from cryptography.fernet import Fernet
from tulporgo_core.infrastructure.config import Settings
from tulporgo_userbot.composition import worker as worker_mod
from tulporgo_userbot.infrastructure.client import GroupMessage, TelethonClient
from userbot_helpers import FakeFactory

from tulporgo.observability.logging import configure_logging as real_configure_logging


class _FakeTelegram:
    def __init__(self) -> None:
        self.handlers: list = []

    def add_event_handler(self, handler, _filter) -> None:
        self.handlers.append(handler)


def _event() -> SimpleNamespace:
    return SimpleNamespace(
        is_private=False,
        raw_text="taxi to Samarqand",
        out=False,
        sender=None,
        chat=None,
        chat_id=-1001234,
        id=77,
        sender_id=5555,
        date=None,
    )


async def test_run_configures_the_logging_that_the_group_handler_lines_go_through(
    monkeypatch, tmp_path, capsys
):
    calls: list[str] = []

    def spy(level: str) -> None:
        calls.append(level)
        real_configure_logging(level)

    settings = Settings(
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'u.db').as_posix()}",
        bot_token="123456:TEST",
        userbot_encryption_key=Fernet.generate_key().decode(),
    )

    async def no_loop(self) -> None:
        return None

    monkeypatch.setattr(worker_mod, "configure_logging", spy)
    monkeypatch.setattr(worker_mod, "get_settings", lambda: settings)
    monkeypatch.setattr(worker_mod, "make_telethon_factory", lambda: FakeFactory())
    monkeypatch.setattr(worker_mod.Worker, "run", no_loop)
    await worker_mod.run()
    assert calls == ["INFO"]  # run() configures the logging once, before it does anything else

    client = TelethonClient.__new__(TelethonClient)
    cast(Any, client)._client = _FakeTelegram()

    async def handler(msg: GroupMessage) -> None:
        structlog.get_logger("tulporgo_userbot.test").error("group_handler_failed")
        raise ValueError("handler failed")

    client.on_group_message(handler)
    (registered,) = cast(Any, client)._client.handlers
    with pytest.raises(ValueError):
        await registered(_event())

    lines = [
        json.loads(x) for x in capsys.readouterr().out.splitlines() if "group_handler_failed" in x
    ]
    assert lines and all(x["update_id"] == 77 for x in lines)
    assert all(x["chat_id"] == -1001234 for x in lines)
    assert all(x["user_id"] == 5555 for x in lines)
