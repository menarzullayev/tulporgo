"""An error line written while a request is handled carries that request's id, and the next request starts clean.

A real ASGI app with the request-context middleware and the project's logging setup; the lines are read from stdout,
where structlog writes them. No network, no secrets.
"""

import json

import structlog
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tulporgo.observability.context_asgi import RequestLogContext
from tulporgo.observability.logging import configure_logging


def _app() -> FastAPI:
    app = FastAPI()
    app.add_middleware(RequestLogContext)
    log = structlog.get_logger("tulporgo_api.test")

    @app.get("/fail")
    async def fail() -> None:
        log.error("handler_failed")
        raise RuntimeError("boom")

    @app.get("/ok")
    async def ok() -> dict[str, bool]:
        log.info("handler_ok")
        return {"ok": True}

    return app


def _lines(out: str, event: str) -> list[dict]:
    return [json.loads(line) for line in out.splitlines() if f'"{event}"' in line]


def test_an_error_line_carries_the_request_id_and_the_next_request_starts_clean(capsys):
    configure_logging("INFO")
    client = TestClient(_app(), raise_server_exceptions=False)

    assert client.get("/fail", headers={"X-Request-ID": "req-abc-123"}).status_code == 500
    failed = _lines(capsys.readouterr().out, "handler_failed")
    assert failed and all(line["request_id"] == "req-abc-123" for line in failed)

    assert client.get("/ok", headers={"X-Request-ID": "req-next-456"}).status_code == 200
    ok = _lines(capsys.readouterr().out, "handler_ok")
    assert ok and all(line["request_id"] == "req-next-456" for line in ok)


def test_a_successful_response_echoes_the_request_id():
    client = TestClient(_app())
    res = client.get("/ok", headers={"X-Request-ID": "req-echo-789"})
    assert res.headers["x-request-id"] == "req-echo-789"


def test_a_stdlib_error_line_in_a_route_carries_the_request_id(capsys):
    import logging

    app = FastAPI()
    app.add_middleware(RequestLogContext)

    @app.get("/stdlib-fail")
    async def stdlib_fail() -> None:
        logging.getLogger("tulporgo_api.test").error("handler_failed_stdlib")
        raise RuntimeError("boom")

    configure_logging("INFO")
    TestClient(app, raise_server_exceptions=False).get(
        "/stdlib-fail", headers={"X-Request-ID": "req-std-321"}
    )
    lines = _lines(capsys.readouterr().out, "handler_failed_stdlib")
    assert lines and all(line["request_id"] == "req-std-321" for line in lines)
