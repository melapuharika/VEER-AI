"""Integration & security tests for Task 3.5 account deactivation and data export."""

from __future__ import annotations

from datetime import timedelta

import pytest
from alembic import command
from alembic.config import Config
from app.core.constants import CSRF_HEADER_NAME
from app.database.base import utc_now
from app.models.audit import AuditEvent
from app.models.data_export import DataExport
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select
from tests.conftest import BACKEND_ROOT, DEFAULT_ALLOWED_ORIGIN, fetch_csrf_token, register_user


@pytest.mark.security
def test_data_export_content_ownership_expiry_and_delete(app: FastAPI) -> None:
    with TestClient(app) as client_a, TestClient(app) as client_b:
        _, csrf_a = register_user(client_a, email="expa@example.com", password="ExportStrong!2026")
        register_user(client_b, email="expb@example.com", password="ExportStrong!2026")
        headers_a = {CSRF_HEADER_NAME: csrf_a, "Origin": DEFAULT_ALLOWED_ORIGIN}

        created = client_a.post("/api/v1/users/me/export", headers=headers_a)
        assert created.status_code == 201
        export_id = created.json()["id"]
        assert created.json()["format"] == "json"
        assert created.json()["status"] == "ready"

        # Cross-user download & delete denied with 404.
        assert client_b.get(f"/api/v1/users/me/export/{export_id}").status_code == 404

        # Authorized download contains authorized data and excludes secrets/hashes.
        dl = client_a.get(f"/api/v1/users/me/export/{export_id}")
        assert dl.status_code == 200
        assert "attachment;" in dl.headers["content-disposition"]
        assert dl.headers["cache-control"] == "no-store"
        raw = dl.text
        assert "expa@example.com" in raw
        assert "expb@example.com" not in raw
        assert "password_hash" not in raw
        assert "session_token_hash" not in raw
        assert "csrf_token_hash" not in raw
        assert "ip_address_hash" not in raw
        assert "argon2" not in raw.lower()

        # Expired export scrubbed and returns 410 Gone.
        db = app.state.session_factory()
        try:
            row = db.execute(select(DataExport)).scalar_one()
            row.expires_at = utc_now() - timedelta(minutes=1)
            db.commit()
        finally:
            db.close()

        expired = client_a.get(f"/api/v1/users/me/export/{export_id}")
        assert expired.status_code == 410

        # Manual early delete succeeds.
        deleted = client_a.delete(f"/api/v1/users/me/export/{export_id}", headers=headers_a)
        assert deleted.status_code == 200
        assert client_a.get(f"/api/v1/users/me/export/{export_id}").status_code == 404


@pytest.mark.security
def test_account_deactivation_requires_password_confirm_and_preserves_audit(
    app: FastAPI,
) -> None:
    with TestClient(app) as client:
        _, csrf = register_user(client, email="deact@example.com", password="L8#vK2mQ9xT4rW")
        headers = {CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN}

        # confirm=false rejected by Pydantic schema.
        assert (
            client.post(
                "/api/v1/users/me/deactivate",
                json={"current_password": "L8#vK2mQ9xT4rW", "confirm": False},
                headers=headers,
            ).status_code
            == 422
        )

        # Wrong password rejected.
        assert (
            client.post(
                "/api/v1/users/me/deactivate",
                json={"current_password": "WrongPassword!99", "confirm": True},
                headers=headers,
            ).status_code
            == 401
        )

        # Valid deactivation revokes sessions and blocks future login.
        ok = client.post(
            "/api/v1/users/me/deactivate",
            json={
                "current_password": "L8#vK2mQ9xT4rW",
                "confirm": True,
                "reason": "Testing lifecycle",
            },
            headers=headers,
        )
        assert ok.status_code == 200
        assert client.get("/api/v1/auth/me").status_code == 401

        csrf_new = fetch_csrf_token(client)
        relogin = client.post(
            "/api/v1/auth/login",
            json={"email": "deact@example.com", "password": "L8#vK2mQ9xT4rW"},
            headers={CSRF_HEADER_NAME: csrf_new, "Origin": DEFAULT_ALLOWED_ORIGIN},
        )
        assert relogin.status_code == 401

        # Audit history preserved.
        db = app.state.session_factory()
        try:
            evts = list(
                db.execute(
                    select(AuditEvent).where(AuditEvent.event_type == "user.account.deactivated")
                )
                .scalars()
                .all()
            )
            assert any(e.outcome == "success" for e in evts)
        finally:
            db.close()


@pytest.mark.integration
def test_migration_0004_cycle(database_url: str) -> None:
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(cfg, "0004_account_lifecycle_and_exports")
    engine = create_engine(database_url)
    try:
        assert "data_exports" in inspect(engine).get_table_names()
        user_cols = {col["name"] for col in inspect(engine).get_columns("users")}
        assert {"deactivated_at", "deactivation_reason"}.issubset(user_cols)

        command.downgrade(cfg, "0003_verification_tokens")
        assert "data_exports" not in inspect(engine).get_table_names()
        command.upgrade(cfg, "0004_account_lifecycle_and_exports")
        assert "data_exports" in inspect(engine).get_table_names()
    finally:
        engine.dispose()
