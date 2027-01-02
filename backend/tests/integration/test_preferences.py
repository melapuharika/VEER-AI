"""Integration & security tests for persistent user preferences (Phase 3 Task 3.2)."""

from __future__ import annotations

import pytest
from alembic import command
from alembic.config import Config
from app.core.constants import CSRF_HEADER_NAME
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from tests.conftest import BACKEND_ROOT, DEFAULT_ALLOWED_ORIGIN, register_user


@pytest.mark.integration
def test_preferences_defaults_partial_update_and_validation(client: TestClient) -> None:
    assert client.get("/api/v1/users/me/preferences").status_code == 401

    _, csrf = register_user(client, email="prefs@example.com")
    defaults = client.get("/api/v1/users/me/preferences")
    assert defaults.status_code == 200
    body = defaults.json()
    assert body["date_format"] == "YYYY-MM-DD"
    assert body["theme"] == "system"
    assert body["reading_density"] == "comfortable"
    assert body["email_security_alerts"] is True
    assert body["email_product_updates"] is False

    # Partial update modifies only requested fields.
    patched = client.patch(
        "/api/v1/users/me/preferences",
        json={"theme": "light", "reading_density": "compact", "reduce_motion": True},
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert patched.status_code == 200
    pbody = patched.json()
    assert pbody["theme"] == "light"
    assert pbody["reading_density"] == "compact"
    assert pbody["reduce_motion"] is True
    assert pbody["date_format"] == "YYYY-MM-DD"

    # Reject explicit null, invalid enum, extra unknown field, and missing CSRF.
    assert (
        client.patch(
            "/api/v1/users/me/preferences",
            json={"theme": None},
            headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
        ).status_code
        == 422
    )
    assert (
        client.patch(
            "/api/v1/users/me/preferences",
            json={"theme": "neon"},
            headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
        ).status_code
        == 422
    )
    assert (
        client.patch(
            "/api/v1/users/me/preferences",
            json={"unexpected_key": True},
            headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
        ).status_code
        == 422
    )
    assert (
        client.patch(
            "/api/v1/users/me/preferences",
            json={"theme": "dark"},
            headers={"Origin": DEFAULT_ALLOWED_ORIGIN},
        ).status_code
        == 403
    )

    # Audit trail recorded preferences update.
    act = client.get("/api/v1/users/me/activity?event_type=user.preferences.updated").json()
    assert act["total"] == 1


@pytest.mark.security
def test_preferences_cross_user_isolation(app: FastAPI) -> None:
    with TestClient(app) as client_a, TestClient(app) as client_b:
        _, csrf_a = register_user(client_a, email="pa@example.com")
        register_user(client_b, email="pb@example.com")

        client_a.patch(
            "/api/v1/users/me/preferences",
            json={"theme": "dark", "email_product_updates": True},
            headers={CSRF_HEADER_NAME: csrf_a, "Origin": DEFAULT_ALLOWED_ORIGIN},
        )
        prefs_b = client_b.get("/api/v1/users/me/preferences").json()
        assert prefs_b["theme"] == "system"
        assert prefs_b["email_product_updates"] is False


@pytest.mark.integration
def test_migration_0002_preserves_existing_user(database_url: str) -> None:
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", database_url)

    command.upgrade(cfg, "0001_initial_foundation")
    engine = create_engine(database_url)
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO users (id, email, password_hash, is_active, is_verified, role) "
                    "VALUES (:id, :email, :password_hash, :is_active, :is_verified, :role)"
                ),
                {
                    "id": "00000000-0000-0000-0000-000000000001",
                    "email": "legacy@example.com",
                    "password_hash": "hash",
                    "is_active": True,
                    "is_verified": False,
                    "role": "user",
                },
            )
        command.upgrade(cfg, "0002_user_preferences")
        assert "user_preferences" in inspect(engine).get_table_names()

        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT email FROM users WHERE id = :id"),
                {"id": "00000000-0000-0000-0000-000000000001"},
            ).fetchone()
            assert row is not None and row[0] == "legacy@example.com"

        command.downgrade(cfg, "0001_initial_foundation")
        assert "user_preferences" not in inspect(engine).get_table_names()
        command.upgrade(cfg, "0002_user_preferences")
        assert "user_preferences" in inspect(engine).get_table_names()
    finally:
        engine.dispose()
