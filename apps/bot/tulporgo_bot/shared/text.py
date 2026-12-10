"""Text and time helpers used by presentation, infrastructure jobs and topics (no bot layer is imported here)."""

import html as _html
from datetime import UTC, datetime, timedelta, timezone
from functools import partial
from typing import TYPE_CHECKING

from tulporgo_core.shared import i18n
from tulporgo_core.shared.enums import Lang

if TYPE_CHECKING:
    from tulporgo_core.infrastructure.models import User

UZT = timezone(timedelta(hours=5))  # Asia/Tashkent, no DST


def bind(lang: Lang | str) -> partial[str]:
    """i18n function bound to someone else's language (notifications go to people who are not chatting right now)."""
    return partial(i18n.t, lang=lang)


def user_t(user: User) -> partial[str]:
    return bind(i18n.lang_of(user.lang))


def esc(value: object) -> str:
    return _html.escape("" if value is None else str(value), quote=False)


def to_local(dt: datetime) -> datetime:
    return dt.replace(tzinfo=UTC).astimezone(UZT)


def local_to_utc(local: datetime) -> datetime:
    return local.astimezone(UTC).replace(tzinfo=None)
