"""Tests of the logging template (decisions 0008.75-0008.79): JSON, masking, context, middlewares."""

import asyncio
import io
import json
import logging
from collections.abc import MutableMapping
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any, cast

import pytest
import structlog
from aiogram import Bot, Dispatcher
from aiogram.types import Chat, ErrorEvent, Message, Update, User

from tulporgo.observability.context_aiogram import HandlerLogContext, UpdateLogContext
from tulporgo.observability.context_asgi import RequestLogContext
from tulporgo.observability.context_telethon import log_context
from tulporgo.observability.logging import MASK, configure_logging

# Built at run time so no token-shaped literal sits in the source (secret scanners).
FAKE_BOT_TOKEN = "12345678" + ":" + "fake" * 9
FAKE_SECRET = "not-a-real-secret-" + "value"


@pytest.fixture
def buf(monkeypatch: pytest.MonkeyPatch) -> io.StringIO:
    monkeypatch.delenv("LOG_FORMAT", raising=False)
    structlog.contextvars.clear_contextvars()
    out = io.StringIO()
    configure_logging(stream=out)
    return out


def lines(out: io.StringIO) -> list[dict[str, Any]]:
    return [json.loads(line) for line in out.getvalue().splitlines() if line.strip()]


def test_structlog_line_is_json_with_required_keys(buf: io.StringIO) -> None:
    structlog.get_logger("app").info("started", workers=2)
    (line,) = lines(buf)
    assert line["event"] == "started"
    assert line["level"] == "info"
    assert line["logger"] == "app"
    assert line["workers"] == 2
    assert line["timestamp"].endswith("Z")


def test_stdlib_line_goes_through_the_same_chain(buf: io.StringIO) -> None:
    logging.getLogger("aiogram.dispatcher").warning(
        "polling %s", "stopped", extra={"api_key": FAKE_SECRET}
    )
    (line,) = lines(buf)
    assert line["event"] == "polling stopped"
    assert line["level"] == "warning"
    assert line["api_key"] == MASK


def test_secret_keys_and_bot_tokens_are_masked(buf: io.StringIO) -> None:
    log = structlog.get_logger("app")
    log.info(
        f"connecting with {FAKE_BOT_TOKEN}",
        token=FAKE_SECRET,
        db={"dsn": FAKE_SECRET, "host": "db"},
        headers=[{"Authorization": FAKE_SECRET}],
        init_data=FAKE_SECRET,
        phone_number=FAKE_SECRET,
        url=f"https://api.telegram.org/bot{FAKE_BOT_TOKEN}/getMe",
        user_id=42,
    )
    raw = buf.getvalue()
    assert FAKE_SECRET not in raw
    assert FAKE_BOT_TOKEN not in raw
    (line,) = lines(buf)
    assert line["token"] == MASK
    assert line["db"] == {"dsn": MASK, "host": "db"}
    assert line["user_id"] == 42  # numeric ids are not secrets (0008.76)


def test_exception_text_is_masked(buf: io.StringIO) -> None:
    try:
        raise RuntimeError(f"bad token {FAKE_BOT_TOKEN}")
    except RuntimeError:
        logging.getLogger("app").exception("send failed")
    assert FAKE_BOT_TOKEN not in buf.getvalue()
    assert "RuntimeError" in lines(buf)[0]["exception"]


def test_bound_context_is_on_structlog_and_stdlib_lines(buf: io.StringIO) -> None:
    structlog.contextvars.bind_contextvars(update_id=7, user_id=8, chat_id=9)
    structlog.get_logger("app").info("a")
    logging.getLogger("lib").info("b")
    for line in lines(buf):
        assert (line["update_id"], line["user_id"], line["chat_id"]) == (7, 8, 9)
    structlog.contextvars.clear_contextvars()


def test_console_format_only_on_request(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_FORMAT", "console")
    out = io.StringIO()
    configure_logging(stream=out)
    structlog.get_logger("app").info("hello", token=FAKE_SECRET)
    text = out.getvalue()
    assert "hello" in text
    assert FAKE_SECRET not in text
    with pytest.raises(json.JSONDecodeError):
        json.loads(text.splitlines()[0])


def test_unknown_log_format_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_FORMAT", "xml")
    with pytest.raises(ValueError, match="LOG_FORMAT"):
        configure_logging(stream=io.StringIO())


async def test_aiogram_middlewares_bind_and_clear_context() -> None:
    from aiogram.types import Update

    update = Update.model_validate(
        {
            "update_id": 5,
            "message": {
                "message_id": 1,
                "date": 0,
                "chat": {"id": 9, "type": "private"},
                "from": {"id": 7, "is_bot": False, "first_name": "u"},
                "text": "hi",
            },
        }
    )
    seen: dict[str, Any] = {}

    async def on_message(*_: Any) -> None: ...

    async def inner(event: Any, data: dict[str, Any]) -> None:
        async def leaf(_e: Any, _d: dict[str, Any]) -> None:
            seen.update(structlog.contextvars.get_contextvars())

        await HandlerLogContext()(leaf, event, data)

    data = {
        "event_from_user": SimpleNamespace(id=7),
        "event_chat": SimpleNamespace(id=9),
        "handler": SimpleNamespace(callback=on_message),
    }
    structlog.contextvars.bind_contextvars(stale="x")
    await UpdateLogContext()(inner, update, data)
    assert seen["update_id"] == 5
    assert (seen["user_id"], seen["chat_id"], seen["event_type"]) == (7, 9, "message")
    assert seen["handler"].endswith("on_message")
    assert "stale" not in seen
    assert structlog.contextvars.get_contextvars() == {}


def test_known_log_level_is_applied() -> None:
    configure_logging("debug", stream=io.StringIO())
    assert logging.getLogger().level == logging.DEBUG


def test_unknown_log_level_falls_back_to_info_with_one_warning() -> None:
    out = io.StringIO()
    configure_logging("verbose", stream=out)
    assert logging.getLogger().level == logging.INFO
    warned = [line for line in lines(out) if line["event"] == "log_level_invalid"]
    assert len(warned) == 1
    assert warned[0]["given"] == "verbose"
    assert warned[0]["level"] == "warning"


async def test_telethon_wrapper_binds_ids_and_handler() -> None:
    seen: dict[str, Any] = {}

    @log_context
    async def on_message(_event: Any) -> str:
        seen.update(structlog.contextvars.get_contextvars())
        return "ok"

    event = SimpleNamespace(id=3, sender_id=7, chat_id=9)
    assert await on_message(event) == "ok"
    assert (seen["update_id"], seen["user_id"], seen["chat_id"]) == (3, 7, 9)
    assert seen["handler"].endswith("on_message")
    assert structlog.contextvars.get_contextvars() == {}


async def test_asgi_middleware_binds_request_id() -> None:
    seen: dict[str, Any] = {}
    sent: list[MutableMapping[str, Any]] = []

    async def app(_scope: Any, _receive: Any, send: Any) -> None:
        seen.update(structlog.contextvars.get_contextvars())
        await send({"type": "http.response.start", "status": 200, "headers": []})

    async def send(message: MutableMapping[str, Any]) -> None:
        sent.append(message)

    async def receive() -> dict[str, Any]:
        return {"type": "http.request"}

    scope = {
        "type": "http",
        "method": "GET",
        "path": "/health",
        "headers": [(b"x-request-id", b"abc-1")],
    }
    await RequestLogContext(app)(scope, receive, send)
    assert (seen["request_id"], seen["method"], seen["path"]) == ("abc-1", "GET", "/health")
    assert (b"x-request-id", b"abc-1") in sent[0]["headers"]

    scope["headers"] = [(b"x-request-id", b"bad id; drop table")]
    await RequestLogContext(app)(scope, receive, send)
    assert seen["request_id"] != "bad id; drop table"
    assert len(seen["request_id"]) == 32


async def test_aiogram_error_handler_still_sees_the_context() -> None:
    """The framework logs a handler error after the middleware frame: ids must survive until then."""
    dp = Dispatcher()
    dp.update.outer_middleware(UpdateLogContext())
    dp.message.middleware(HandlerLogContext())
    seen: dict[int, dict[str, Any]] = {}

    async def fails(message: Message) -> None:
        await asyncio.sleep(0.001 * (message.message_id % 3))
        raise ValueError("boom")

    async def on_error(event: ErrorEvent) -> bool:
        seen[event.update.update_id] = dict(structlog.contextvars.get_contextvars())
        return True

    dp.message.register(fails)
    dp.errors.register(on_error)

    def update(n: int) -> Update:
        message = Message(
            message_id=n,
            date=datetime.now(UTC),
            chat=Chat(id=-n, type="private"),
            from_user=User(id=1000 + n, is_bot=False, first_name="A"),
            text="t",
        )
        return Update(update_id=n, message=message)

    bot = Bot("123456:" + "A" * 35)
    await asyncio.gather(
        *(asyncio.create_task(dp.feed_update(bot, update(n))) for n in range(1, 31))
    )
    for n in range(1, 31):
        assert seen[n]["user_id"] == 1000 + n
        assert seen[n]["chat_id"] == -n
        assert seen[n]["update_id"] == n
        assert "fails" in seen[n]["handler"]


async def test_telethon_error_outside_the_wrapper_still_has_the_ids() -> None:
    """The caller logs after the wrapper's frame is gone; the ids must outlive it, then the next event starts clean."""

    @log_context
    async def fails(event: Any) -> None:
        raise ValueError("boom")

    @log_context
    async def ok(event: Any) -> dict[str, Any]:
        return dict(structlog.contextvars.get_contextvars())

    with pytest.raises(ValueError, match="boom"):
        await fails(SimpleNamespace(id=3, sender_id=7, chat_id=9))
    ctx = structlog.contextvars.get_contextvars()
    assert (ctx["update_id"], ctx["user_id"], ctx["chat_id"]) == (3, 7, 9)

    seen = await ok(SimpleNamespace(id=4, sender_id=8, chat_id=10))
    assert (seen["update_id"], seen["user_id"], seen["chat_id"]) == (4, 8, 10)
    assert (
        "fails" not in seen["handler"]
    )  # the next event carries its own handler name, not the failed one
    structlog.contextvars.clear_contextvars()


async def test_asgi_error_outside_the_middleware_still_has_the_request_id() -> None:
    async def app(scope: Any, receive: Any, send: Any) -> None:
        raise ValueError("boom")

    scope = {"type": "http", "method": "GET", "path": "/x", "headers": [(b"x-request-id", b"r1")]}
    with pytest.raises(ValueError, match="boom"):
        await RequestLogContext(app)(scope, cast(Any, None), cast(Any, None))
    assert structlog.contextvars.get_contextvars()["request_id"] == "r1"
    structlog.contextvars.clear_contextvars()
