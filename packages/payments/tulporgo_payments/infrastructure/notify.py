"""Payment notifications for the bot (moved from presentation/bot.py): the Telegram sends, the reminder keyboard and
the state shared with the jobs. No presentation module is imported here, so the jobs may import it."""

import asyncio
import logging
from datetime import date, datetime
from typing import Any

from aiogram import Bot
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession
from tulporgo_core.infrastructure.config import Settings
from tulporgo_core.infrastructure.drivers import get_driver
from tulporgo_core.infrastructure.models import Payment, User
from tulporgo_core.shared.emoji import decorate
from tulporgo_core.shared.enums import Lang
from tulporgo_core.shared.i18n import lang_of, t

log = logging.getLogger(__name__)


def fmt_date(dt: date | datetime | None) -> str:
    return dt.strftime("%d.%m.%Y") if dt else "—"


def plan_name(plan: str, lang: Lang) -> str:
    return t(f"pay.plan.{plan}", lang)


def btn(
    text: str, *, data: str | None = None, url: str | None = None, style: str | None = None
) -> InlineKeyboardButton:
    return InlineKeyboardButton(text=text, callback_data=data, url=url, style=style)


def kb(rows: list[list[InlineKeyboardButton]]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=rows)


STATE: dict[str, Any] = {}  # the maker of the database sessions, set by the jobs at start

PENDING: set[asyncio.Task[Any]] = set()  # background notify tasks (kept referenced)


async def _send(
    bot: Bot, chat_id: int, text: str, markup: InlineKeyboardMarkup | None = None
) -> bool:
    try:
        await bot.send_message(chat_id, decorate(text), reply_markup=markup)
        return True
    except Exception:
        log.warning("could not message %s", chat_id, exc_info=True)
        return False


async def notify_paid(
    bot: Bot, session: AsyncSession, payment: Payment, settings: Settings
) -> bool:
    """Tell the driver the payment succeeded — once (flag in payment.payload, so event + direct paths don't repeat)."""
    if (payment.payload or {}).get("notified"):
        return False
    owner = await session.get(User, payment.user_id)
    driver = await get_driver(session, owner) if owner else None
    if owner is None or driver is None:
        return False
    payment.payload = {**(payment.payload or {}), "notified": True}
    lg = lang_of(owner.lang)
    return await _send(
        bot,
        owner.tg_id,
        t(
            "pay.success",
            lg,
            plan=plan_name(payment.plan, lg),
            date=fmt_date(driver.subscription_until),
        ),
    )
