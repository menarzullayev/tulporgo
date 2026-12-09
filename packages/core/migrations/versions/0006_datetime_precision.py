"""MySQL datetimes keep microseconds: DATETIME -> DATETIME(6) on MySQL only (decision 0008.43)

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-09 20:00:00.000000

Only MySQL/MariaDB needs it: PostgreSQL and SQLite already store microseconds, so this migration emits
no DDL there. The columns are taken from the live database, not from a hand-written list, and each keeps
its nullability (existing_nullable), so the ALTER does not change NOT NULL.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def _datetime_columns(precision: int | None) -> list[tuple[str, dict]]:
    """Every DATETIME column of the MySQL database whose fractional-second precision is `precision`."""
    insp = sa.inspect(op.get_bind())
    found = []
    for table in insp.get_table_names():
        for col in insp.get_columns(table):
            if (
                isinstance(col["type"], mysql.DATETIME)
                and getattr(col["type"], "fsp", None) == precision
            ):
                found.append((table, col))
    return found


def _alter(table: str, col: dict, fsp: int) -> None:
    op.alter_column(
        table,
        col["name"],
        existing_type=mysql.DATETIME(fsp=getattr(col["type"], "fsp", None)),
        type_=mysql.DATETIME(fsp=fsp),
        existing_nullable=col["nullable"],
    )


def upgrade() -> None:
    """Upgrade schema."""
    if op.get_context().dialect.name != "mysql":
        return
    for table, col in _datetime_columns(precision=None) + _datetime_columns(precision=0):
        _alter(table, col, fsp=6)


def downgrade() -> None:
    """Downgrade schema."""
    if op.get_context().dialect.name != "mysql":
        return
    for table, col in _datetime_columns(precision=6):
        _alter(table, col, fsp=0)
