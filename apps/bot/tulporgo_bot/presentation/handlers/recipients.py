"""Who gets admin notifications (new documents, new complaints): admins in the database, `settings.admin_ids`
and the owner chat. Deduplicated, never the blocked. Each target comes with an i18n function in their language."""

from collections.abc import Callable

from sqlalchemy.ext.asyncio import AsyncSession
from tulporgo_core.infrastructure import users
from tulporgo_core.infrastructure.config import Settings
from tulporgo_core.shared.i18n import lang_of

from ...shared.text import bind


async def admin_targets(
    session: AsyncSession, settings: Settings
) -> list[tuple[int, Callable[..., str]]]:
    ids = list(settings.admin_ids)
    if settings.owner_chat_id:
        ids.append(settings.owner_chat_id)
    ids += list(await users.admin_tg_ids(session))
    ids = list(dict.fromkeys(ids))
    langs = dict(await users.langs_of_tg_ids(session, ids)) if ids else {}
    return [(i, bind(lang_of(langs.get(i)))) for i in ids]
