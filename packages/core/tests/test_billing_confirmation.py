"""Confirming payments: each payment counts once, and every payment of a driver counts.

The confirmation reads the payment and the driver fresh under row locks (see billing.lock_payment_then_driver), so
sessions that confirm concurrently see each other's committed work.
"""

from datetime import timedelta

from core_factories import make_driver, make_user
from tulporgo_core.infrastructure import billing
from tulporgo_core.infrastructure.db import Base, make_engine, make_sessionmaker, utcnow
from tulporgo_core.infrastructure.models import Driver, Payment
from tulporgo_core.shared.enums import Plan


async def test_a_payment_confirmed_from_two_sessions_is_counted_once(tmp_path, settings):
    engine = make_engine(f"sqlite+aiosqlite:///{tmp_path / 'confirm.db'}")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        maker = make_sessionmaker(engine)
        async with maker() as setup:
            user = await make_user(setup)
            driver = await make_driver(setup, settings)
            driver.subscription_until = None
            payment = await billing.create_payment(setup, user, "p2p", Plan.BASIC, months=1)
            payment_id, driver_id = payment.id, driver.id
            await setup.commit()

        async with maker() as first, maker() as second:
            p1 = await first.get(Payment, payment_id)
            p2 = await second.get(Payment, payment_id)
            await billing.mark_paid(first, p1, await first.get(Driver, driver_id))
            await first.commit()
            await billing.mark_paid(second, p2, await second.get(Driver, driver_id))
            await second.commit()

        async with maker() as check:
            final = await check.get(Driver, driver_id)
            assert abs((final.subscription_until - utcnow()) - timedelta(days=30)) < timedelta(
                minutes=1
            )
    finally:
        await engine.dispose()


async def test_two_payments_of_one_driver_both_count(tmp_path, settings):
    engine = make_engine(f"sqlite+aiosqlite:///{tmp_path / 'two.db'}")
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        maker = make_sessionmaker(engine)
        async with maker() as setup:
            user = await make_user(setup)
            driver = await make_driver(setup, settings)
            driver.subscription_until = None
            first_id = (await billing.create_payment(setup, user, "p2p", Plan.BASIC, months=1)).id
            second_id = (await billing.create_payment(setup, user, "p2p", Plan.BASIC, months=1)).id
            driver_id = driver.id
            await setup.commit()

        async with maker() as s1, maker() as s2:
            p1 = await s1.get(Payment, first_id)
            p2 = await s2.get(Payment, second_id)
            d2 = await s2.get(Driver, driver_id)  # loaded before the first confirmation commits
            await billing.mark_paid(s1, p1, await s1.get(Driver, driver_id))
            await s1.commit()
            await billing.mark_paid(s2, p2, d2)
            await s2.commit()

        async with maker() as check:
            final = await check.get(Driver, driver_id)
            assert abs((final.subscription_until - utcnow()) - timedelta(days=60)) < timedelta(
                minutes=1
            )
    finally:
        await engine.dispose()


async def test_unsaved_driver_changes_are_kept_when_the_payment_is_confirmed(s, settings):
    user = await make_user(s)
    driver = await make_driver(s, settings)
    before = (utcnow() + timedelta(days=10)).replace(
        microsecond=0
    )  # whole seconds: what the database keeps
    driver.subscription_until = before  # set in memory, not flushed yet
    payment = await billing.create_payment(s, user, "p2p", Plan.PRO, months=1)

    await billing.mark_paid(s, payment, driver)

    assert driver.subscription_until - before == timedelta(days=30)
