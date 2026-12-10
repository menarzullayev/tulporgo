"""An error line written while a Telethon group message is handled carries that message's ids, on the structlog and
on the stdlib line alike, through the real `TelethonClient.on_group_message` registration.

A fake client records the handler that would be registered with Telethon; no network, no session, no phone.
"""

import asyncio
import json
import logging
from types import SimpleNamespace
from typing import Any, cast

import structlog
from tulporgo_userbot.infrastructure.client import GroupMessage, TelethonClient

from tulporgo.observability.logging import configure_logging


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


def test_an_error_line_in_a_group_handler_carries_the_message_ids(capsys):
    configure_logging("INFO")
    client = TelethonClient.__new__(TelethonClient)
    cast(Any, client)._client = _FakeTelegram()  # the fake stands for Telethon's client

    async def handler(msg: GroupMessage) -> None:
        structlog.get_logger("tulporgo_userbot.test").error("group_handler_failed")
        logging.getLogger("tulporgo_userbot.test").error("group_handler_failed_stdlib")
        raise ValueError("handler failed")

    client.on_group_message(handler)
    (registered,) = cast(Any, client)._client.handlers

    try:
        asyncio.run(registered(_event()))
    except ValueError:
        pass

    lines = [
        json.loads(line) for line in capsys.readouterr().out.splitlines() if line.startswith("{")
    ]
    structured = [x for x in lines if x.get("event") == "group_handler_failed"]
    assert structured and all(x["update_id"] == 77 and x["chat_id"] == -1001234 for x in structured)
    assert all(x["user_id"] == 5555 for x in structured)
    assert all("on_group_message" in x["handler"] for x in structured)
    stdlib = [x for x in lines if x.get("event") == "group_handler_failed_stdlib"]
    assert stdlib and all(x["update_id"] == 77 and x["chat_id"] == -1001234 for x in stdlib)
