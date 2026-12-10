"""Update outcome metrics for failures the bot catches itself (ErrorMiddleware on a router of the bot).

Most failures in production are caught by ErrorMiddleware, so they must count as "error" too. The probes here
carry the real ErrorMiddleware; the counter is read from the default Prometheus registry.
"""

from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.methods import SendMessage
from bot_harness import Env
from prometheus_client import REGISTRY
from tulporgo_bot.presentation.handlers.errors import ErrorMiddleware


def _count(kind: str, outcome: str) -> float:
    return REGISTRY.get_sample_value("bot_updates_total", {"type": kind, "outcome": outcome}) or 0.0


def _router(text_handler, data_handler) -> Router:
    probe = Router(name="metrics_probe")
    probe.message.middleware(ErrorMiddleware())
    probe.callback_query.middleware(ErrorMiddleware())

    @probe.message(F.text == "fail")
    async def on_message(message):
        return await text_handler()

    @probe.callback_query(F.data == "fail")
    async def on_callback(callback):
        return await data_handler()

    @probe.message(F.text == "fine")
    async def fine(message):
        return None

    return probe


async def _raise_domain_free():
    raise RuntimeError("planted handler failure")


async def _not_modified():
    raise TelegramBadRequest(
        method=SendMessage(chat_id=1, text="x"), message="Bad Request: message is not modified"
    )


async def test_failure_caught_by_the_bot_error_middleware_counts_as_error_for_a_message(tmp_path):
    env = await Env(tmp_path).start(probe=_router(_raise_domain_free, _raise_domain_free))
    try:
        await env.user(1, name="Caught")
        ok, error = _count("message", "ok"), _count("message", "error")
        await env.say(1, "fail")  # ErrorMiddleware reports to the user and swallows the exception
        assert _count("message", "error") == error + 1
        assert _count("message", "ok") == ok
    finally:
        await env.stop()


async def test_failure_caught_by_the_bot_error_middleware_counts_as_error_for_a_callback(tmp_path):
    env = await Env(tmp_path).start(probe=_router(_raise_domain_free, _raise_domain_free))
    try:
        await env.user(1, name="Caught")
        ok, error = _count("callback_query", "ok"), _count("callback_query", "error")
        await env.press(1, "fail")
        assert _count("callback_query", "error") == error + 1
        assert _count("callback_query", "ok") == ok
    finally:
        await env.stop()


async def test_not_modified_is_not_a_failure(tmp_path):
    env = await Env(tmp_path).start(probe=_router(_not_modified, _not_modified))
    try:
        await env.user(1, name="Same")
        ok, error = _count("message", "ok"), _count("message", "error")
        await env.say(
            1, "fail"
        )  # the same card pressed twice: the middleware returns without an error
        assert _count("message", "error") == error
        assert _count("message", "ok") == ok + 1
    finally:
        await env.stop()
