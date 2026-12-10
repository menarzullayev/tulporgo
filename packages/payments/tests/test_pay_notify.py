# ruff: noqa: F401, F811  (fixtures are imported explicitly, see pay_fixtures.py)
"""Characterization of the paid notification: once per payment, nothing for a missing driver, a failed send is
logged and reported as not sent. The texts and the payload flag are the ones the handlers rely on."""

from pay_fixtures import bus, cfg, engine, free_cfg, maker, s
from pay_helpers import make_driver, make_payment, make_user
from tulporgo_core.shared.enums import PaymentStatus
from tulporgo_payments.infrastructure import notify


class FakeBot:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.sent: list[tuple[int, str]] = []

    async def send_message(self, chat_id, text, **kwargs):
        if self.fail:
            raise RuntimeError("telegram unreachable")
        self.sent.append((chat_id, text))


async def test_driver_is_told_once_and_the_flag_stops_a_second_notice(s, cfg):
    d = await make_driver(s, cfg)
    p = await make_payment(s, d.user, "click", settings=cfg)
    p.status = PaymentStatus.PAID
    bot = FakeBot()
    assert await notify.notify_paid(bot, s, p, cfg) is True
    assert await notify.notify_paid(bot, s, p, cfg) is False
    assert len(bot.sent) == 1 and p.payload["notified"] is True


async def test_payment_of_a_user_without_driver_is_not_announced(s, cfg):
    user = await make_user(s)
    p = await make_payment(s, user, "click", settings=cfg)
    bot = FakeBot()
    assert await notify.notify_paid(bot, s, p, cfg) is False
    assert bot.sent == [] and not (p.payload or {}).get("notified")


async def test_failed_send_is_reported_as_not_sent_and_does_not_raise(s, cfg, caplog):
    d = await make_driver(s, cfg)
    assert await notify._send(FakeBot(fail=True), d.user.tg_id, "hello") is False
    assert await notify._send(FakeBot(), d.user.tg_id, "hello") is True
