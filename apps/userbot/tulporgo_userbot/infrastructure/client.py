"""Telethon boundary. Everything that touches the network lives behind `UserbotClient`, so tests use a fake client and
no real login ever happens. Telethon error classes are NOT wrapped: the scheduler and the login API catch them.

Safety: the real client is built with `flood_sleep_threshold=0`. By default Telethon silently sleeps and retries on
short FloodWaits (<= 60 s) — that would hide Telegram's limit from us. With 0 every FloodWaitError is raised, so the
scheduler records it and stops (decision 8: FloodWait is never bypassed).
"""

from typing import Any, cast

from tulporgo.observability.context_telethon import log_context

from ..application.ports import (
    ClientFactory,
    GroupDeletion,
    GroupDeletionHandler,
    GroupInfo,
    GroupMessage,
    GroupMessageHandler,
    UserbotClient,
)
from ..domain.errors import NotConfigured
from .config import APP_VERSION, DEVICE_MODEL, TelegramApiSettings


def can_write(entity: Any) -> bool:
    """A group/supergroup where the account can post: not left/kicked/deactivated, not muted by default or personally
    restricted — unless the account is the creator or an admin."""
    if any(getattr(entity, flag, False) for flag in ("left", "kicked", "deactivated")):
        return False
    if getattr(entity, "creator", False) or getattr(entity, "admin_rights", None):
        return True
    for attr in ("banned_rights", "default_banned_rights"):
        rights = getattr(entity, attr, None)
        if rights is not None and getattr(rights, "send_messages", False):
            return False
    return True


class TelethonClient:
    def __init__(self, session: str | None, api_id: int, api_hash: str) -> None:
        from telethon import TelegramClient
        from telethon.sessions import StringSession

        self._client = TelegramClient(
            StringSession(session or ""),
            api_id,
            api_hash,
            device_model=DEVICE_MODEL,
            app_version=APP_VERSION,
            flood_sleep_threshold=0,
        )

    async def connect(self) -> None:
        await self._client.connect()

    async def disconnect(self) -> None:
        await self._client.disconnect()

    async def is_authorized(self) -> bool:
        return cast(bool, await self._client.is_user_authorized())  # telethon ships no stubs here

    async def send_code(self, phone: str) -> str:
        sent = await self._client.send_code_request(phone)
        return cast(str, sent.phone_code_hash)  # telethon ships no stubs here

    async def sign_in_code(self, phone: str, code: str, code_hash: str) -> int:
        me = await self._client.sign_in(phone, code, phone_code_hash=code_hash)
        return cast(int, me.id)  # telethon ships no stubs here

    async def sign_in_password(self, password: str) -> int:
        me = await self._client.sign_in(password=password)
        return cast(int, me.id)  # telethon ships no stubs here

    def session_string(self) -> str:
        return cast(str, self._client.session.save())  # telethon ships no stubs here

    async def list_groups(self) -> list[GroupInfo]:
        groups = []
        async for d in self._client.iter_dialogs():
            if d.is_group and can_write(d.entity):
                groups.append(GroupInfo(chat_id=d.id, title=(d.name or "")[:256]))
        return groups

    async def send_message(self, chat_id: int, text: str) -> int:
        try:
            msg = await self._client.send_message(
                chat_id, text, link_preview=False, parse_mode=None
            )
        except ValueError:  # entity not in the in-memory cache after a restart
            await (
                self._client.get_dialogs()
            )  # prime the cache once; NOT a retry of a Telegram error
            msg = await self._client.send_message(
                chat_id, text, link_preview=False, parse_mode=None
            )
        return cast(int, msg.id)  # telethon ships no stubs here

    async def log_out(self) -> None:
        await self._client.log_out()  # terminates the session on Telegram's side

    def on_group_message(self, handler: GroupMessageHandler) -> None:
        """New group messages from Telethon's update stream. Uses only the entities that come with the update (no
        extra requests), does not mark anything as read and never answers."""
        from telethon import events

        @log_context
        async def _on(event: Any) -> None:
            if event.is_private or not event.raw_text or event.out:
                return
            sender, chat = event.sender, event.chat
            await handler(
                GroupMessage(
                    event.chat_id,
                    event.id,
                    event.sender_id,
                    getattr(sender, "username", None),
                    getattr(chat, "username", None),
                    event.raw_text,
                    event.date,
                )
            )

        self._client.add_event_handler(_on, events.NewMessage(incoming=True))

    def on_group_delete(self, handler: GroupDeletionHandler) -> None:
        """Deletions from the same update stream; no extra requests."""
        from telethon import events

        @log_context
        async def _on(event: Any) -> None:
            if event.deleted_ids:
                await handler(GroupDeletion(event.chat_id, tuple(event.deleted_ids)))

        self._client.add_event_handler(_on, events.MessageDeleted())


def make_telethon_factory(api: TelegramApiSettings | None = None) -> ClientFactory:
    api = api or TelegramApiSettings()
    if not api.configured:
        raise NotConfigured("telegram_api_missing", "TULPORGO_TELEGRAM_API_ID / _HASH are not set")

    def factory(session: str | None) -> UserbotClient:
        return TelethonClient(session, api.telegram_api_id, api.telegram_api_hash)

    return factory
