"""Characterization of the database paths that the handlers and the notifier reach, before their queries move.

Each test pins what the bot does today on a stale or unknown id: nothing is sent and nothing changes.
They protect the move of the queries into tulporgo_core.infrastructure; they do not decide business rules.
"""

from bot_harness import new_request, offer_by_ui
from sqlalchemy import func, select, update
from tulporgo_core.infrastructure.events import (
    DriverVerified,
    OfferAccepted,
    OfferCountered,
    OfferCreated,
    RequestCreated,
    TripCompleted,
)
from tulporgo_core.infrastructure.models import Offer, RideRequest, Trip, User
from tulporgo_core.shared.enums import OfferStatus, RequestStatus, TripStatus

PHONE = "+998901234567"


async def offer_setup(env):
    await env.user(1, name="Pas", username="pas", phone=PHONE)
    await env.driver(2, name="Drv", username="drv")
    rid = await new_request(env, 1)
    oid = await offer_by_ui(env, 2, rid, "40000")
    return rid, oid


def sent_to_anyone(env) -> bool:
    return any(env.sent(uid) for uid in (1, 2, 50))


# ---------- admin: unknown ids ----------


async def test_admin_document_for_unknown_driver_sends_nothing(env):
    await env.user(50, admin=True)
    await env.press(50, "ad:dl:999999")
    assert env.sent(50, ("SendDocument",)) == []


async def test_admin_block_of_unknown_user_changes_nothing(env):
    await env.user(50, admin=True)
    await env.user(1, name="Pas")
    before = await env.db(
        lambda s: s.scalar(select(func.count()).select_from(User).where(User.is_blocked))
    )
    await env.press(50, "ad:bu:999999")
    after = await env.db(
        lambda s: s.scalar(select(func.count()).select_from(User).where(User.is_blocked))
    )
    assert before == after == 0


# ---------- notifier: stale events do nothing ----------


async def test_request_closed_before_event_sends_no_offers_to_drivers(env):
    await env.user(1, name="Pas", phone=PHONE)
    await env.driver(2, name="Drv", username="drv")
    rid = await new_request(env, 1)
    sent_before = len(env.sent(2))
    await env.db(
        lambda s: s.execute(
            update(RideRequest).where(RideRequest.id == rid).values(status=RequestStatus.CANCELLED)
        )
    )
    await env.bus.publish(RequestCreated(rid))
    assert len(env.sent(2)) == sent_before


async def test_offer_created_for_offer_that_is_no_longer_sent_shows_nothing(env):
    rid, oid = await offer_setup(env)
    await env.db(
        lambda s: s.execute(
            update(Offer).where(Offer.id == oid).values(status=OfferStatus.DECLINED)
        )
    )
    sent_before = len(env.sent(1))
    await env.bus.publish(OfferCreated(oid, rid))
    assert len(env.sent(1)) == sent_before


async def test_counter_event_for_offer_not_countered_shows_nothing(env):
    rid, oid = await offer_setup(env)
    sent_before = len(env.sent(1))
    await env.bus.publish(OfferCountered(oid, 45000))  # the offer is still SENT in the database
    assert len(env.sent(1)) == sent_before


async def test_counter_event_without_counter_price_shows_nothing(env):
    rid, oid = await offer_setup(env)
    await env.db(
        lambda s: s.execute(
            update(Offer)
            .where(Offer.id == oid)
            .values(status=OfferStatus.COUNTERED, counter_price=None)
        )
    )
    sent_before = len(env.sent(1))
    await env.bus.publish(OfferCountered(oid, 45000))
    assert len(env.sent(1)) == sent_before


async def test_accepted_event_for_unknown_trip_shows_nothing(env):
    rid, oid = await offer_setup(env)
    sent_before = (len(env.sent(1)), len(env.sent(2)))
    await env.bus.publish(OfferAccepted(oid, 999999))
    assert (len(env.sent(1)), len(env.sent(2))) == sent_before


async def test_completed_event_for_trip_not_completed_shows_nothing(env):
    rid, oid = await offer_setup(env)
    await env.press(1, f"oa:{oid}")
    trip = await env.db(lambda s: s.scalar(select(Trip)))
    assert trip.status != TripStatus.COMPLETED
    sent_before = (len(env.sent(1)), len(env.sent(2)))
    await env.bus.publish(TripCompleted(trip.id))
    assert (len(env.sent(1)), len(env.sent(2))) == sent_before


async def test_verified_event_for_unknown_driver_sends_nothing(env):
    await env.user(1, name="Pas")
    await env.bus.publish(DriverVerified(999999))
    assert not sent_to_anyone(env)
