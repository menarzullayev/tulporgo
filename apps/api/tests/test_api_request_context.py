"""The real API assembly (`tulporgo_api.main.create_app`) carries the request context: an echoed request id, an error
line with the same id, a 500 that carries the header, and a next request that starts clean.

A temporary SQLite file, no network, no Telegram, no real secrets.
"""

import logging
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from tulporgo_api.main import create_app
from tulporgo_core.infrastructure.config import Settings
from tulporgo_core.infrastructure.db import make_engine, make_sessionmaker

from tulporgo.observability.context_asgi import RequestLogContext
from tulporgo.observability.logging import configure_logging


@pytest.fixture
def client(tmp_path: Path, capsys) -> TestClient:
    url = f"sqlite+aiosqlite:///{(tmp_path / 'api.db').as_posix()}"
    settings = Settings(
        database_url=url,
        bot_token="123456:TEST",
        userbot_encryption_key=Fernet.generate_key().decode(),
    )
    app = create_app(settings, maker=make_sessionmaker(make_engine(url)))

    # A route that fails, added to the real assembly; everything else is what create_app builds.
    @app.get("/__fail")
    async def fail() -> None:
        raise RuntimeError("boom")

    configure_logging("INFO")  # after capsys starts: the log lines go to the captured stream
    return TestClient(app, raise_server_exceptions=False)


def test_the_real_assembly_echoes_the_request_id(client: TestClient):
    res = client.get("/api/health", headers={"X-Request-ID": "req-real-001"})
    assert res.status_code == 200
    assert res.headers["x-request-id"] == "req-real-001"


def test_the_real_assembly_registers_the_request_context_middleware():
    # Guards against removing RequestLogContext from create_app: the middleware must be in the built app.
    settings = Settings(bot_token="123456:TEST", database_url="sqlite+aiosqlite:///:memory:")
    app = create_app(settings, maker=make_sessionmaker(make_engine("sqlite+aiosqlite:///:memory:")))
    assert RequestLogContext in [m.cls for m in app.user_middleware]


def test_a_500_carries_the_request_id_and_its_error_line_too(client: TestClient, caplog):
    caplog.set_level(logging.INFO)
    res = client.get("/__fail", headers={"X-Request-ID": "req-500-002"})
    assert res.status_code == 500
    assert res.headers["x-request-id"] == "req-500-002"
    lines = [r.getMessage() for r in caplog.records if "unhandled_error" in r.getMessage()]
    assert lines and all("'request_id': 'req-500-002'" in line for line in lines)
    assert all("'error_type': 'RuntimeError'" in line for line in lines)


def test_the_next_request_starts_with_its_own_id(client: TestClient, capsys):
    client.get("/__fail", headers={"X-Request-ID": "req-old-003"})
    capsys.readouterr()
    res = client.get("/api/health", headers={"X-Request-ID": "req-new-004"})
    assert res.headers["x-request-id"] == "req-new-004"
