"""Project fixtures for the DB plugin (tests/db_fixtures.py): the schema and the URL (0008.105).

Loaded as a plugin (`-p db_project` in pyproject addopts), not from a conftest: packages/core tests
import `make_driver` from `conftest`, and a second conftest.py would shadow that module.
"""

import asyncio
import os

import pytest
from sqlalchemy import MetaData, text
from tulporgo_core.db import Base, make_engine


@pytest.fixture(scope="session")
def db_url(tmp_path_factory: pytest.TempPathFactory) -> str:
    """The shared PostgreSQL/MySQL URL in CI; otherwise one SQLite file for the whole session."""
    env = os.environ.get("TULPORGO_TEST_DATABASE_URL")
    if env:
        return env
    return f"sqlite+aiosqlite:///{(tmp_path_factory.mktemp('db') / 'core.db').as_posix()}"


@pytest.fixture(scope="session")
def db_metadata() -> MetaData:
    return Base.metadata


def db_url_for(tmp_path, name: str) -> str:
    """The server URL in CI (TULPORGO_TEST_DATABASE_URL), else a SQLite file in the test's tmp dir."""
    return (
        os.environ.get("TULPORGO_TEST_DATABASE_URL")
        or f"sqlite+aiosqlite:///{(tmp_path / name).as_posix()}"
    )


async def _reset(url: str, metadata: MetaData, create: bool) -> None:
    engine = make_engine(url)
    async with engine.begin() as c:
        await c.run_sync(metadata.drop_all)
        await c.execute(text("DROP TABLE IF EXISTS alembic_version"))
        if create:
            await c.run_sync(metadata.create_all)
    await engine.dispose()


async def reset_schema_async(url: str, metadata: MetaData, *, create: bool) -> None:
    """Async variant for tests that already run inside an event loop (create=True: empty DB, then create)."""
    await _reset(url, metadata, create)


def reset_schema(url: str, metadata: MetaData, *, create: bool) -> None:
    """Empty the DB for a migration test; create=True puts the session schema back afterwards.

    A shared server DB holds the session schema while other tests run, and migrations need it empty.
    """
    asyncio.run(_reset(url, metadata, create))
