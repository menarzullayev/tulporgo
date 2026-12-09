"""Characterization of tulporgo_core.infrastructure.billing as it behaves before D1c changes it.

These pin the current behaviour (prices, free period, subscription extension, payment confirmation). A later move or
split must keep every assertion here green; a change of behaviour is a separate, deliberate decision.
"""

from datetime import UTC, date, datetime, timedelta

import pytest
from core_factories import make_driver, make_user
from tulporgo_core.infrastructure import billing
from tulporgo_core.infrastructure.config import Settings
from tulporgo_core.infrastructure.db import utcnow
from tulporgo_core.infrastructure.events import InMemoryBus, PaymentConfirmed
from tulporgo_core.infrastructure.models import Payment
from tulporgo_core.shared.enums import PaymentStatus, Plan
from tulporgo_core.shared.errors import Conflict, Invalid

NOW = datetime(2026, 6, 1, 12, 0, tzinfo=UTC)


def test_plan_prices_and_limits_are_fixed():
    assert billing.PLANS[Plan.BASIC].price_uzs == 29_000
    assert billing.PLANS[Plan.PRO].price_uzs == 59_000
    assert billing.PLANS[Plan.BUSINESS].price_uzs == 99_000
    assert billing.PLANS[Plan.BASIC].max_groups == 0
    assert billing.PLANS[Plan.PRO].max_groups == 15
    assert billing.PLANS[Plan.BUSINESS].max_groups is None
    assert (billing.PLANS[Plan.BASIC].autopost, billing.PLANS[Plan.PRO].autopost) == (False, True)
    assert (billing.PLANS[Plan.PRO].priority, billing.PLANS[Plan.BUSINESS].priority) == (
        False,
        True,
    )


@pytest.mark.parametrize(
    ("months", "expected"), [(1, 29_000), (3, 87_000), (6, 174_000), (12, 348_000)]
)
def test_price_is_monthly_times_months_without_discount(months, expected):
    assert billing.price_of(Plan.BASIC, months) == expected


@pytest.mark.parametrize("months", [0, 2, 4, 13, -1])
def test_only_1_3_6_12_months_are_accepted(months):
    with pytest.raises(Invalid) as exc:
        billing.price_of(Plan.PRO, months)
    assert exc.value.code == "bad_months"


def test_stars_amount_uses_the_rate_and_is_at_least_one_star():
    settings = Settings()
    assert billing.stars_amount(165, settings) == 1
    assert billing.stars_amount(29_000, settings) == round(29_000 / settings.stars_rate_uzs)
    assert billing.stars_amount(1, settings) == 1


def test_free_period_is_inclusive_of_its_last_day():
    settings = Settings(free_period_until=date(2026, 6, 30))
    assert billing.in_free_period(settings, date(2026, 6, 30)) is True
    assert billing.in_free_period(settings, date(2026, 7, 1)) is False
    assert billing.in_free_period(Settings(free_period_until=None), date(2026, 6, 1)) is False


def test_during_the_free_period_everyone_gets_business(settings):
    free = Settings(free_period_until=date(2026, 12, 31))
    driver = DriverStub(plan=None, subscription_until=None)
    assert billing.effective_plan(driver, free, NOW) is billing.PLANS[Plan.BUSINESS]


def test_without_free_period_and_subscription_there_is_no_plan(settings):
    driver = DriverStub(plan=None, subscription_until=None)
    assert billing.effective_plan(driver, settings, NOW) is None
    assert billing.subscription_active(driver, settings, NOW) is False


def test_an_active_subscription_gives_its_plan_and_a_missing_plan_gives_basic(settings):
    active = DriverStub(plan="pro", subscription_until=NOW + timedelta(days=5))
    assert billing.effective_plan(active, settings, NOW) is billing.PLANS[Plan.PRO]
    no_plan = DriverStub(plan=None, subscription_until=NOW + timedelta(days=5))
    assert billing.effective_plan(no_plan, settings, NOW) is billing.PLANS[Plan.BASIC]


def test_an_expired_subscription_is_not_active(settings):
    expired = DriverStub(plan="pro", subscription_until=NOW - timedelta(seconds=1))
    assert billing.subscription_active(expired, settings, NOW) is False
    assert billing.effective_plan(expired, settings, NOW) is None


def test_extend_starts_from_now_when_expired_and_stacks_when_active():
    expired = DriverStub(plan=None, subscription_until=NOW - timedelta(days=3))
    assert billing.extend(expired, 30, NOW) == NOW + timedelta(days=30)
    active = DriverStub(plan=None, subscription_until=NOW + timedelta(days=10))
    assert billing.extend(active, 30, NOW) == NOW + timedelta(days=40)
    fresh = DriverStub(plan=None, subscription_until=None)
    assert billing.extend(fresh, 7, NOW) == NOW + timedelta(days=7)


async def test_mark_paid_sets_plan_extends_30_days_per_month_and_publishes(s, settings):
    user = await make_user(s)
    driver = await make_driver(s, settings)
    driver.subscription_until = None  # a new subscription: no trial left over from registration
    payment = await billing.create_payment(s, user, "p2p", Plan.PRO, months=3)
    bus = InMemoryBus()

    paid = await billing.mark_paid(s, payment, driver, bus=bus)

    assert paid.status == PaymentStatus.PAID
    assert paid.paid_at is not None
    assert driver.plan == Plan.PRO
    # a new subscription starts at the confirmation time: exactly 3 months = 90 days
    assert abs((driver.subscription_until - paid.paid_at) - timedelta(days=90)) < timedelta(
        seconds=5
    )
    assert [e.payment_id for e in bus.published if isinstance(e, PaymentConfirmed)] == [payment.id]


async def test_a_paid_three_month_plan_stacks_90_days_on_an_active_subscription(s, settings):
    user = await make_user(s)
    driver = await make_driver(s, settings)
    before = (utcnow() + timedelta(days=10)).replace(
        microsecond=0
    )  # whole seconds: what the database keeps
    driver.subscription_until = before
    payment = await billing.create_payment(s, user, "p2p", Plan.PRO, months=3)

    await billing.mark_paid(s, payment, driver)

    assert driver.subscription_until - before == timedelta(
        days=90
    )  # exact, on top of the remaining 10 days


async def test_a_second_confirmation_of_the_same_payment_changes_nothing(s, settings):
    user = await make_user(s)
    driver = await make_driver(s, settings)
    payment = await billing.create_payment(s, user, "p2p", Plan.BASIC, months=1)
    await billing.mark_paid(s, payment, driver)
    await s.flush()
    await s.refresh(driver)
    await s.refresh(payment)
    until = driver.subscription_until
    paid_at = payment.paid_at

    again = await billing.mark_paid(s, payment, driver)

    assert again is payment
    assert driver.subscription_until == until
    assert payment.paid_at == paid_at


async def test_a_cancelled_or_refunded_payment_cannot_be_confirmed(s, settings):
    user = await make_user(s)
    driver = await make_driver(s, settings)
    for status in (PaymentStatus.CANCELLED, PaymentStatus.REFUNDED):
        payment: Payment = await billing.create_payment(s, user, "p2p", Plan.BASIC)
        payment.status = status
        with pytest.raises(Conflict) as exc:
            await billing.mark_paid(s, payment, driver)
        assert exc.value.code == "payment_closed"


class DriverStub:
    """Only the fields the pure functions read; no database."""

    def __init__(self, plan, subscription_until):
        self.plan = plan
        self.subscription_until = subscription_until
