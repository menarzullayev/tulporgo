"""Background hooks run inside the bot process: expiry reminders and payment-confirmed notifications.

The bot calls `setup_jobs(bot, maker, settings)` once at start-up (optionally `bus=` to also notify drivers about
payments confirmed in other processes, e.g. Click/Payme callbacks handled by the API). The handle it returns can be
used with or without `await`.
"""

import asyncio
import logging
from collections.abc import Generator
from datetime import datetime, timedelta
from typing import Any

from aiogram import Bot
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from tulporgo_core.infrastructure import billing
from tulporgo_core.infrastructure.config import Settings
from tulporgo_core.infrastructure.db import session_scope, utcnow
from tulporgo_core.infrastructure.events import Event, InMemoryBus, PaymentConfirmed
from tulporgo_core.infrastructure.models import Driver, Payment
from tulporgo_core.shared.enums import PaymentStatus
from tulporgo_core.shared.i18n import lang_of, t

log = logging.getLogger(__name__)
REMIND_BEFORE = timedelta(days=3)
CHECK_EVERY = 3600  # seconds
_SENT: set[tuple[int, str]] = (
    set()
)  # (driver_id, subscription_until) already reminded in this process


class JobsHandle:
    def __init__(self, tasks: list[asyncio.Task[Any]]) -> None:
        self.tasks = tasks

    def cancel(self) -> None:
        for task in self.tasks:
            task.cancel()

    def __await__(self) -> Generator[Any, None, JobsHandle]:
        async def _done() -> JobsHandle:
            return self

        return _done().__await__()


async def run_reminders(
    bot: Bot,
    maker: async_sessionmaker[AsyncSession],
    settings: Settings,
    now: datetime | None = None,
    sent: set[tuple[int, str]] | None = None,
) -> int:
    """Message drivers whose paid/trial period ends within 3 days. Never during the free period (nothing to renew).
    Dedupe is per (driver, expiry) in memory: a restart can repeat a reminder once, never spam it."""
    from ..presentation import bot as botmod

    now = now or utcnow()
    sent = _SENT if sent is None else sent
    if billing.in_free_period(settings, now.date()):
        return 0
    count = 0
    async with session_scope(maker) as s:
        drivers = (
            (
                await s.execute(
                    select(Driver).where(
                        Driver.subscription_until > now,
                        Driver.subscription_until <= now + REMIND_BEFORE,
                    )
                )
            )
            .scalars()
            .all()
        )
        for d in drivers:
            until = d.subscription_until
            if until is None:  # the query filters on it; None cannot occur
                continue
            key = (d.id, until.isoformat())
            if key in sent:
                continue
            lg = lang_of(d.user.lang)
            markup = botmod.kb(
                [[botmod.btn(t("pay.btn.renew", lg), data="pay:home", style="primary")]]
            )
            if await botmod._send(
                bot, d.user.tg_id, t("pay.reminder", lg, date=botmod.fmt_date(until)), markup
            ):
                sent.add(key)
                count += 1
    return count


def setup_jobs(
    bot: Bot,
    maker: async_sessionmaker[AsyncSession],
    settings: Settings,
    bus: InMemoryBus | None = None,
) -> JobsHandle:
    from ..presentation import bot as botmod

    botmod.STATE["maker"] = maker
    tasks: list[asyncio.Task[Any]] = []

    if bus is not None:

        async def notify_when_committed(payment_id: int) -> None:
            # events are published before the publisher's transaction commits: wait until the payment is visible
            for delay in (0, 0.5, 1, 2, 4):
                await asyncio.sleep(delay)
                async with session_scope(maker) as s:
                    p = await s.get(Payment, payment_id)
                    if p is not None and p.status == PaymentStatus.PAID:
                        await botmod.notify_paid(bot, s, p, settings)
                        return

        async def on_paid(event: Event) -> None:
            if not isinstance(
                event, PaymentConfirmed
            ):  # subscribe() routes by type; this narrows for mypy only
                return
            task = asyncio.get_running_loop().create_task(notify_when_committed(event.payment_id))
            botmod.PENDING.add(task)
            task.add_done_callback(botmod.PENDING.discard)

        bus.subscribe(PaymentConfirmed, on_paid)

    async def loop() -> None:
        while True:
            try:
                await run_reminders(bot, maker, settings)
            except Exception:
                log.exception("expiry reminder run failed")
            await asyncio.sleep(CHECK_EVERY)

    tasks.append(asyncio.get_running_loop().create_task(loop(), name="payments-reminders"))
    return JobsHandle(tasks)
