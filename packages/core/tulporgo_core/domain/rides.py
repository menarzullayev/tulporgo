"""Pure ride rules (decisions 6, 7, 13): no database, no settings and no clock reads; the caller passes every value in.

Each function raises the same error code, in the same order of checks, as the code it was taken from.
"""

from datetime import datetime, timedelta

from tulporgo_core.shared.enums import OfferStatus
from tulporgo_core.shared.errors import Conflict, Forbidden, Invalid

MAX_OPEN_REQUESTS = 3
MAX_PRICE = 5_000_000
MIN_PRICE = 1_000


def check_request_fields(
    *,
    blocked: bool,
    seats: int,
    from_text: str,
    to_text: str,
    from_place_id: int | None,
    to_place_id: int | None,
    depart_at: datetime | None,
    now: datetime,
) -> None:
    if blocked:
        raise Forbidden("blocked")
    if not (1 <= seats <= 8):
        raise Invalid("bad_seats")
    if not from_text.strip() or not to_text.strip():
        raise Invalid("route_required")
    if from_place_id and from_place_id == to_place_id:
        raise Invalid("same_place")
    if depart_at and depart_at < now - timedelta(minutes=10):
        raise Invalid("depart_in_past")


def check_open_requests(open_count: int) -> None:
    if open_count >= MAX_OPEN_REQUESTS:
        raise Conflict("too_many_open_requests")


def request_expires_at(now: datetime, depart_at: datetime | None, ttl_minutes: int) -> datetime:
    return max(now, depart_at or now) + timedelta(minutes=ttl_minutes)


def check_offer_price(price: int) -> None:
    if not (MIN_PRICE <= price <= MAX_PRICE):
        raise Invalid("bad_price")


def check_counter(offer_price: int, counter_price: int) -> None:
    """The passenger's counter must be at least the minimum and strictly lower than the driver's price."""
    if not (MIN_PRICE <= counter_price < offer_price):
        raise Invalid("counter_must_be_lower")


def offer_is_closed(
    status: str,
) -> bool:  # the model's status column is a str; StrEnum members compare equal
    return status in (
        OfferStatus.ACCEPTED,
        OfferStatus.WITHDRAWN,
        OfferStatus.DECLINED,
        OfferStatus.EXPIRED,
    )


def cancel_reopens_request(*, by_driver: bool, expires_at: datetime | None, now: datetime) -> bool:
    """A driver's cancellation before the start reopens an unexpired request; a passenger's closes it."""
    return by_driver and expires_at is not None and expires_at > now
