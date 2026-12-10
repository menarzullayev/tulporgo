"""The bot's presentation layer runs no database queries itself.

Queries live in tulporgo_core.infrastructure. Presentation may use the session type, the session_scope
transaction helper and the rollback of the error middleware; anything else that talks to SQLAlchemy is a failure.
The check reads the source with ast, so it needs no database and no running bot.
"""

import ast
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
PRESENTATION = ROOT / "apps" / "bot" / "tulporgo_bot" / "presentation"

ALLOWED_SQLALCHEMY_NAMES = {
    ("sqlalchemy.ext.asyncio", "AsyncSession"),
    ("sqlalchemy.ext.asyncio", "async_sessionmaker"),
}
QUERY_METHODS = {
    "execute",
    "get",
    "scalar",
    "scalars",
    "add",
    "add_all",
    "flush",
    "merge",
    "delete",
    "refresh",
}
SESSION_NAMES = {"session", "s", "db", "sess"}


def violations(root: Path) -> list[str]:
    found: list[str] = []
    for path in sorted(root.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        where = path.relative_to(root).as_posix()
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.ImportFrom)
                and node.module
                and node.module.startswith("sqlalchemy")
            ):
                for alias in node.names:
                    if (node.module, alias.name) not in ALLOWED_SQLALCHEMY_NAMES:
                        found.append(
                            f"{where}:{node.lineno} from {node.module} import {alias.name}"
                        )
            elif isinstance(node, ast.Import) and any(
                a.name.startswith("sqlalchemy") for a in node.names
            ):
                found.append(f"{where}:{node.lineno} import sqlalchemy")
            elif (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr in QUERY_METHODS
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in SESSION_NAMES
            ):
                found.append(f"{where}:{node.lineno} {node.func.value.id}.{node.func.attr}(...)")
    return found


def test_presentation_runs_no_queries_and_imports_no_sqlalchemy_names():
    assert violations(PRESENTATION) == []


@pytest.mark.parametrize(
    "source",
    [
        "from sqlalchemy import select\n",
        "from sqlalchemy.orm import selectinload\n",
        "async def f(session):\n    return await session.execute(q)\n",
        "async def f(s):\n    return await s.get(User, 1)\n",
    ],
)
def test_planted_query_in_presentation_is_reported(tmp_path, source):
    (tmp_path / "bad.py").write_text(source, encoding="utf-8")
    assert violations(tmp_path), source


def test_session_type_and_session_scope_are_allowed(tmp_path):
    (tmp_path / "ok.py").write_text(
        "from sqlalchemy.ext.asyncio import AsyncSession\n"
        "from tulporgo_core.infrastructure.db import session_scope\n"
        "async def f(session: AsyncSession):\n"
        "    await session.rollback()\n",
        encoding="utf-8",
    )
    assert violations(tmp_path) == []
