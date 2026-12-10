"""Characterization of the userbot service rules that move to the application layer.

Only the fake factory and the fake client of userbot_helpers are used: no network, no session string, no phone.
Refusals are checked together with the log output (caplog): nothing secret may be logged.
"""

import logging
from datetime import date, timedelta

import pytest
from cryptography.fernet import Fernet
from tulporgo_core.infrastructure import users
from tulporgo_core.infrastructure.config import Settings
from tulporgo_core.infrastructure.db import Base, make_engine, make_sessionmaker
from tulporgo_core.shared.enums import UserbotStatus
from tulporgo_userbot.application import service
from tulporgo_userbot.domain.errors import Forbidden, NotFound
from tulporgo_userbot.infrastructure import crypto
from userbot_helpers import SESSION_PLAIN, FakeFactory, make_account, make_driver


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


async def test_require_consent_refuses_a_missing_or_unaccepted_account(s, settings):
    driver = await make_driver(s, settings)
    account = await make_account(s, settings, driver, consent=False)
    with pytest.raises(Forbidden) as info:
        service.require_consent(account)
    assert info.value.code == "consent_required"
    with pytest.raises(Forbidden):
        service.require_consent(None)


async def test_accept_consent_creates_the_account_with_safe_defaults(s, settings):
    driver = await make_driver(s, settings)
    account = await service.accept_consent(s, driver, settings)
    assert account.consent_at is not None
    assert account.status == UserbotStatus.NEEDS_LOGIN
    assert account.session_encrypted is None
    assert account.min_interval_minutes == settings.userbot_min_interval_minutes
    assert account.risk_acknowledged is False


async def test_finish_login_refuses_without_consent_and_stores_nothing(s, settings, caplog):
    caplog.set_level(logging.DEBUG)
    driver = await make_driver(s, settings)
    account = await make_account(
        s, settings, driver, consent=False, status=UserbotStatus.NEEDS_LOGIN
    )
    account.session_encrypted = None
    with pytest.raises(Forbidden):
        await service.finish_login(
            s, account, crypto.FernetSessionCipher(settings), SESSION_PLAIN, 5
        )
    assert account.session_encrypted is None
    _assert_no_secret_logged(caplog, SESSION_PLAIN)


async def test_finish_login_stores_only_the_encrypted_session(s, settings, caplog):
    caplog.set_level(logging.DEBUG)
    driver = await make_driver(s, settings)
    account = await service.accept_consent(s, driver, settings)
    account.flood_until = None
    await service.finish_login(s, account, crypto.FernetSessionCipher(settings), SESSION_PLAIN, 5)
    assert account.status == UserbotStatus.CONNECTED
    assert account.tg_user_id == 5
    assert account.session_encrypted and SESSION_PLAIN not in account.session_encrypted
    _assert_no_secret_logged(caplog, SESSION_PLAIN)


async def test_require_driver_and_account_refuse_the_wrong_owner(s, settings):
    user = await users.get_or_create_user(s, 999_001, username=None, first_name="Yo'lovchi")
    with pytest.raises(Forbidden) as info:
        await service.require_driver(s, user)
    assert info.value.code == "not_driver"
    driver = await make_driver(s, settings)
    with pytest.raises(NotFound) as info:
        await service.require_account(s, driver)
    assert info.value.code == "not_connected"


async def test_disconnect_logs_out_remotely_and_deletes_the_local_session(
    s, settings, factory, caplog
):
    caplog.set_level(logging.DEBUG)
    driver = await make_driver(s, settings)
    account = await make_account(s, settings, driver, groups=2)
    await service.disconnect_account(s, account, crypto.FernetSessionCipher(settings), factory)
    assert factory.logged_out_sessions == [SESSION_PLAIN]
    assert account.session_encrypted is None
    assert account.tg_user_id is None
    assert account.consent_at is None
    assert account.status == UserbotStatus.NEEDS_LOGIN
    assert list(account.groups) == []
    _assert_no_secret_logged(caplog, SESSION_PLAIN)


async def test_disconnect_deletes_locally_even_when_the_remote_logout_fails(
    s, settings, factory, caplog
):
    caplog.set_level(logging.DEBUG)
    driver = await make_driver(s, settings)
    account = await make_account(s, settings, driver, groups=1)
    factory.logout_error = ConnectionError("network down")
    await service.disconnect_account(s, account, crypto.FernetSessionCipher(settings), factory)
    assert account.session_encrypted is None
    assert account.status == UserbotStatus.NEEDS_LOGIN
    assert "remote log_out failed (ConnectionError)" in caplog.text
    _assert_no_secret_logged(caplog, SESSION_PLAIN)
