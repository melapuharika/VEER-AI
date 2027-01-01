"""Alembic metadata helpers ensuring PostgreSQL compatibility without rewriting history."""

from __future__ import annotations

from sqlalchemy import inspect, text
from sqlalchemy.engine import Connection

ALEMBIC_VERSION_TABLE = "alembic_version"
ALEMBIC_VERSION_NUM_LENGTH = 128
ALEMBIC_DEFAULT_VERSION_NUM_LENGTH = 32
LEGACY_LONG_REVISION_IDS: frozenset[str] = frozenset({"0004_account_lifecycle_and_exports"})

_CREATE_VERSION_TABLE_PG_SQL = (
    "CREATE TABLE alembic_version ("
    "version_num VARCHAR(128) NOT NULL, "
    "CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)"
    ")"
)
_WIDEN_VERSION_COLUMN_PG_SQL = (
    "ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(128)"
)


def ensure_alembic_version_column(connection: Connection) -> None:
    """Create or widen PostgreSQL alembic_version.version_num to VARCHAR(128).

    Preserves existing revision IDs (including legacy 34-char
    ``0004_account_lifecycle_and_exports``) and existing stamped rows without
    rewriting migration history. Safe and idempotent across fresh and existing
    PostgreSQL databases. No-op on non-PostgreSQL dialects.
    """
    if connection.dialect.name != "postgresql":
        return

    inspector = inspect(connection)
    if not inspector.has_table(ALEMBIC_VERSION_TABLE):
        connection.execute(text(_CREATE_VERSION_TABLE_PG_SQL))
        return

    columns = inspector.get_columns(ALEMBIC_VERSION_TABLE)
    version_col = next((col for col in columns if col["name"] == "version_num"), None)
    if version_col is None:
        return

    current_length = getattr(version_col["type"], "length", None)
    if isinstance(current_length, int) and current_length < ALEMBIC_VERSION_NUM_LENGTH:
        connection.execute(text(_WIDEN_VERSION_COLUMN_PG_SQL))
