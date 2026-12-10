"""Ports of the userbot: what the application needs from Telegram and from session storage.

Infrastructure implements them (Telethon in client.py, Fernet in crypto.py). The application never imports them
from infrastructure, only from here, and the caller passes the implementation in.
"""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class GroupInfo:
    chat_id: int
    title: str


@dataclass(frozen=True)
class GroupMessage:
    """A new text message in a group the account is in (decision 73). Handed over in memory only, never stored."""

    chat_id: int  # marked id (-100…) as in UserbotGroup.chat_id
    message_id: int
    sender_id: int | None
    sender_username: str | None
    chat_username: str | None  # public groups: t.me/<username>/<id> links
    text: str
    sent_at: datetime | None = (
        None  # when Telegram says it was posted (aware UTC) — for latency checks
    )


GroupMessageHandler = Callable[[GroupMessage], Awaitable[None]]


@dataclass(frozen=True)
class GroupDeletion:
    """Messages deleted in a group (decision 75: the passenger found a taxi). Telegram names the chat only for
    supergroups; for basic groups `chat_id` is None and the ids are unique within the account's message box."""

    chat_id: int | None
    message_ids: tuple[int, ...]


GroupDeletionHandler = Callable[[GroupDeletion], Awaitable[None]]


class UserbotClient(Protocol):
    async def connect(self) -> None: ...
    async def disconnect(self) -> None: ...
    async def is_authorized(self) -> bool: ...
    async def send_code(self, phone: str) -> str: ...  # returns phone_code_hash
    async def sign_in_code(
        self, phone: str, code: str, code_hash: str
    ) -> int: ...  # returns Telegram user id
    async def sign_in_password(self, password: str) -> int: ...
    def session_string(self) -> str: ...
    async def list_groups(self) -> list[GroupInfo]: ...
    async def send_message(self, chat_id: int, text: str) -> int: ...  # returns message id
    async def log_out(self) -> None: ...
    def on_group_message(
        self, handler: GroupMessageHandler
    ) -> None: ...  # live reading; never sends anything
    def on_group_delete(self, handler: GroupDeletionHandler) -> None: ...  # decision 75


# session string (None = brand new, unauthorised session: AsyncSession) -> client
ClientFactory = Callable[[str | None], UserbotClient]


class SessionCipher(Protocol):
    """Seals a session string for storage and opens it again. The plain string never reaches the database."""

    def seal(self, session_string: str) -> str: ...
    def open(self, token: str) -> str: ...
