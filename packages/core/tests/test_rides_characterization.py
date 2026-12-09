"""Characterization of tulporgo_core.infrastructure.rides as it behaves before the D1c split.

Each test pins one transition or one refusal (error code) of the request, offer and trip state machine, plus the
expiry and cancellation rules. A move or split must keep every assertion green; a change is a separate decision.
"""

from datetime import timedelta

import pytest
from core_factories import make_driver, make_user
from sqlalchemy import select
from tulporgo_core.domain.rides import MAX_OPEN_REQUESTS, MAX_PRICE
from tulporgo_core.infrastructure import rides
from tulporgo_core.infrastructure.db import utcnow
from tulporgo_core.infrastructure.events import InMemoryBus, RequestCreated
from tulporgo_core.infrastructure.models import Trip
from tulporgo_core.shared.enums import DriverStatus, OfferStatus, RequestStatus, TripStatus
from tulporgo_core.shared.errors import Conflict, Forbidden, Invalid, NotFound


async def _request(s, settings, places, passenger=None, **kw):
    p = passenger or await make_user(s)
    a, b, _ = places
    args = {
        "from_text": "Qo'shrabot",
        "to_text": "Samarqand",
        "from_place_id": a.id,
        "to_place_id": b.id,
    }
    args.update(kw)
    r = await rides.create_request(s, p, settings, **args)
    return p, r


# --- request creation -------------------------------------------------------------------------------------------


async def test_a_blocked_passenger_cannot_create_a_request(s, settings):
    p = await make_user(s, is_blocked=True)
    with pytest.raises(Forbidden) as exc:
        await rides.create_request(s, p, settings, from_text="A", to_text="B")
    assert exc.value.code == "blocked"


@pytest.mark.parametrize("seats", [0, 9, -1])
async def test_seats_must_be_between_1_and_8(s, settings, seats):
    p = await make_user(s)
    with pytest.raises(Invalid) as exc:
        await rides.create_request(s, p, settings, from_text="A", to_text="B", seats=seats)
    assert exc.value.code == "bad_seats"


async def test_blank_route_text_is_refused(s, settings):
    p = await make_user(s)
    with pytest.raises(Invalid) as exc:
        await rides.create_request(s, p, settings, from_text="   ", to_text="B")
    assert exc.value.code == "route_required"


async def test_same_place_for_from_and_to_is_refused(s, settings, places):
    a, _, _ = places
    p = await make_user(s)
    with pytest.raises(Invalid) as exc:
        await rides.create_request(
            s, p, settings, from_text="A", to_text="A", from_place_id=a.id, to_place_id=a.id
        )
    assert exc.value.code == "same_place"


async def test_a_departure_more_than_10_minutes_ago_is_refused(s, settings):
    p = await make_user(s)
    with pytest.raises(Invalid) as exc:
        await rides.create_request(
            s, p, settings, from_text="A", to_text="B", depart_at=utcnow() - timedelta(minutes=11)
        )
    assert exc.value.code == "depart_in_past"


async def test_a_departure_up_to_10_minutes_ago_is_accepted(s, settings):
    p = await make_user(s)
    r = await rides.create_request(
        s, p, settings, from_text="A", to_text="B", depart_at=utcnow() - timedelta(minutes=9)
    )
    assert r.status == RequestStatus.OPEN


async def test_a_passenger_has_at_most_three_open_requests(s, settings):
    p = await make_user(s)
    for _ in range(MAX_OPEN_REQUESTS):
        await rides.create_request(s, p, settings, from_text="A", to_text="B")
    with pytest.raises(Conflict) as exc:
        await rides.create_request(s, p, settings, from_text="A", to_text="B")
    assert exc.value.code == "too_many_open_requests"


async def test_women_only_follows_the_passenger_and_text_is_truncated(s, settings):
    p = await make_user(s, is_woman=True)
    r = await rides.create_request(
        s, p, settings, from_text="x" * 200, to_text="y" * 200, note="n" * 300
    )
    assert r.women_only is True
    assert len(r.from_text) == 128 and len(r.to_text) == 128
    assert len(r.note) == 256


async def test_expiry_is_now_or_departure_plus_the_request_ttl(s, settings):
    p = await make_user(s)
    before = utcnow()
    r = await rides.create_request(s, p, settings, from_text="A", to_text="B")
    assert r.expires_at >= before + timedelta(minutes=settings.request_ttl_minutes)
    later = utcnow() + timedelta(hours=5)
    r2 = await rides.create_request(s, p, settings, from_text="A", to_text="B", depart_at=later)
    assert r2.expires_at == later + timedelta(minutes=settings.request_ttl_minutes)


# --- request cancellation and expiry ----------------------------------------------------------------------------


async def test_only_the_passenger_can_cancel_and_only_an_open_request(s, settings, places):
    p, r = await _request(s, settings, places)
    stranger = await make_user(s)
    with pytest.raises(Forbidden) as exc:
        await rides.cancel_request(s, stranger, r)
    assert exc.value.code == "not_your_request"
    await rides.cancel_request(s, p, r)
    with pytest.raises(Conflict) as exc:
        await rides.cancel_request(s, p, r)
    assert exc.value.code == "request_not_open"


async def test_cancelling_a_request_declines_its_open_offers(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    await rides.cancel_request(s, p, r)
    assert r.status == RequestStatus.CANCELLED
    assert o.status == OfferStatus.DECLINED


async def test_expiry_marks_only_past_open_requests_and_their_offers(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    r.expires_at = utcnow() - timedelta(seconds=1)
    _, fresh = await _request(s, settings, places)
    ids = await rides.expire_requests(s)
    assert ids == [r.id]
    assert r.status == RequestStatus.EXPIRED
    assert o.status == OfferStatus.EXPIRED
    assert fresh.status == RequestStatus.OPEN


# --- offers -----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "status", [DriverStatus.PENDING, DriverStatus.SUSPENDED, DriverStatus.BLOCKED]
)
async def test_only_an_active_driver_can_send_an_offer(s, settings, places, status):
    _, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    d.status = status
    with pytest.raises(Forbidden) as exc:
        await rides.send_offer(s, d, r, settings, 40_000)
    assert exc.value.code == "driver_not_active"


async def test_an_offer_price_must_be_between_1000_and_the_maximum(s, settings, places):
    _, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    for bad in (999, MAX_PRICE + 1):
        with pytest.raises(Invalid) as exc:
            await rides.send_offer(s, d, r, settings, bad)
        assert exc.value.code == "bad_price"
    o = await rides.send_offer(s, d, r, settings, MAX_PRICE)
    assert o.price == MAX_PRICE


async def test_a_driver_cannot_offer_on_their_own_request(s, settings, places):
    d = await make_driver(s, settings)
    _, r = await _request(s, settings, places, passenger=d.user)
    with pytest.raises(Invalid) as exc:
        await rides.send_offer(s, d, r, settings, 40_000)
    assert exc.value.code == "own_request"


async def test_a_driver_with_too_few_seats_cannot_offer(s, settings, places):
    _, r = await _request(s, settings, places, seats=3)
    d = await make_driver(s, settings)
    d.seats = 2
    with pytest.raises(Invalid) as exc:
        await rides.send_offer(s, d, r, settings, 40_000)
    assert exc.value.code == "not_enough_seats"


async def test_a_resent_offer_replaces_the_price_and_clears_the_counter(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    await rides.counter_offer(s, p, o, 35_000)
    again = await rides.send_offer(s, d, r, settings, 45_000, message="hi")
    assert again is o
    assert (o.price, o.counter_price, o.status, o.message) == (45_000, None, OfferStatus.SENT, "hi")


@pytest.mark.parametrize(
    "closed",
    [OfferStatus.ACCEPTED, OfferStatus.WITHDRAWN, OfferStatus.DECLINED, OfferStatus.EXPIRED],
)
async def test_a_closed_offer_cannot_be_sent_again(s, settings, places, closed):
    _, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    o.status = closed
    with pytest.raises(Conflict) as exc:
        await rides.send_offer(s, d, r, settings, 40_000)
    assert exc.value.code == "offer_closed"


# --- counter-offers ---------------------------------------------------------------------------------------------


async def test_a_counter_must_be_lower_than_the_offer_and_at_least_1000(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    for bad in (40_000, 40_001, 999):
        with pytest.raises(Invalid) as exc:
            await rides.counter_offer(s, p, o, bad)
        assert exc.value.code == "counter_must_be_lower"
    await rides.counter_offer(s, p, o, 1_000)
    assert o.counter_price == 1_000 and o.status == OfferStatus.COUNTERED


async def test_only_one_counter_per_open_offer(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    await rides.counter_offer(s, p, o, 35_000)
    with pytest.raises(Conflict) as exc:
        await rides.counter_offer(s, p, o, 30_000)
    assert exc.value.code == "offer_not_open"


async def test_only_the_passenger_can_counter(s, settings, places):
    _, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    with pytest.raises(Forbidden) as exc:
        await rides.counter_offer(s, await make_user(s), o, 35_000)
    assert exc.value.code == "not_your_request"


async def test_declining_a_counter_returns_the_offer_at_the_drivers_price(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    await rides.counter_offer(s, p, o, 35_000)
    back = await rides.respond_counter(s, d, o, accept=False)
    assert back is o
    assert (o.status, o.counter_price, o.price) == (OfferStatus.SENT, None, 40_000)


async def test_only_the_offer_driver_answers_a_counter_and_only_a_countered_offer(
    s, settings, places
):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    other = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    with pytest.raises(Conflict) as exc:
        await rides.respond_counter(s, d, o, accept=True)
    assert exc.value.code == "no_counter"
    await rides.counter_offer(s, p, o, 35_000)
    with pytest.raises(Forbidden) as exc:
        await rides.respond_counter(s, other, o, accept=True)
    assert exc.value.code == "not_your_offer"


async def test_accepting_a_counter_makes_a_trip_at_the_counter_price(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    await rides.counter_offer(s, p, o, 35_000)
    t = await rides.respond_counter(s, d, o, accept=True)
    assert isinstance(t, Trip) and t.price == 35_000
    assert t.status == TripStatus.CONFIRMED and r.status == RequestStatus.MATCHED


# --- acceptance and trip lifecycle ------------------------------------------------------------------------------


async def test_accepting_an_offer_makes_a_trip_at_the_offer_price_and_declines_the_rest(
    s, settings, places
):
    p, r = await _request(s, settings, places)
    d1 = await make_driver(s, settings)
    d2 = await make_driver(s, settings)
    o1 = await rides.send_offer(s, d1, r, settings, 40_000)
    o2 = await rides.send_offer(s, d2, r, settings, 42_000)
    t = await rides.accept_offer(s, p, o1)
    assert t.price == 40_000 and t.driver_id == d1.id and t.passenger_id == p.id
    assert o1.status == OfferStatus.ACCEPTED
    assert o2.status == OfferStatus.DECLINED
    assert r.status == RequestStatus.MATCHED


async def test_a_second_acceptance_of_a_matched_request_is_refused(s, settings, places):
    p, r = await _request(s, settings, places)
    d1 = await make_driver(s, settings)
    d2 = await make_driver(s, settings)
    o1 = await rides.send_offer(s, d1, r, settings, 40_000)
    o2 = await rides.send_offer(s, d2, r, settings, 42_000)
    await rides.accept_offer(s, p, o1)
    with pytest.raises(Conflict) as exc:
        await rides.accept_offer(s, p, o2)
    assert exc.value.code == "offer_not_open"  # o2 was declined by the first acceptance
    assert len((await s.execute(select(Trip))).scalars().all()) == 1


async def test_only_the_driver_starts_and_only_a_confirmed_trip(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    t = await rides.accept_offer(s, p, o)
    with pytest.raises(Forbidden) as exc:
        await rides.start_trip(s, p, t)
    assert exc.value.code == "driver_only"
    await rides.start_trip(s, d.user, t)
    assert t.status == TripStatus.STARTED and t.started_at is not None
    with pytest.raises(Conflict) as exc:
        await rides.start_trip(s, d.user, t)
    assert exc.value.code == "trip_not_confirmed"


async def test_completing_a_trip_completes_its_request(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    t = await rides.accept_offer(s, p, o)
    await rides.complete_trip(s, d.user, t)
    assert t.status == TripStatus.COMPLETED and t.completed_at is not None
    assert r.status == RequestStatus.COMPLETED


async def test_a_cancelled_trip_cannot_be_completed(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    t = await rides.accept_offer(s, p, o)
    await rides.cancel_trip(s, p, t)
    with pytest.raises(Conflict) as exc:
        await rides.complete_trip(s, d.user, t)
    assert exc.value.code == "trip_not_active"


async def test_a_driver_cancelling_before_start_reopens_an_unexpired_request(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    t = await rides.accept_offer(s, p, o)
    bus = InMemoryBus()
    await rides.cancel_trip(s, d.user, t, bus=bus)
    assert t.status == TripStatus.CANCELLED and t.cancelled_by_id == d.user_id
    assert o.status == OfferStatus.WITHDRAWN
    assert r.status == RequestStatus.OPEN
    assert any(isinstance(e, RequestCreated) and e.request_id == r.id for e in bus.published)


async def test_a_driver_cancelling_after_the_request_expired_closes_it(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    t = await rides.accept_offer(s, p, o)
    r.expires_at = utcnow() - timedelta(seconds=1)
    await rides.cancel_trip(s, d.user, t)
    assert r.status == RequestStatus.CANCELLED


async def test_a_passenger_cancelling_closes_the_request(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    t = await rides.accept_offer(s, p, o)
    await rides.cancel_trip(s, p, t)
    assert r.status == RequestStatus.CANCELLED


async def test_a_started_trip_cannot_be_cancelled(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    t = await rides.accept_offer(s, p, o)
    await rides.start_trip(s, d.user, t)
    with pytest.raises(Conflict) as exc:
        await rides.cancel_trip(s, p, t)
    assert exc.value.code == "trip_not_cancellable"


async def test_a_stranger_has_no_part_in_a_trip(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    t = await rides.accept_offer(s, p, o)
    with pytest.raises(Forbidden) as exc:
        await rides.complete_trip(s, await make_user(s), t)
    assert exc.value.code == "not_your_trip"


async def test_an_unknown_share_token_is_not_found(s, settings, places):
    p, r = await _request(s, settings, places)
    d = await make_driver(s, settings)
    o = await rides.send_offer(s, d, r, settings, 40_000)
    t = await rides.accept_offer(s, p, o)
    assert (await rides.trip_by_share_token(s, t.share_token)) is t
    with pytest.raises(NotFound) as exc:
        await rides.trip_by_share_token(s, "no-such-token")
    assert exc.value.code == "trip_not_found"
