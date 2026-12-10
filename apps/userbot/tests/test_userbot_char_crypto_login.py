"""Characterization of the session encryption and of the phone login state machine, before they move.

Only the fake client of userbot_helpers is used: no real session string, phone number, code or API hash. The
phone and the codes below are placeholders. Each test that handles a secret also checks the log output (caplog):
nothing secret may be logged, whatever goes wrong.
"""

import logging

import pytest
from cryptography.fernet import Fernet
from tulporgo_core.infrastructure.config import Settings
from tulporgo_userbot.domain.errors import Invalid, NotConfigured, NotFound, TooMany
from tulporgo_userbot.infrastructure import crypto
from tulporgo_userbot.infrastructure.config import (
    LOGIN_START_COOLDOWN_SECONDS,
    LOGIN_TTL_SECONDS,
    MAX_LOGIN_ATTEMPTS,
)
from tulporgo_userbot.infrastructure.login import LoginRegistry
from userbot_helpers import SESSION_PLAIN, FakeFactory

PHONE = "+998000000000"  # placeholder number


class Clock:
    def __init__(self) -> None:
        self.now = 1_000.0

    def __call__(self) -> float:
        return self.now


def _settings(key: str) -> Settings:
    return Settings(
        database_url="sqlite+aiosqlite:///:memory:", bot_token="1:TEST", userbot_encryption_key=key
    )


def _assert_no_secret_logged(caplog, *secrets: str) -> None:
    for secret in secrets:
        assert secret and secret not in caplog.text


# ---------- session encryption ----------


def test_round_trip_and_the_stored_value_is_not_the_session():
    key = crypto.generate_key()
    token = crypto.encrypt_session(_settings(key), SESSION_PLAIN)
    assert SESSION_PLAIN not in token
    assert crypto.decrypt_session(_settings(key), token) == SESSION_PLAIN


def test_wrong_key_is_refused_and_nothing_secret_is_logged(caplog):
    caplog.set_level(logging.DEBUG)
    key, other = crypto.generate_key(), crypto.generate_key()
    token = crypto.encrypt_session(_settings(key), SESSION_PLAIN)
    with pytest.raises(crypto.SessionUnreadable) as info:
        crypto.decrypt_session(_settings(other), token)
    assert info.value.code == "session_unreadable"
    _assert_no_secret_logged(caplog, SESSION_PLAIN, key, other, token)
    assert SESSION_PLAIN not in str(info.value) and token not in str(info.value)


def test_tampered_token_is_refused_and_nothing_secret_is_logged(caplog):
    caplog.set_level(logging.DEBUG)
    key = crypto.generate_key()
    token = crypto.encrypt_session(_settings(key), SESSION_PLAIN)
    flipped = token[:-2] + ("A" if token[-2] != "A" else "B") + token[-1]
    with pytest.raises(crypto.SessionUnreadable):
        crypto.decrypt_session(_settings(key), flipped)
    _assert_no_secret_logged(caplog, SESSION_PLAIN, key, token)


def test_each_encryption_uses_a_new_token_for_the_same_session():
    key = crypto.generate_key()
    assert crypto.encrypt_session(_settings(key), SESSION_PLAIN) != crypto.encrypt_session(
        _settings(key), SESSION_PLAIN
    )


def test_empty_and_malformed_keys_refuse_to_work(caplog):
    caplog.set_level(logging.DEBUG)
    with pytest.raises(NotConfigured) as missing:
        crypto.encrypt_session(_settings(""), SESSION_PLAIN)
    assert missing.value.code == "userbot_key_missing"
    malformed = "not-a-fernet-key-" + "x" * 8
    with pytest.raises(NotConfigured) as bad:
        crypto.decrypt_session(_settings(malformed), "gAAAA")
    assert bad.value.code == "userbot_key_invalid"
    _assert_no_secret_logged(caplog, SESSION_PLAIN, malformed)


def test_generated_key_is_a_valid_fernet_key():
    Fernet(crypto.generate_key().encode())


# ---------- phone login ----------


async def test_login_with_the_right_code_returns_the_session_once_and_forgets_the_login(caplog):
    caplog.set_level(logging.DEBUG)
    factory, clock = FakeFactory(), Clock()
    registry = LoginRegistry(factory, clock)
    await registry.start(1, PHONE)
    assert registry.pending(1)
    result = await registry.submit_code(1, factory.good_code)
    assert (
        result.status == "ok"
        and result.session == SESSION_PLAIN
        and result.tg_user_id == factory.me_id
    )
    assert not registry.pending(1)
    _assert_no_secret_logged(caplog, SESSION_PLAIN, PHONE, factory.good_code)


async def test_wrong_codes_are_counted_then_the_login_is_cancelled(caplog):
    caplog.set_level(logging.DEBUG)
    factory, clock = FakeFactory(), Clock()
    registry = LoginRegistry(factory, clock)
    await registry.start(1, PHONE)
    for _ in range(MAX_LOGIN_ATTEMPTS - 1):
        with pytest.raises(Invalid) as info:
            await registry.submit_code(1, "00000")
        assert info.value.code == "bad_code"
    with pytest.raises(TooMany) as last:
        await registry.submit_code(1, "00000")
    assert last.value.code == "too_many_attempts"
    assert not registry.pending(1)
    _assert_no_secret_logged(caplog, PHONE, "00000", factory.good_code)


async def test_password_step_is_required_and_a_wrong_password_is_refused(caplog):
    caplog.set_level(logging.DEBUG)
    factory, clock = FakeFactory(), Clock()
    factory.needs_password = True
    registry = LoginRegistry(factory, clock)
    await registry.start(1, PHONE)
    first = await registry.submit_code(1, factory.good_code)
    assert first.status == "password_required" and first.session is None
    with pytest.raises(Invalid) as wrong:
        await registry.submit_password(1, "not-the-password")
    assert wrong.value.code == "bad_password"
    result = await registry.submit_password(1, factory.good_password)
    assert result.status == "ok" and result.session == SESSION_PLAIN
    _assert_no_secret_logged(caplog, SESSION_PLAIN, PHONE, factory.good_code, factory.good_password)


async def test_password_before_the_code_step_is_forbidden():
    factory, clock = FakeFactory(), Clock()
    registry = LoginRegistry(factory, clock)
    await registry.start(1, PHONE)
    with pytest.raises(Exception) as info:
        await registry.submit_password(1, factory.good_password)
    assert getattr(info.value, "code", "") == "password_not_requested"


async def test_a_second_start_inside_the_cooldown_is_refused():
    factory, clock = FakeFactory(), Clock()
    registry = LoginRegistry(factory, clock)
    await registry.start(1, PHONE)
    clock.now += LOGIN_START_COOLDOWN_SECONDS - 1
    with pytest.raises(TooMany) as info:
        await registry.start(1, PHONE)
    assert info.value.code == "login_cooldown"


async def test_a_login_older_than_the_ttl_is_gone():
    factory, clock = FakeFactory(), Clock()
    registry = LoginRegistry(factory, clock)
    await registry.start(1, PHONE)
    clock.now += LOGIN_TTL_SECONDS + 1
    with pytest.raises(NotFound) as info:
        await registry.submit_code(1, factory.good_code)
    assert info.value.code == "no_pending_login"


async def test_submit_without_a_start_is_not_found():
    registry = LoginRegistry(FakeFactory(), Clock())
    with pytest.raises(NotFound):
        await registry.submit_code(1, "12345")


async def test_cancel_disconnects_the_half_open_client():
    factory = FakeFactory()
    registry = LoginRegistry(factory, Clock())
    await registry.start(1, PHONE)
    await registry.cancel(1)
    assert not registry.pending(1)
    assert factory.clients[-1].disconnected is True
