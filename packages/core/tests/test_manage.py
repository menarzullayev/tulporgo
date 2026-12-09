"""Operations CLI: migrate, seed-places (idempotent) and the health check used after a deploy."""

import os

import pytest
from alembic import command
from db_project import reset_schema
from tulporgo_core.infrastructure import manage


@pytest.fixture
def url(tmp_path, db_metadata):
    server = os.environ.get("TULPORGO_TEST_DATABASE_URL")
    # PostgreSQL/MySQL: migrations run on the shared server DB (CI coverage) and the session schema
    # is put back afterwards; locally SQLite gets its own file, never the session DB.
    u = server or f"sqlite+aiosqlite:///{(tmp_path / 'ops.db').as_posix()}"
    if server:
        reset_schema(u, db_metadata, create=False)
    yield u
    command.downgrade(manage.alembic_config(u), "base")
    if server:
        reset_schema(u, db_metadata, create=True)


def test_check_fails_before_migrate(url, capsys):
    # negative: an empty database is not "healthy"
    assert manage.main(["check", "--url", url]) == 1
    assert "!= head" in capsys.readouterr().out


def test_migrate_then_check_ok(url, capsys):
    assert manage.main(["migrate", "--url", url]) == 0
    assert manage.main(["check", "--url", url]) == 0
    assert "ok, revision" in capsys.readouterr().out


def test_seed_places_is_idempotent(url, capsys):
    manage.main(["migrate", "--url", url])
    capsys.readouterr()
    assert manage.main(["seed-places", "--url", url]) == 0
    first = capsys.readouterr().out
    assert manage.main(["seed-places", "--url", url]) == 0
    second = capsys.readouterr().out
    n = int(first.split()[1])
    assert n > 1000  # regions + districts + Samarqand mahallas
    assert first == second  # second run adds nothing


def test_check_unreachable_database(capsys):
    # negative: a URL that cannot be opened reports unreachable, never "ok". A refused server address,
    # not a SQLite file in a missing folder: aiosqlite 0.22.1 leaves its worker thread behind after a
    # failed connect, and that thread errors into whichever test runs next (flaky test_seed_places...).
    bad = "postgresql+asyncpg://u:p@127.0.0.1:1/x"
    assert manage.main(["check", "--url", bad]) == 1
    assert "unreachable" in capsys.readouterr().out


def test_unknown_command_rejected():
    with pytest.raises(SystemExit) as e:
        manage.main(["drop-everything"])
    assert e.value.code == 2
