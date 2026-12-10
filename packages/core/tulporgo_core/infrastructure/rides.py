"""Passenger request → driver offers → (counter) → accept → trip (decisions 6, 7, 13)."""

import secrets
from collections.abc import Collection, Sequence
from datetime import datetime
from typing import Literal, overload

from sqlalchemy import or_, select, update
from sqlalchemy.engine import Row, ScalarResult
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from tulporgo_core.domain import rides as domain
from tulporgo_core.infrastructure import billing, pricing
from tulporgo_core.infrastructure.config import Settings
from tulporgo_core.infrastructure.db import rowcount, utcnow
from tulporgo_core.infrastructure.events import (
    EventBus,
    OfferAccepted,
    OfferCountered,
    OfferCreated,
    RequestClosed,
    RequestCreated,
    TripCompleted,
)
from tulporgo_core.infrastructure.models import Driver, Offer, RideRequest, Trip, User
from tulporgo_core.shared.enums import (
    DriverStatus,
    OfferStatus,
    RequestSource,
    RequestStatus,
    TripStatus,
)
from tulporgo_core.shared.errors import Conflict, Forbidden, Invalid, NotFound


async def create_request(
    s: AsyncSession,
    passenger: User,
    settings: Settings,
    *,
    from_text: str,
    to_text: str,
    from_place_id: int | None = None,
    to_place_id: int | None = None,
    depart_at: datetime | None = None,
    seats: int = 1,
    note: str | None = None,
    source: str = RequestSource.BUTTONS,
    bus: EventBus | None = None,
) -> RideRequest:
    now = utcnow()
    domain.check_request_fields(
        blocked=passenger.is_blocked,
        seats=seats,
        from_text=from_text,
        to_text=to_text,
        from_place_id=from_place_id,
        to_place_id=to_place_id,
        depart_at=depart_at,
        now=now,
    )
    open_count = len(
        (
            await s.execute(
                select(RideRequest.id).where(
                    RideRequest.passenger_id == passenger.id,
                    RideRequest.status == RequestStatus.OPEN,
                )
            )
        ).all()
    )
    domain.check_open_requests(open_count)
    r = RideRequest(
        passenger_id=passenger.id,
        from_text=from_text.strip()[:128],
        to_text=to_text.strip()[:128],
        from_place_id=from_place_id,
        to_place_id=to_place_id,
        depart_at=depart_at,
        seats=seats,
        women_only=passenger.is_woman,
        note=(note or "").strip()[:256] or None,
        source=source,
        expires_at=domain.request_expires_at(now, depart_at, settings.request_ttl_minutes),
    )
    r.price_hint = await pricing.price_hint(s, from_place_id, to_place_id)
    s.add(r)
    await s.flush()
    if bus:
        await bus.publish(RequestCreated(r.id))
    return r


async def get_request(s: AsyncSession, request_id: int) -> RideRequest:
    r = await s.get(RideRequest, request_id)
    if r is None:
        raise NotFound("request_not_found")
    return r


async def cancel_request(
    s: AsyncSession, passenger: User, r: RideRequest, bus: EventBus | None = None
) -> RideRequest:
    if r.passenger_id != passenger.id:
        raise Forbidden("not_your_request")
    if r.status != RequestStatus.OPEN:
        raise Conflict("request_not_open")
    r.status = RequestStatus.CANCELLED
    await _close_offers(s, r.id)
    if bus:
        await bus.publish(RequestClosed(r.id, r.status))
    return r


async def expire_requests(
    s: AsyncSession, now: datetime | None = None, bus: EventBus | None = None
) -> list[int]:
    now = now or utcnow()
    ids = [
        i
        for (i,) in (
            await s.execute(
                select(RideRequest.id).where(
                    RideRequest.status == RequestStatus.OPEN, RideRequest.expires_at < now
                )
            )
        ).all()
    ]
    if ids:
        await s.execute(
            update(RideRequest).where(RideRequest.id.in_(ids)).values(status=RequestStatus.EXPIRED)
        )
        await s.execute(
            update(Offer)
            .where(
                Offer.request_id.in_(ids),
                Offer.status.in_([OfferStatus.SENT, OfferStatus.COUNTERED]),
            )
            .values(status=OfferStatus.EXPIRED)
        )
        if bus:
            for i in ids:
                await bus.publish(RequestClosed(i, RequestStatus.EXPIRED))
    return ids


async def matching_drivers(
    s: AsyncSession, r: RideRequest, settings: Settings, limit: int = 200
) -> list[Driver]:
    """Active, subscribed, unblocked drivers with enough seats; home-area drivers first, then by rating."""
    rows = (
        (
            await s.execute(
                select(Driver)
                .join(User, User.id == Driver.user_id)
                .where(
                    Driver.status == DriverStatus.ACTIVE,
                    User.is_blocked.is_(False),
                    Driver.seats >= r.seats,
                    Driver.user_id != r.passenger_id,
                )
            )
        )
        .scalars()
        .all()
    )
    now = utcnow()
    rows = [d for d in rows if billing.subscription_active(d, settings, now)]
    home = {r.from_place_id, r.to_place_id} - {None}
    rows.sort(key=lambda d: (d.home_place_id not in home, -(d.rating or 0), d.id))
    return rows[:limit]


async def send_offer(
    s: AsyncSession,
    driver: Driver,
    r: RideRequest,
    settings: Settings,
    price: int,
    message: str | None = None,
    bus: EventBus | None = None,
) -> Offer:
    if driver.status != DriverStatus.ACTIVE:
        raise Forbidden("driver_not_active")
    if not billing.subscription_active(driver, settings):
        raise Forbidden("subscription_required")
    if r.status != RequestStatus.OPEN:
        raise Conflict("request_not_open")
    if r.passenger_id == driver.user_id:
        raise Invalid("own_request")
    domain.check_offer_price(price)
    if driver.seats < r.seats:
        raise Invalid("not_enough_seats")
    o = (
        await s.execute(select(Offer).where(Offer.request_id == r.id, Offer.driver_id == driver.id))
    ).scalar_one_or_none()
    if o and domain.offer_is_closed(o.status):
        raise Conflict("offer_closed")
    if o is None:
        o = Offer(request_id=r.id, driver_id=driver.id, price=price)
        s.add(o)
    o.price, o.counter_price, o.status, o.message = (
        price,
        None,
        OfferStatus.SENT,
        (message or "")[:256] or None,
    )
    await s.flush()
    if bus:
        await bus.publish(OfferCreated(o.id, r.id))
    return o


async def counter_offer(
    s: AsyncSession, passenger: User, o: Offer, counter_price: int, bus: EventBus | None = None
) -> Offer:
    r = await get_request(s, o.request_id)
    if r.passenger_id != passenger.id:
        raise Forbidden("not_your_request")
    if r.status != RequestStatus.OPEN or o.status != OfferStatus.SENT:
        raise Conflict("offer_not_open")
    domain.check_counter(o.price, counter_price)
    o.counter_price, o.status = counter_price, OfferStatus.COUNTERED
    if bus:
        await bus.publish(OfferCountered(o.id, counter_price))
    return o


@overload
async def respond_counter(
    s: AsyncSession, driver: Driver, o: Offer, accept: Literal[False], bus: EventBus | None = None
) -> Offer: ...
@overload
async def respond_counter(
    s: AsyncSession, driver: Driver, o: Offer, accept: Literal[True], bus: EventBus | None = None
) -> Trip: ...
@overload
async def respond_counter(
    s: AsyncSession, driver: Driver, o: Offer, accept: bool, bus: EventBus | None = None
) -> Offer | Trip: ...
async def respond_counter(
    s: AsyncSession, driver: Driver, o: Offer, accept: bool, bus: EventBus | None = None
) -> Offer | Trip:
    """Driver agrees to the passenger's price → trip at that price; or declines → offer back at the driver's price."""
    if o.driver_id != driver.id:
        raise Forbidden("not_your_offer")
    if o.status != OfferStatus.COUNTERED:
        raise Conflict("no_counter")
    if not accept:
        o.status, o.counter_price = OfferStatus.SENT, None
        return o
    if o.counter_price is None:
        raise Conflict("no_counter")
    return await _make_trip(s, o, o.counter_price, bus)


async def accept_offer(
    s: AsyncSession, passenger: User, o: Offer, bus: EventBus | None = None
) -> Trip:
    r = await get_request(s, o.request_id)
    if r.passenger_id != passenger.id:
        raise Forbidden("not_your_request")
    if o.status not in (OfferStatus.SENT, OfferStatus.COUNTERED):
        raise Conflict("offer_not_open")
    return await _make_trip(s, o, o.price, bus)


async def _make_trip(s: AsyncSession, o: Offer, price: int, bus: EventBus | None) -> Trip:
    r = await get_request(s, o.request_id)
    # atomic OPEN → MATCHED: of two concurrent acceptances only one updates the row (works on every backend)
    res = await s.execute(
        update(RideRequest)
        .where(RideRequest.id == r.id, RideRequest.status == RequestStatus.OPEN)
        .values(status=RequestStatus.MATCHED)
        .execution_options(synchronize_session="fetch")
    )
    if rowcount(res) != 1:
        raise Conflict("request_not_open")
    t = Trip(
        request_id=r.id,
        offer_id=o.id,
        driver_id=o.driver_id,
        passenger_id=r.passenger_id,
        price=price,
        share_token=secrets.token_urlsafe(12),
    )
    o.status, o.price = OfferStatus.ACCEPTED, price
    s.add(t)
    try:
        await s.flush()  # unique(offer_id): one trip per offer
    except IntegrityError as e:
        raise Conflict("already_matched") from e
    await s.execute(
        update(Offer)
        .where(
            Offer.request_id == r.id,
            Offer.id != o.id,
            Offer.status.in_([OfferStatus.SENT, OfferStatus.COUNTERED]),
        )
        .values(status=OfferStatus.DECLINED)
    )
    if bus:
        await bus.publish(OfferAccepted(o.id, t.id))
    return t


async def withdraw_offer(s: AsyncSession, driver: Driver, o: Offer) -> Offer:
    if o.driver_id != driver.id:
        raise Forbidden("not_your_offer")
    if o.status not in (OfferStatus.SENT, OfferStatus.COUNTERED):
        raise Conflict("offer_not_open")
    o.status = OfferStatus.WITHDRAWN
    return o


async def _trip_actor(s: AsyncSession, t: Trip, user: User) -> str:
    if t.passenger_id == user.id:
        return "passenger"
    d = await s.get(Driver, t.driver_id)
    if d and d.user_id == user.id:
        return "driver"
    raise Forbidden("not_your_trip")


async def start_trip(s: AsyncSession, user: User, t: Trip) -> Trip:
    if await _trip_actor(s, t, user) != "driver":
        raise Forbidden("driver_only")
    if t.status != TripStatus.CONFIRMED:
        raise Conflict("trip_not_confirmed")
    t.status, t.started_at = TripStatus.STARTED, utcnow()
    return t


async def complete_trip(s: AsyncSession, user: User, t: Trip, bus: EventBus | None = None) -> Trip:
    await _trip_actor(s, t, user)
    if t.status not in (TripStatus.CONFIRMED, TripStatus.STARTED):
        raise Conflict("trip_not_active")
    t.status, t.completed_at = TripStatus.COMPLETED, utcnow()
    r = await get_request(s, t.request_id)
    r.status = RequestStatus.COMPLETED
    if bus:
        await bus.publish(TripCompleted(t.id))
    return t


async def cancel_trip(s: AsyncSession, user: User, t: Trip, bus: EventBus | None = None) -> Trip:
    """Driver cancels before start → the request reopens for other drivers; passenger cancels → request closed."""
    actor = await _trip_actor(s, t, user)
    if t.status != TripStatus.CONFIRMED:
        raise Conflict("trip_not_cancellable")
    t.status, t.cancelled_by_id = TripStatus.CANCELLED, user.id
    r = await get_request(s, t.request_id)
    o = await s.get(Offer, t.offer_id)
    if o is not None:
        o.status = OfferStatus.WITHDRAWN
    if domain.cancel_reopens_request(
        by_driver=actor == "driver", expires_at=r.expires_at, now=utcnow()
    ):
        r.status = RequestStatus.OPEN  # other drivers can offer again; the cancelled trip stays
        if bus:  # as history (complaints, driver reliability)
            await bus.publish(RequestCreated(r.id))
    else:
        r.status = RequestStatus.CANCELLED
        await _close_offers(s, r.id)
        if bus:
            await bus.publish(RequestClosed(r.id, r.status))
    return t


async def trip_by_share_token(s: AsyncSession, token: str) -> Trip:
    t = (await s.execute(select(Trip).where(Trip.share_token == token))).scalar_one_or_none()
    if t is None:
        raise NotFound("trip_not_found")
    return t


async def _close_offers(s: AsyncSession, request_id: int) -> None:
    await s.execute(
        update(Offer)
        .where(
            Offer.request_id == request_id,
            or_(Offer.status == OfferStatus.SENT, Offer.status == OfferStatus.COUNTERED),
        )
        .values(status=OfferStatus.DECLINED)
    )


async def get_offer(s: AsyncSession, offer_id: int) -> Offer | None:
    return await s.get(Offer, offer_id)


async def get_trip(s: AsyncSession, trip_id: int) -> Trip | None:
    return await s.get(Trip, trip_id)


async def open_requests_of_passenger(
    s: AsyncSession, passenger_id: int, limit: int
) -> list[RideRequest]:
    return list(
        (
            await s.execute(
                select(RideRequest)
                .where(
                    RideRequest.passenger_id == passenger_id,
                    RideRequest.status == RequestStatus.OPEN,
                )
                .order_by(RideRequest.id.desc())
                .limit(limit)
            )
        ).scalars()
    )


async def trips_of_passenger(
    s: AsyncSession, passenger_id: int, limit: int
) -> Sequence[Row[Trip, RideRequest]]:
    return (
        await s.execute(
            select(Trip, RideRequest)
            .join(RideRequest, RideRequest.id == Trip.request_id)
            .where(Trip.passenger_id == passenger_id)
            .order_by(Trip.id.desc())
            .limit(limit)
        )
    ).all()


async def offers_of_driver(
    s: AsyncSession, driver_id: int, statuses: Collection[OfferStatus], limit: int
) -> Sequence[Row[Offer, RideRequest]]:
    return (
        await s.execute(
            select(Offer, RideRequest)
            .join(RideRequest, RideRequest.id == Offer.request_id)
            .where(Offer.driver_id == driver_id, Offer.status.in_(statuses))
            .order_by(Offer.id.desc())
            .limit(limit)
        )
    ).all()


async def trips_of_driver(
    s: AsyncSession, driver_id: int, limit: int
) -> Sequence[Row[Trip, RideRequest]]:
    return (
        await s.execute(
            select(Trip, RideRequest)
            .join(RideRequest, RideRequest.id == Trip.request_id)
            .where(Trip.driver_id == driver_id)
            .order_by(Trip.id.desc())
            .limit(limit)
        )
    ).all()


async def closed_offer_driver_ids(
    s: AsyncSession, request_id: int, statuses: Collection[OfferStatus]
) -> ScalarResult[int]:
    return (
        await s.execute(
            select(Offer.driver_id).where(
                Offer.request_id == request_id, Offer.status.in_(statuses)
            )
        )
    ).scalars()


async def declined_offers_after(
    s: AsyncSession, request_id: int, except_offer_id: int, status: OfferStatus, since: datetime
) -> ScalarResult[Offer]:
    return (
        await s.execute(
            select(Offer).where(
                Offer.request_id == request_id,
                Offer.id != except_offer_id,
                Offer.status == status,
                Offer.updated_at >= since,
            )
        )
    ).scalars()


async def find_request(s: AsyncSession, request_id: int) -> RideRequest | None:
    return await s.get(RideRequest, request_id)
