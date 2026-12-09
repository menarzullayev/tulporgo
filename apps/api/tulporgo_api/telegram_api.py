"""Minimal Bot API client for the one thing the Mini App backend sends to Telegram: driver documents.

Documents are forwarded to the private storage chat with `sendDocument` and only the returned `file_id` is kept
(decision 12; files never touch the server disk). Errors never include the request URL, which contains the token.
"""

import json
from typing import cast

import aiohttp
from tulporgo_core.shared.errors import DomainError


class UploadFailed(DomainError):
    status = 502


class TelegramUploader:
    def __init__(
        self, token: str, base_url: str = "https://api.telegram.org", timeout: float = 30.0
    ) -> None:
        self._token = token
        self._base = base_url.rstrip("/")
        self._timeout = timeout

    async def send_document(
        self, chat_id: int, filename: str, content: bytes, content_type: str, caption: str = ""
    ) -> str:
        """Upload and return the Telegram `file_id`."""
        url = f"{self._base}/bot{self._token}/sendDocument"
        form = aiohttp.FormData()
        form.add_field("chat_id", str(chat_id))
        form.add_field("caption", caption[:200])
        form.add_field("document", content, filename=filename, content_type=content_type)
        timeout = aiohttp.ClientTimeout(total=None, connect=self._timeout, sock_read=self._timeout)
        try:
            async with (
                aiohttp.ClientSession(timeout=timeout, trust_env=True) as c,
                c.post(url, data=form, allow_redirects=False) as res,
            ):
                status = res.status
                body = json.loads(await res.read())
            file_id = body["result"]["document"]["file_id"]
        except aiohttp.ClientError, TimeoutError, OSError, ValueError, KeyError, TypeError:
            raise UploadFailed("upload_failed", "could not store the document") from None
        if not 200 <= status < 300 or not file_id:
            raise UploadFailed("upload_failed", "could not store the document")
        return cast(str, file_id)  # Telegram's file_id is a string in the response JSON
