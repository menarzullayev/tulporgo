"""Core test fixtures. Runs on SQLite by default; set TULPORGO_TEST_DATABASE_URL (e.g. a PostgreSQL URL) to run the
same suite on another backend (CI does this for PostgreSQL)."""

import os
from datetime import date, timedelta

import pytest
from sqlalchemy import text
from tulporgo_core.infrastructure.config import Settings
from tulporgo_core.infrastructure.db import utcnow
from tulporgo_core.infrastructure.events import InMemoryBus
from tulporgo_core.infrastructure.models import Place


@pytest.fixture
async def s(db_session):
    # schema once per session, this test's work rolled back at its end (tests/db_fixtures.py)
    return db_session


@pytest.fixture
def settings():
    return Settings(
        database_url="sqlite+aiosqlite:///:memory:", free_period_until=None, trial_days=7
    )


@pytest.fixture
def free_settings():
    return Settings(
        database_url="sqlite+aiosqlite:///:memory:",
        free_period_until=date.today() + timedelta(days=30),
    )


@pytest.fixture
def bus():
    return InMemoryBus()


@pytest.fixture
async def places(s):
    a = Place(kind="district", name_uz="Qo'shrabot", aliases=["koshrabad"], popularity=10)
    b = Place(kind="city", name_uz="Samarqand", name_ru="Самарканд", popularity=20)
    c = Place(kind="poi", name_uz="Qovunchi", popularity=5)
    s.add_all([a, b, c])
    await s.flush()
    return a, b, c


@pytest.fixture
def now():
    return utcnow()


def is_postgres():
    return os.environ.get("TULPORGO_TEST_DATABASE_URL", "").startswith("postgresql")


__all__ = ["is_postgres", "text"]
