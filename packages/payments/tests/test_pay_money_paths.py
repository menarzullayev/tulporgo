# ruff: noqa: F401, F811  (fixtures are imported explicitly, see pay_fixtures.py)
"""Characterization of the money paths that the other tests reach only partly.

Each test pins what happens today on a rejected or unusual request: the amount, the status and the reply code
stay as they are. They guard the move of the payment code into layers; they do not decide business rules.
"""

import pytest
from pay_fixtures import bus, cfg, engine, free_cfg, maker, s
from pay_helpers import make_driver, make_payment, make_user
from test_pay_click import complete_req, prepare_req
from test_pay_payme import AUTH, T0, TID, create, err, rpc
from test_pay_payme import setup as payme_setup
from tulporgo_core.shared.enums import PaymentStatus
from tulporgo_core.shared.errors import Conflict, Invalid, NotFound
from tulporgo_payments.application import service
from tulporgo_payments.infrastructure.providers import click, payme, stars
from tulporgo_payments.infrastructure.providers.p2p import reject


async def click_setup(s, cfg):
    d = await make_driver(s, cfg)
    c = await service.start_checkout(s, d.user, cfg, "click", "pro", 1)
    return d, c.payment


async def test_click_non_numeric_error_code_is_bad_request_and_changes_nothing(s, cfg):
    d, p = await click_setup(s, cfg)
    await click.handle(s, cfg, prepare_req(p))
    r = await click.handle(s, cfg, complete_req(p, error="x1"))
    assert r["error"] == click.BAD_REQUEST
    assert p.status == PaymentStatus.PENDING and d.plan != "pro"


async def test_click_unparseable_amount_is_bad_request(s, cfg):
    d, p = await click_setup(s, cfg)
    await click.handle(s, cfg, prepare_req(p))
    r = await click.handle(s, cfg, complete_req(p, amount="not-a-number"))
    assert r["error"] == click.BAD_REQUEST
    assert p.status == PaymentStatus.PENDING


async def test_click_confirm_conflict_is_update_failed_and_payment_stays_pending(
    s, cfg, bus, monkeypatch
):
    d, p = await click_setup(s, cfg)
    await click.handle(s, cfg, prepare_req(p))

    async def refuse(*args, **kwargs):
        raise Conflict("driver_required")

    monkeypatch.setattr(service, "confirm", refuse)
    r = await click.handle(s, cfg, complete_req(p), bus)
    assert r["error"] == click.UPDATE_FAILED
    assert p.status == PaymentStatus.PENDING and bus.published == []


async def test_payme_create_for_a_transaction_already_performed_is_refused(s, cfg):
    d, p = await payme_setup(s, cfg)
    assert "result" in await rpc(s, cfg, "CreateTransaction", create(p), now=T0)
    assert "result" in await rpc(s, cfg, "PerformTransaction", {"id": TID}, now=T0 + 1)
    r = await rpc(s, cfg, "CreateTransaction", create(p), now=T0 + 2)
    assert err(r) == -31008
    assert p.status == PaymentStatus.PAID


async def test_payme_create_for_a_stale_created_transaction_is_refused(s, cfg):
    d, p = await payme_setup(s, cfg)
    assert "result" in await rpc(s, cfg, "CreateTransaction", create(p), now=T0)
    later = T0 + payme.TIMEOUT_MS + 1  # past the 12 h window
    r = await rpc(s, cfg, "CreateTransaction", create(p), now=later)
    assert err(r) == -31008


async def test_payme_perform_when_confirm_conflicts_is_refused_and_not_marked(
    s, cfg, bus, monkeypatch
):
    d, p = await payme_setup(s, cfg)
    assert "result" in await rpc(s, cfg, "CreateTransaction", create(p), now=T0)

    async def refuse(*args, **kwargs):
        raise Conflict("driver_required")

    monkeypatch.setattr(service, "confirm", refuse)
    r = await rpc(s, cfg, "PerformTransaction", {"id": TID}, now=T0 + 1, bus=bus)
    assert err(r) == -31008
    assert p.status != PaymentStatus.PAID


async def test_stars_payment_of_another_provider_is_wrong_provider(s, cfg, bus):
    d = await make_driver(s, cfg)
    other = await make_payment(s, d.user, "click", settings=cfg)
    with pytest.raises(Invalid) as info:
        await stars.process_successful_payment(
            s,
            d.user,
            invoice_payload=f"pay:{other.id}",
            currency="XTR",
            total_amount=other.amount,
            charge_id="CH-9",
            bus=bus,
        )
    assert info.value.code == "wrong_provider"
    assert other.status == PaymentStatus.PENDING and d.plan != "pro"


async def test_stars_payment_that_is_no_longer_open_is_refused(s, cfg, bus):
    d = await make_driver(s, cfg)
    c = await service.start_checkout(s, d.user, cfg, "stars", "pro", 1)
    c.payment.status = PaymentStatus.CANCELLED
    with pytest.raises(Conflict) as info:
        await stars.process_successful_payment(
            s,
            d.user,
            invoice_payload=f"pay:{c.payment.id}",
            currency="XTR",
            total_amount=c.payment.amount,
            charge_id="CH-8",
            bus=bus,
        )
    assert info.value.code == "payment_closed"
    assert c.payment.status == PaymentStatus.CANCELLED and d.plan != "pro"


async def test_p2p_reject_of_another_provider_is_refused(s, cfg):
    d = await make_driver(s, cfg)
    admin = await make_user(s, is_admin=True)
    other = await make_payment(s, d.user, "click", settings=cfg)
    with pytest.raises(Invalid) as info:
        await reject(s, admin, other)
    assert info.value.code == "not_p2p"
    assert other.status == PaymentStatus.PENDING


async def test_p2p_reject_of_a_payment_not_awaiting_review_is_refused(s, cfg):
    d = await make_driver(s, cfg)
    admin = await make_user(s, is_admin=True)
    c = await service.start_checkout(s, d.user, cfg, "p2p", "pro", 1)
    with pytest.raises(Conflict) as info:
        await reject(s, admin, c.payment)
    assert info.value.code == "not_reviewable"
    assert c.payment.status == PaymentStatus.PENDING


async def test_confirm_for_a_user_without_driver_is_refused(s, cfg, bus):
    user = await make_user(s)
    p = await make_payment(s, user, "click", settings=cfg)
    with pytest.raises(Conflict) as info:
        await service.confirm(s, p, bus=bus)
    assert info.value.code == "driver_required"
    assert p.status == PaymentStatus.PENDING


async def test_get_payment_unknown_id_is_not_found(s, cfg):
    with pytest.raises(NotFound) as info:
        await service.get_payment(s, 999_999)
    assert info.value.code == "payment_not_found"
