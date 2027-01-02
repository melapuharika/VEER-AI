"""Integration tests for health, readiness, and Alembic migration reproducibility."""

from __future__ import annotations

import app.models  # noqa: F401 - register all ORM tables on Base.metadata
import pytest
from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from app.database.base import Base
from app.database.migrations import (
    ALEMBIC_DEFAULT_VERSION_NUM_LENGTH,
    ALEMBIC_VERSION_NUM_LENGTH,
    LEGACY_LONG_REVISION_IDS,
    ensure_alembic_version_column,
)
from app.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy import String, Text, create_engine, inspect
from tests.conftest import BACKEND_ROOT, make_test_settings


@pytest.mark.integration
def test_health_and_readiness_endpoints(client: TestClient) -> None:
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    body = health.json()
    assert body["status"] == "ok"
    assert body["service"] == "VEER AI"
    assert "timestamp" in body

    ready = client.get("/api/v1/ready")
    assert ready.status_code == 200
    rbody = ready.json()
    assert rbody["status"] == "ready"
    assert rbody["checks"]["database"] == "ok"
    assert rbody["checks"]["ai_provider"] == "disabled_phase_1"


@pytest.mark.integration
def test_readiness_returns_503_when_database_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = make_test_settings("sqlite+pysqlite:///:memory:")
    app = create_app(settings)

    def _boom(_engine: object) -> tuple[bool, str]:
        return False, "unavailable"

    monkeypatch.setattr("app.api.v1.system.router.check_database_health", _boom)

    with TestClient(app) as c:
        resp = c.get("/api/v1/ready")
        assert resp.status_code == 503
        assert resp.json()["status"] == "not_ready"
        assert resp.json()["checks"]["database"] == "unavailable"
    app.state.engine.dispose()


@pytest.mark.integration
def test_alembic_upgrade_downgrade_upgrade_cycle(database_url: str) -> None:
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", database_url)

    command.upgrade(cfg, "head")
    engine = create_engine(database_url)
    expected_tables = {
        "users",
        "user_profiles",
        "user_sessions",
        "consent_records",
        "audit_events",
        "user_preferences",
        "verification_tokens",
        "data_exports",
        "medical_documents",
    }
    try:
        inspector = inspect(engine)
        tables_after_up = set(inspector.get_table_names())
        assert expected_tables.issubset(tables_after_up)
        if engine.dialect.name == "postgresql":
            ver_cols = inspector.get_columns("alembic_version")
            ver_col = next(col for col in ver_cols if col["name"] == "version_num")
            ver_len = getattr(ver_col["type"], "length", None)
            assert isinstance(ver_len, int) and ver_len >= ALEMBIC_VERSION_NUM_LENGTH

        command.downgrade(cfg, "base")
        tables_after_down = set(inspect(engine).get_table_names())
        assert expected_tables.isdisjoint(tables_after_down)

        command.upgrade(cfg, "head")
        tables_after_reup = set(inspect(engine).get_table_names())
        assert expected_tables.issubset(tables_after_reup)
    finally:
        engine.dispose()


@pytest.mark.unit
def test_alembic_revision_ids_and_chain_integrity() -> None:
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    script = ScriptDirectory.from_config(cfg)

    heads = script.get_heads()
    bases = script.get_bases()
    assert len(heads) == 1
    assert len(bases) == 1

    revisions = list(script.walk_revisions(base="base", head="heads"))
    assert len(revisions) == 6
    seen_ids: set[str] = set()
    over_default_limit: set[str] = set()
    for rev in revisions:
        rev_id = rev.revision
        assert rev_id not in seen_ids
        seen_ids.add(rev_id)
        assert len(rev_id.encode("utf-8")) <= ALEMBIC_VERSION_NUM_LENGTH
        if len(rev_id.encode("utf-8")) > ALEMBIC_DEFAULT_VERSION_NUM_LENGTH:
            over_default_limit.add(rev_id)

    # Preserve legacy 34-char revision ID while blocking any new >32-char IDs.
    assert over_default_limit == LEGACY_LONG_REVISION_IDS

    # Ensure every ORM identifier fits PostgreSQL's 63-byte identifier limit.
    for table in Base.metadata.tables.values():
        assert len(table.name.encode("utf-8")) <= 63
        for col in table.columns:
            assert len(col.name.encode("utf-8")) <= 63
        for constraint in table.constraints:
            if constraint.name is not None:
                assert len(constraint.name.encode("utf-8")) <= 63
        for index in table.indexes:
            if index.name is not None:
                assert len(index.name.encode("utf-8")) <= 63


@pytest.mark.unit
def test_ensure_alembic_version_column_handles_postgresql_states(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class _FakeDialect:
        def __init__(self, name: str) -> None:
            self.name = name

    class _FakeConnection:
        def __init__(self, dialect_name: str) -> None:
            self.dialect = _FakeDialect(dialect_name)
            self.statements: list[str] = []

        def execute(self, statement: object) -> None:
            self.statements.append(str(statement))

    class _FakeInspector:
        def __init__(self, has_tbl: bool, col_type: object) -> None:
            self._has_tbl = has_tbl
            self._col_type = col_type

        def has_table(self, name: str) -> bool:
            assert name == "alembic_version"
            return self._has_tbl

        def get_columns(self, name: str) -> list[dict[str, object]]:
            assert name == "alembic_version"
            return [{"name": "version_num", "type": self._col_type}]

    # 1. Non-PostgreSQL dialect is a no-op.
    sqlite_conn = _FakeConnection("sqlite")
    ensure_alembic_version_column(sqlite_conn)  # type: ignore[arg-type]
    assert sqlite_conn.statements == []

    # 2. Fresh PostgreSQL DB creates alembic_version with VARCHAR(128).
    monkeypatch.setattr(
        "app.database.migrations.inspect",
        lambda _conn: _FakeInspector(False, String(32)),
    )
    fresh_pg = _FakeConnection("postgresql")
    ensure_alembic_version_column(fresh_pg)  # type: ignore[arg-type]
    assert len(fresh_pg.statements) == 1
    assert "CREATE TABLE alembic_version" in fresh_pg.statements[0]
    assert "VARCHAR(128)" in fresh_pg.statements[0]

    # 3. Existing PostgreSQL DB at VARCHAR(32) is widened without dropping data.
    monkeypatch.setattr(
        "app.database.migrations.inspect",
        lambda _conn: _FakeInspector(True, String(32)),
    )
    narrow_pg = _FakeConnection("postgresql")
    ensure_alembic_version_column(narrow_pg)  # type: ignore[arg-type]
    assert len(narrow_pg.statements) == 1
    assert (
        "ALTER TABLE alembic_version ALTER COLUMN version_num TYPE VARCHAR(128)"
        in (narrow_pg.statements[0])
    )

    # 4. Already widened VARCHAR(128) is an idempotent no-op.
    monkeypatch.setattr(
        "app.database.migrations.inspect",
        lambda _conn: _FakeInspector(True, String(128)),
    )
    wide_pg = _FakeConnection("postgresql")
    ensure_alembic_version_column(wide_pg)  # type: ignore[arg-type]
    assert wide_pg.statements == []

    # 5. Unbounded TEXT column is left untouched.
    monkeypatch.setattr(
        "app.database.migrations.inspect",
        lambda _conn: _FakeInspector(True, Text()),
    )
    text_pg = _FakeConnection("postgresql")
    ensure_alembic_version_column(text_pg)  # type: ignore[arg-type]
    assert text_pg.statements == []
