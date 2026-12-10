"""Worker process: `python -m tulporgo_userbot`.

Loads the connected accounts every tick (new logins, pauses and "Hisobni uzish" take effect within TICK_SECONDS), runs
each account with its own Telethon session (device model "TulporGo (driver)"), listens for `UserbotStopped` /
`PaymentConfirmed` events and shuts down gracefully. Sessions are decrypted only in memory.
"""

import asyncio
import contextlib
import logging
import signal
from collections.abc import Callable

from aiogram import Bot
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from redis.asyncio import Redis
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tulporgo_core.infrastructure.config import Settings, get_settings
from tulporgo_core.infrastructure.db import make_engine, make_sessionmaker
from tulporgo_core.infrastructure.events import (
    Event,
    InMemoryBus,
    PaymentConfirmed,
    RedisBus,
    UserbotStopped,
)

from tulporgo.observability.logging import configure_logging

from ..application.ports import ClientFactory
from ..infrastructure.client import make_telethon_factory
from ..infrastructure.config import TICK_SECONDS
from ..infrastructure.notifier import BotNotifier, Notifier
from ..infrastructure.reader import BotCardSender, CardSender, Reader
from ..infrastructure.scheduler import Scheduler

log = logging.getLogger(__name__)


class Worker:
    def __init__(
        self,
        scheduler: Scheduler,
        bus: InMemoryBus,
        tick_seconds: float = TICK_SECONDS,
        reader: Reader | None = None,
    ) -> None:
        self.scheduler = scheduler
        self.reader = reader
        self.bus = bus
        self.tick_seconds = tick_seconds
        self.stop = asyncio.Event()
        self.wake = asyncio.Event()
        bus.subscribe(UserbotStopped, self._on_stopped)
        bus.subscribe(PaymentConfirmed, self._on_plan_change)

    async def _on_stopped(self, event: Event) -> None:
        if not isinstance(
            event, UserbotStopped
        ):  # subscribe() routes by type; this narrows for mypy only
            return
        await self.scheduler.forget(event.account_id)  # idempotent: forgetting twice is a no-op
        self.wake.set()

    async def _on_plan_change(self, _event: Event) -> None:
        self.wake.set()  # plan limits are re-read at the next tick

    async def run(self) -> None:
        try:
            while not self.stop.is_set():
                try:
                    await self.scheduler.tick()
                except Exception:
                    log.exception("tick failed")
                if self.reader is not None:
                    try:
                        await self.reader.refresh()  # decision 73: who reads which group, old cards
                    except Exception:
                        log.exception("reader refresh failed")
                self.wake.clear()
                waiters = [
                    asyncio.ensure_future(self.stop.wait()),
                    asyncio.ensure_future(self.wake.wait()),
                ]
                try:
                    await asyncio.wait(
                        waiters, timeout=self.tick_seconds, return_when=asyncio.FIRST_COMPLETED
                    )
                finally:
                    for w in waiters:
                        w.cancel()
        finally:
            if self.reader is not None:
                await self.reader.close()
            await self.scheduler.close()


def build_worker(
    settings: Settings,
    maker: async_sessionmaker[AsyncSession],
    bus: InMemoryBus,
    factory: ClientFactory,
    notifier: Notifier,
    sender: CardSender | None = None,
) -> Worker:
    scheduler = Scheduler(maker, settings, bus, factory, notifier)
    reader = (
        Reader(maker, settings, scheduler.client_for, scheduler.live_client, sender)
        if sender
        else None
    )
    return Worker(scheduler, bus, reader=reader)


async def run() -> None:
    configure_logging("INFO")
    settings = get_settings()
    maker = make_sessionmaker(make_engine(settings.database_url))
    bus: InMemoryBus  # RedisBus is a subclass
    if settings.redis_url:
        import redis.asyncio as redis

        from_url: Callable[[str], Redis] = (
            redis.from_url
        )  # typed alias: the redis package has no stubs here
        bus = RedisBus(from_url(settings.redis_url))
    else:
        bus = InMemoryBus()
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    worker = build_worker(
        settings, maker, bus, make_telethon_factory(), BotNotifier(bot), BotCardSender(bot)
    )
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with contextlib.suppress(
            NotImplementedError
        ):  # Windows: Ctrl+C raises KeyboardInterrupt instead
            loop.add_signal_handler(sig, worker.stop.set)
    listener = asyncio.create_task(bus.listen(worker.stop)) if isinstance(bus, RedisBus) else None
    try:
        await worker.run()
    finally:
        worker.stop.set()
        if listener:
            await listener
        await bot.session.close()
