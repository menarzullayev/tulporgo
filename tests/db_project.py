"""Project fixtures for the DB plugin (tests/db_fixtures.py): the schema and the URL (0008.105).

Loaded as a plugin (`-p db_project` in pyproject addopts), not from a conftest: packages/core tests
import `make_driver` from `conftest`, and a second conftest.py would shadow that module.
"""

import os

import pytest
from sqlalchemy import MetaData
from tulporgo_core.db import Base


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
