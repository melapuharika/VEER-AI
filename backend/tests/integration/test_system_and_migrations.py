"""Integration tests for health, readiness, and Alembic migration reproducibility."""

from __future__ import annotations

import pytest
from alembic import command
from alembic.config import Config
from app.main import create_app
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect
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
    }
    try:
        tables_after_up = set(inspect(engine).get_table_names())
        assert expected_tables.issubset(tables_after_up)

        command.downgrade(cfg, "base")
        tables_after_down = set(inspect(engine).get_table_names())
        assert expected_tables.isdisjoint(tables_after_down)

        command.upgrade(cfg, "head")
        tables_after_reup = set(inspect(engine).get_table_names())
        assert expected_tables.issubset(tables_after_reup)
    finally:
        engine.dispose()
