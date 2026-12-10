"""Transport contract of the three outbound HTTP callers, checked against a real local HTTP server.

Independent of the HTTP library behind them.
"""

import base64
from contextlib import asynccontextmanager
from urllib.parse import parse_qsl

import pytest
from aiohttp import web
from aiohttp.test_utils import TestServer
from tulporgo_api.infrastructure import telegram_oidc
from tulporgo_api.infrastructure.telegram_api import TelegramUploader, UploadFailed
from tulporgo_core.shared.errors import Invalid
from tulporgo_payments.infrastructure.providers import stars

TOKEN = "123:SECRET-TOKEN"


@asynccontextmanager
async def serving(handler):
    seen = []

    async def record(request):
        seen.append(
            {
                "method": request.method,
                "path": request.path,
                "headers": dict(request.headers),
                "type": request.content_type,
                "body": await request.read(),
            }
        )
        return await handler(request)

    app = web.Application()
    app.router.add_route("*", "/{tail:.*}", record)
    server = TestServer(app)
    await server.start_server()
    try:
        yield str(server.make_url("")).rstrip("/"), seen
    finally:
        await server.close()


def reply(status=200, text="{}", **headers):
    async def handler(_request):
        return web.Response(status=status, text=text, headers=headers, content_type="text/plain")

    return handler


async def drop(request):
    request.transport.close()
    return web.Response()


OK_DOC = '{"ok": true, "result": {"document": {"file_id": "BQAD-1"}}}'


async def test_upload_is_a_multipart_post():
    async with serving(reply(200, OK_DOC)) as (base, seen):
        up = TelegramUploader(TOKEN, base_url=base + "/")
        assert (
            await up.send_document(-100, "license.jpg", b"\xff\xd8jpeg", "image/jpeg", "c" * 300)
            == "BQAD-1"
        )
    sent = seen[0]
    assert (sent["method"], sent["path"], sent["type"]) == (
        "POST",
        f"/bot{TOKEN}/sendDocument",
        "multipart/form-data",
    )
    body = sent["body"]
    assert b'name="chat_id"' in body and b"-100" in body
    assert b'name="caption"' in body and b"c" * 200 in body and b"c" * 201 not in body
    assert b'name="document"' in body and b'filename="license.jpg"' in body
    assert b"Content-Type: image/jpeg" in body and b"\xff\xd8jpeg" in body


@pytest.mark.parametrize(
    "handler",
    [
        reply(400, '{"ok": false, "description": "chat not found"}'),
        reply(200, '{"ok": true, "result": {}}'),
        reply(200, '{"ok": true, "result": {"document": {"file_id": ""}}}'),
        reply(502, "<html>bad gateway</html>"),
        reply(500, OK_DOC),
        reply(302, OK_DOC, Location="/elsewhere"),
        reply(200, ""),
        reply(200, "null"),
        drop,
    ],
)
async def test_upload_failures_never_leak_the_token(handler):
    async with serving(handler) as (base, seen):
        with pytest.raises(UploadFailed) as err:
            await TelegramUploader(TOKEN, base_url=base).send_document(
                -100, "a.jpg", b"x", "image/jpeg"
            )
    assert "SECRET" not in str(err.value) and "SECRET" not in repr(err.value.__cause__)
    assert all(s["path"].endswith("/sendDocument") for s in seen)


@pytest.mark.parametrize("base", ["http://127.0.0.1:9", "http://", "nonsense"])
async def test_upload_unreachable_or_bad_base_url(base):
    with pytest.raises(UploadFailed) as err:
        await TelegramUploader(TOKEN, base_url=base, timeout=5).send_document(
            -100, "a.jpg", b"x", "image/jpeg"
        )
    assert err.value.__cause__ is None and err.value.__suppress_context__


async def test_code_exchange_sends_basic_auth_form(monkeypatch):
    async with serving(reply(200, '{"id_token": "tok"}')) as (base, seen):
        monkeypatch.setattr(telegram_oidc, "TOKEN_URL", base + "/token")
        got = await telegram_oidc.OidcClient().exchange_code(
            "c0de", "ver", "https://x/cb", "42", "s:cr&t"
        )
    assert got == "tok"
    sent = seen[0]
    assert (sent["method"], sent["type"]) == ("POST", "application/x-www-form-urlencoded")
    assert sent["headers"]["Authorization"] == "Basic " + base64.b64encode(b"42:s:cr&t").decode()
    assert dict(parse_qsl(sent["body"].decode())) == {
        "grant_type": "authorization_code",
        "code": "c0de",
        "redirect_uri": "https://x/cb",
        "client_id": "42",
        "code_verifier": "ver",
    }


@pytest.mark.parametrize(
    "handler,code",
    [
        (reply(400, '{"error": "invalid_grant"}'), "token_rejected"),
        (reply(200, '{"access_token": "a"}'), "token_rejected"),
        (reply(201, '{"id_token": "t"}'), "token_rejected"),
        (reply(302, '{"id_token": "t"}', Location="/x"), "token_rejected"),
        (reply(200, '["t"]'), "token_rejected"),
        (reply(502, "<html>"), "token_unreachable"),
        (reply(200, ""), "token_unreachable"),
        (drop, "token_unreachable"),
    ],
)
async def test_code_exchange_failures(monkeypatch, handler, code):
    async with serving(handler) as (base, _seen):
        monkeypatch.setattr(telegram_oidc, "TOKEN_URL", base + "/token")
        with pytest.raises(telegram_oidc.OidcError) as err:
            await telegram_oidc.OidcClient().exchange_code("c", "v", "r", "42", "s")
    assert err.value.code == code


async def test_jwks_is_fetched_once_and_cached(monkeypatch):
    async with serving(reply(200, '{"keys": []}')) as (base, seen):
        monkeypatch.setattr(telegram_oidc, "JWKS_URL", base + "/jwks")
        client = telegram_oidc.OidcClient()
        assert await client.jwks() == {"keys": []}
        assert await client.jwks() == {"keys": []}
    assert [(s["method"], s["path"]) for s in seen] == [("GET", "/jwks")]


@pytest.mark.parametrize(
    "handler",
    [
        reply(500, '{"keys": []}'),
        reply(302, '{"keys": []}', Location="/x"),
        reply(200, "<html>"),
        reply(200, '{"keys": 1}'),
        reply(200, ""),
        drop,
    ],
)
async def test_jwks_failures(monkeypatch, handler):
    async with serving(handler) as (base, _seen):
        monkeypatch.setattr(telegram_oidc, "JWKS_URL", base + "/jwks")
        with pytest.raises(telegram_oidc.OidcError) as err:
            await telegram_oidc.OidcClient().jwks()
    assert err.value.code == "jwks_unreachable"


async def test_stars_call_posts_json_and_returns_result(monkeypatch):
    async with serving(reply(200, '{"ok": true, "result": "https://t.me/$x"}')) as (base, seen):
        monkeypatch.setattr(stars, "API_BASE", base)
        assert await stars.http_tg_call(TOKEN)("createInvoiceLink", {"a": 1}) == "https://t.me/$x"
    assert (seen[0]["method"], seen[0]["path"], seen[0]["type"]) == (
        "POST",
        f"/bot{TOKEN}/createInvoiceLink",
        "application/json",
    )


async def test_stars_api_error_is_invalid(monkeypatch):
    async with serving(reply(400, '{"ok": false, "description": "Bad Request: x"}')) as (
        base,
        _seen,
    ):
        monkeypatch.setattr(stars, "API_BASE", base)
        with pytest.raises(Invalid) as err:
            await stars.http_tg_call(TOKEN)("refundStarPayment", {})
    assert "Bad Request: x" in str(err.value) + str(getattr(err.value, "message", ""))


@pytest.mark.parametrize("base", ["http://127.0.0.1:9", "http://"])
async def test_stars_transport_error_never_leaks_the_token(monkeypatch, base):
    monkeypatch.setattr(stars, "API_BASE", base)
    with pytest.raises(Exception) as err:
        await stars.http_tg_call(TOKEN)("getMe", {})
    assert "SECRET" not in str(err.value) and "SECRET" not in repr(err.value)
