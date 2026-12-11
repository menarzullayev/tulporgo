"""API operations: the settings names and the lifespan that starts the probes and the readiness flag.

No Telegram, no network beyond 127.0.0.1 (the probe port is a free port found by the test), no real secrets.
"""

import json
import socket

from cryptography.fernet import Fernet
from fastapi.testclient import TestClient
from tulporgo_api.infrastructure.config import ApiOpsSettings
from tulporgo_api.main import create_app
from tulporgo_core.infrastructure.config import Settings
from tulporgo_core.infrastructure.db import make_engine, make_sessionmaker


def test_api_ops_settings_use_the_api_names(monkeypatch):
    monkeypatch.delenv("API_OPS_PORT", raising=False)
    monkeypatch.delenv("API_HC_PING_KEY", raising=False)
    defaults = ApiOpsSettings(_env_file=None)
    assert defaults.api_ops_port == 8092  # the bot keeps 8090, the userbot 8091
    assert defaults.api_hc_ping_key == ""
    monkeypatch.setenv("API_OPS_PORT", "9234")
    assert ApiOpsSettings(_env_file=None).api_ops_port == 9234


def _free_port() -> int:
    probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    probe.bind(("127.0.0.1", 0))
    port = probe.getsockname()[1]
    probe.close()
    return port


def test_the_lifespan_marks_the_process_ready_only_while_it_runs(tmp_path, monkeypatch):
    monkeypatch.setenv("API_OPS_PORT", str(_free_port()))
    monkeypatch.delenv("API_HC_PING_KEY", raising=False)
    url = f"sqlite+aiosqlite:///{(tmp_path / 'api.db').as_posix()}"
    settings = Settings(
        database_url=url,
        bot_token="123456:TEST",
        userbot_encryption_key=Fernet.generate_key().decode(),
    )
    maker = make_sessionmaker(make_engine(url))
    app = create_app(settings, maker=maker)
    with TestClient(app):
        assert app.state.readiness.started is True


def test_the_api_ping_key_and_port_come_from_the_unprefixed_names(monkeypatch):
    monkeypatch.delenv("API_HC_PING_KEY", raising=False)
    monkeypatch.delenv("API_OPS_PORT", raising=False)
    monkeypatch.setenv("HC_PING_KEY", "bot-key-placeholder")  # the bot's key must not reach the API
    monkeypatch.setenv("TULPORGO_API_OPS_PORT", "9999")  # a prefixed name is not read
    defaults = ApiOpsSettings(_env_file=None)
    assert defaults.api_hc_ping_key == ""
    assert defaults.api_ops_port == 8092
    monkeypatch.setenv("API_HC_PING_KEY", "api-key-placeholder")
    monkeypatch.setenv("API_OPS_PORT", "9111")
    set_ = ApiOpsSettings(_env_file=None)
    assert set_.api_hc_ping_key == "api-key-placeholder"
    assert set_.api_ops_port == 9111


def test_a_busy_probe_port_is_logged_and_the_api_still_answers(tmp_path, monkeypatch, capsys):
    busy = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    busy.bind(("127.0.0.1", 0))  # the port is taken first, as another process would hold it
    port = busy.getsockname()[1]
    monkeypatch.setenv("API_OPS_PORT", str(port))
    monkeypatch.delenv("API_HC_PING_KEY", raising=False)
    url = f"sqlite+aiosqlite:///{(tmp_path / 'busy.db').as_posix()}"
    settings = Settings(
        database_url=url,
        bot_token="123456:TEST",
        userbot_encryption_key=Fernet.generate_key().decode(),
    )
    try:
        app = create_app(settings, maker=make_sessionmaker(make_engine(url)))
        with TestClient(app) as client:  # the real lifespan: it tries the probe port
            assert client.get("/api/health").status_code == 200
    finally:
        busy.close()
    lines = [
        json.loads(x) for x in capsys.readouterr().out.splitlines() if "ops_port_unavailable" in x
    ]
    assert lines and all(line["port"] == port for line in lines)
