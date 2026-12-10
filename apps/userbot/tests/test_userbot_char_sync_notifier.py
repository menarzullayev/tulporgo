"""Characterization of the group refresh (sync) and of the driver notifier, before they move.

Only the fake factory and the fake bot of the userbot tests are used: no network, no session string, no phone.
Refusals are checked together with the log output (caplog): nothing secret may be logged.
"""

import logging
from datetime import date, timedelta
from typing import cast

import pytest
from aiogram import Bot
from cryptography.fernet import Fernet
from telethon import errors as tg
from tulporgo_core.infrastructure.config import Settings
from tulporgo_core.infrastructure.db import Base, make_engine, make_sessionmaker
from tulporgo_core.shared.enums import UserbotStatus
from tulporgo_userbot.domain.errors import Forbidden, TooMany
from tulporgo_userbot.infrastructure.notifier import BotNotifier
from tulporgo_userbot.infrastructure.sync import refresh_groups
from userbot_helpers import SESSION_PLAIN, FakeFactory, make_account, make_driver


class FakeBot:
    def __init__(self, error: Exception | None = None) -> None:
        self.error = error
        self.sent: list[tuple[int, str]] = []

    async def send_message(self, chat_id: int, text: str) -> None:
        if self.error is not None:
            raise self.error
        self.sent.append((chat_id, text))


def _notifier(bot: FakeBot) -> BotNotifier:
    return BotNotifier(cast(Bot, bot))  # the fake implements the one method the notifier calls


@pytest.fixture
def key() -> str:
    return Fernet.generate_key().decode()


@pytest.fixture
async def engine(tmp_path):
    eng = make_engine(f"sqlite+aiosqlite:///{(tmp_path / 'ub.db').as_posix()}")
    async with eng.begin() as c:
        await c.run_sync(Base.metadata.create_all)
    yield eng
    await eng.dispose()


@pytest.fixture
async def s(engine):
    async with make_sessionmaker(engine)() as session:
        yield session


@pytest.fixture
def settings(key):
    return Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        bot_token="123456:TEST",
        bot_username="tulporgobot",
        free_period_until=date.today() + timedelta(days=30),
        userbot_encryption_key=key,
        admin_ids=[],
    )


@pytest.fixture
def factory():
    return FakeFactory()


def _assert_no_secret_logged(caplog, *secrets: str) -> None:
    for secret in secrets:
        assert secret and secret not in caplog.text


# ---------- refresh_groups ----------


async def test_refresh_refuses_without_a_connected_account(s, settings, factory):
    driver = await make_driver(s, settings)
    account = await make_account(s, settings, driver, status=UserbotStatus.NEEDS_LOGIN)
    with pytest.raises(Forbidden) as info:
        await refresh_groups(s, account, settings, factory)
    assert info.value.code == "not_connected"
    assert factory.clients == []  # no client is built without a session


async def test_refresh_refuses_during_flood_wait_without_a_client(s, settings, factory):

    from tulporgo_core.infrastructure.db import utcnow

    driver = await make_driver(s, settings)
    account = await make_account(s, settings, driver)
    account.flood_until = utcnow() + timedelta(seconds=120)
    with pytest.raises(TooMany):
        await refresh_groups(s, account, settings, factory)
    assert factory.clients == []  # a pending wait is never bypassed, not even for a read


async def test_refresh_lists_groups_and_disconnects(s, settings, factory, caplog):
    caplog.set_level(logging.DEBUG)
    driver = await make_driver(s, settings)
    account = await make_account(s, settings, driver, groups=0)
    found = await refresh_groups(s, account, settings, factory)
    assert {g.chat_id for g in found} == {-1001, -1002, -1003}
    (client,) = factory.clients
    assert client.connected and client.disconnected
    _assert_no_secret_logged(caplog, SESSION_PLAIN)


async def test_refresh_flood_wait_stores_the_wait_and_raises(s, settings, factory, caplog):
    caplog.set_level(logging.DEBUG)
    driver = await make_driver(s, settings)
    account = await make_account(s, settings, driver)
    factory.list_error = tg.FloodWaitError(request=None, capture=90)
    with pytest.raises(TooMany):
        await refresh_groups(s, account, settings, factory)
    assert account.flood_until is not None
    assert account.status == UserbotStatus.FLOOD_WAIT
    assert factory.clients[0].disconnected
    _assert_no_secret_logged(caplog, SESSION_PLAIN)


async def test_refresh_revoked_session_is_refused_and_not_logged(s, settings, factory, caplog):
    caplog.set_level(logging.DEBUG)
    driver = await make_driver(s, settings)
    account = await make_account(s, settings, driver)
    factory.list_error = tg.SessionRevokedError(request=None)
    with pytest.raises(Forbidden) as info:
        await refresh_groups(s, account, settings, factory)
    assert info.value.code == "session_revoked"
    assert account.status != UserbotStatus.CONNECTED
    assert factory.clients[0].disconnected
    _assert_no_secret_logged(caplog, SESSION_PLAIN)


# ---------- BotNotifier ----------


async def test_notifier_sends_through_the_bot():
    bot = FakeBot()
    await _notifier(bot).send(42, "Yangi buyurtma")
    assert bot.sent == [(42, "Yangi buyurtma")]


async def test_notifier_swallows_a_failed_send_and_logs_only_the_type(caplog):
    caplog.set_level(logging.WARNING)
    bot = FakeBot(error=RuntimeError("chat not found: secret-detail-123"))
    await _notifier(bot).send(42, "text")  # must not raise
    assert "could not notify driver 42: RuntimeError" in caplog.text
    assert "secret-detail-123" not in caplog.text
