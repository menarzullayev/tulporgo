"""Characterization of the worker process entry and of the worker wiring, before they move.

The process runs against a throw-away SQLite file, a fake Telethon factory and a fake card sender: no network, no
session string, no phone. The bot token is a placeholder that is never used for a request.
"""

import pytest
from cryptography.fernet import Fernet
from tulporgo_core.infrastructure.config import Settings
from tulporgo_core.infrastructure.db import make_engine, make_sessionmaker
from tulporgo_core.infrastructure.events import InMemoryBus
from tulporgo_userbot.composition import worker as worker_mod
from userbot_helpers import FakeFactory, FakeNotifier


class FakeSender:
    async def send(self, chat_id: int, text: str, buttons, **kwargs) -> int:
        return 1

    async def edit(self, chat_id: int, message_id: int, text: str, buttons) -> None:
        return None

    async def delete(self, chat_id: int, message_id: int) -> None:
        return None


@pytest.fixture
def settings(tmp_path) -> Settings:
    return Settings(
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'ub.db').as_posix()}",
        bot_token="123456:TEST",
        userbot_encryption_key=Fernet.generate_key().decode(),
    )


def test_build_worker_has_a_reader_only_when_a_card_sender_is_given(settings, tmp_path):
    maker = make_sessionmaker(make_engine(settings.database_url))
    bus = InMemoryBus()
    without = worker_mod.build_worker(settings, maker, bus, FakeFactory(), FakeNotifier())
    assert without.reader is None
    with_sender = worker_mod.build_worker(
        settings, maker, bus, FakeFactory(), FakeNotifier(), sender=FakeSender()
    )
    assert with_sender.reader is not None


async def test_run_starts_and_stops_cleanly_without_redis(settings, monkeypatch):
    started: list[worker_mod.Worker] = []

    async def fake_run(self) -> None:
        started.append(self)

    monkeypatch.setattr(worker_mod.Worker, "run", fake_run)
    monkeypatch.setattr(worker_mod, "get_settings", lambda: settings)
    monkeypatch.setattr(worker_mod, "make_telethon_factory", lambda: FakeFactory())
    await worker_mod.run()
    (worker,) = started
    assert (
        worker.stop.is_set()
    )  # the finally block stops the loop even when the run returns normally
