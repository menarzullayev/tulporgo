"""Migration 0006 (decision 0008.43): MySQL datetimes keep microseconds; PostgreSQL and SQLite emit nothing."""

import asyncio
import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from db_project import reset_schema
from sqlalchemy import text
from tulporgo_core.db import Base, make_engine

CORE = Path(__file__).resolve().parents[1]
MYSQL = os.environ.get("TULPORGO_TEST_DATABASE_URL", "").startswith("mysql")


def cfg(url: str) -> Config:
    c = Config(str(CORE / "alembic.ini"))
    c.set_main_option("script_location", str(CORE / "migrations"))
    c.attributes["url"] = url
    return c


def test_postgresql_offline_0006_emits_no_ddl(capsys):
    # offline SQL generation: no connection, so this runs on every local run and CI leg
    command.upgrade(cfg("postgresql+asyncpg://u:p@localhost/x"), "0005:0006", sql=True)
    out = capsys.readouterr().out
    assert "ALTER" not in out.upper()
    assert "DATETIME" not in out.upper()


@pytest.mark.skipif(not MYSQL, reason="needs the MySQL server (TULPORGO_TEST_DATABASE_URL)")
def test_mysql_0006_gives_every_datetime_column_microseconds_and_the_model_nullability():
    url = os.environ["TULPORGO_TEST_DATABASE_URL"]
    reset_schema(url, Base.metadata, create=False)
    try:
        command.upgrade(cfg(url), "head")
        rows = asyncio.run(_mysql_datetime_columns(url))
        model = {
            (t.name, c.name): c.nullable
            for t in Base.metadata.tables.values()
            for c in t.columns
            if c.type.__class__.__name__ == "DateTime"
        }
        assert model, "the models declare datetime columns"
        assert {k: n for k, (prec, n) in rows.items() if k in model} == model
        assert all(prec == 6 for prec, _ in rows.values()), rows
        # downgrade: back to whole seconds on MySQL
        command.downgrade(cfg(url), "0005")
        assert all(prec == 0 for prec, _ in asyncio.run(_mysql_datetime_columns(url)).values())
    finally:
        reset_schema(url, Base.metadata, create=True)


async def _mysql_datetime_columns(url: str) -> dict:
    engine = make_engine(url)
    async with engine.connect() as c:
        res = await c.execute(
            text(
                "SELECT table_name, column_name, datetime_precision, is_nullable FROM information_schema.columns "
                "WHERE table_schema = DATABASE() AND data_type = 'datetime'"
            )
        )
        rows = {(t, col): (int(p), n == "YES") for t, col, p, n in res.all()}
    await engine.dispose()
    return rows
