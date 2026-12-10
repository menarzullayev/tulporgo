"""Characterization of the Telegram HTTP wrapper of Stars and of two confirmations at the same time.

The HTTP wrapper talks to a fake Bot API server started here; the token and the server address are built at run
time. The concurrency test needs a real PostgreSQL or MySQL (row locks do nothing in SQLite): it runs when
TULPORGO_TEST_PG_URL is set and is reported as SKIPPED otherwise.
"""

import asyncio
import os

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from pay_helpers import make_driver, make_payment, make_settings
from tulporgo_core.infrastructure.db import make_engine, make_sessionmaker, session_scope
from tulporgo_core.infrastructure.models import Base
from tulporgo_core.shared.enums import PaymentStatus
from tulporgo_core.shared.errors import Invalid
from tulporgo_payments.application import service
from tulporgo_payments.infrastructure.providers import stars


def _token() -> str:
    return "".join(["1234", "5678", ":", "run-time-", "token-value-", "123456"])


async def test_http_wrapper_returns_the_result_of_an_ok_call(monkeypatch):
    async def get_me(request: web.Request) -> web.Response:
        return web.json_response({"ok": True, "result": {"id": 42, "is_bot": True}})

    app = web.Application()
    app.router.add_post(f"/bot{_token()}/getMe", get_me)
    server = TestServer(app)
    await server.start_server()
    try:
        monkeypatch.setattr(stars, "API_BASE", str(server.make_url("")).rstrip("/"))
        result = await stars.http_tg_call(_token())("getMe", {})
        assert result == {"id": 42, "is_bot": True}
    finally:
        await server.close()


async def test_http_wrapper_turns_a_refused_call_into_invalid_with_the_description(monkeypatch):
    async def refuse(request: web.Request) -> web.Response:
        return web.json_response({"ok": False, "description": "Bad Request: amount is too small"})

    app = web.Application()
    app.router.add_post(f"/bot{_token()}/sendInvoice", refuse)
    server = TestServer(app)
    await server.start_server()
    try:
        monkeypatch.setattr(stars, "API_BASE", str(server.make_url("")).rstrip("/"))
        with pytest.raises(Invalid) as info:
            await stars.http_tg_call(_token())("sendInvoice", {})
        assert info.value.code == "telegram_error"
        assert "amount is too small" in str(info.value)
    finally:
        await server.close()


async def test_http_wrapper_hides_the_token_when_the_server_is_unreachable(monkeypatch):
    server = TestServer(web.Application())
    await server.start_server()
    unreachable = str(server.make_url("")).rstrip("/")
    await server.close()  # the port is closed now: connecting fails
    monkeypatch.setattr(stars, "API_BASE", unreachable)
    with pytest.raises(ConnectionError) as info:
        await stars.http_tg_call(_token())("getMe", {})
    assert _token() not in str(info.value)
    assert "getMe" in str(info.value)


PG_URL = os.environ.get("TULPORGO_TEST_PG_URL", "")


@pytest.mark.skipif(not PG_URL, reason="needs TULPORGO_TEST_PG_URL (a real PostgreSQL or MySQL)")
async def test_two_confirmations_at_the_same_time_extend_the_subscription_once():
    engine = make_engine(PG_URL)
    maker = make_sessionmaker(engine)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
            await conn.run_sync(Base.metadata.create_all)
        settings = make_settings(database_url=PG_URL)
        async with session_scope(maker) as s:
            d = await make_driver(s, settings)
            payment = await make_payment(s, d.user, "click", settings=settings)
            payment_id, driver_id = payment.id, d.id

        async def confirm_once() -> None:
            async with session_scope(maker) as s:
                p = await service.get_payment(s, payment_id, lock=True)
                if p.status == PaymentStatus.PAID:
                    return
                await service.confirm(s, p, external_id="same-charge")

        await asyncio.gather(confirm_once(), confirm_once())

        async with session_scope(maker) as s:
            p = await service.get_payment(s, payment_id)
            assert p.status == PaymentStatus.PAID
            from tulporgo_core.infrastructure.models import Driver

            driver = await s.get(Driver, driver_id)
            first = driver.subscription_until
        async with session_scope(maker) as s:
            p = await service.get_payment(s, payment_id)
            await service.confirm(s, p, external_id="same-charge")  # a third one is a no-op
        async with session_scope(maker) as s:
            driver = await s.get(Driver, driver_id)
            assert driver.subscription_until == first
    finally:
        await engine.dispose()
