"""Integration & security tests for Task 3.3 credential lifecycle flows."""

from __future__ import annotations

from datetime import timedelta

import pytest
from alembic import command
from alembic.config import Config
from app.core.constants import CSRF_HEADER_NAME
from app.database.base import utc_now
from app.main import create_app
from app.models.verification_token import VerificationToken
from app.services.email_service import InMemoryEmailSink
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, select
from tests.conftest import (
    BACKEND_ROOT,
    DEFAULT_ALLOWED_ORIGIN,
    fetch_csrf_token,
    make_test_settings,
    register_user,
)


@pytest.mark.integration
def test_change_password_revokes_other_sessions_and_keeps_caller(
    migrated_database_url: str,
) -> None:
    app = create_app(make_test_settings(migrated_database_url))
    try:
        with TestClient(app) as c1, TestClient(app) as c2:
            register_user(c1, email="pwchange@example.com", password="OldPassword!2026")
            csrf2 = fetch_csrf_token(c2)
            login2 = c2.post(
                "/api/v1/auth/login",
                json={"email": "pwchange@example.com", "password": "OldPassword!2026"},
                headers={CSRF_HEADER_NAME: csrf2, "Origin": DEFAULT_ALLOWED_ORIGIN},
            )
            assert login2.status_code == 200
            csrf2_active = login2.json()["csrf_token"]

            # Wrong current password rejected.
            bad = c2.post(
                "/api/v1/auth/change-password",
                json={"current_password": "WrongPassword!99", "new_password": "NewStrong!2026"},
                headers={CSRF_HEADER_NAME: csrf2_active, "Origin": DEFAULT_ALLOWED_ORIGIN},
            )
            assert bad.status_code == 401

            # Same password rejected.
            same = c2.post(
                "/api/v1/auth/change-password",
                json={"current_password": "OldPassword!2026", "new_password": "OldPassword!2026"},
                headers={CSRF_HEADER_NAME: csrf2_active, "Origin": DEFAULT_ALLOWED_ORIGIN},
            )
            assert same.status_code == 422

            # Valid change revokes c1 while keeping c2 active.
            ok = c2.post(
                "/api/v1/auth/change-password",
                json={"current_password": "OldPassword!2026", "new_password": "NewStrong!2026"},
                headers={CSRF_HEADER_NAME: csrf2_active, "Origin": DEFAULT_ALLOWED_ORIGIN},
            )
            assert ok.status_code == 200
            assert ok.json()["revoked_count"] == 1
            assert c1.get("/api/v1/auth/me").status_code == 401
            assert c2.get("/api/v1/auth/me").status_code == 200
    finally:
        app.state.engine.dispose()


@pytest.mark.security
def test_email_verification_and_password_reset_security(migrated_database_url: str) -> None:
    sink = InMemoryEmailSink()
    app = create_app(make_test_settings(migrated_database_url), email_sender=sink)
    try:
        with TestClient(app) as client:
            _, csrf = register_user(client, email="verify@example.com", password="InitPass!2026")

            # Request email verification; raw token must NOT appear in response or DB.
            req_v = client.post(
                "/api/v1/auth/email/verification/request",
                headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
            )
            assert req_v.status_code == 200
            assert req_v.json()["delivered"] is True
            assert len(sink.sent) == 1
            raw_verify_tok = sink.sent[0].raw_token
            assert raw_verify_tok not in req_v.text

            db = app.state.session_factory()
            try:
                tok_row = db.execute(select(VerificationToken)).scalar_one()
                assert tok_row.token_hash != raw_verify_tok
                assert len(tok_row.token_hash) == 64
            finally:
                db.close()

            # Confirm succeeds once; replay fails.
            ok_v = client.post(
                "/api/v1/auth/email/verification/confirm",
                json={"token": raw_verify_tok},
                headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
            )
            assert ok_v.status_code == 200
            assert client.get("/api/v1/auth/me").json()["is_verified"] is True

            replay_v = client.post(
                "/api/v1/auth/email/verification/confirm",
                json={"token": raw_verify_tok},
                headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
            )
            assert replay_v.status_code == 422

            # Anti-enumeration on password reset request.
            pre_csrf = fetch_csrf_token(client)
            res_unknown = client.post(
                "/api/v1/auth/password/reset/request",
                json={"email": "missing@example.com"},
                headers={CSRF_HEADER_NAME: pre_csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
            )
            res_known = client.post(
                "/api/v1/auth/password/reset/request",
                json={"email": "verify@example.com"},
                headers={CSRF_HEADER_NAME: pre_csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
            )
            assert res_unknown.status_code == 200
            assert res_known.status_code == 200
            assert res_unknown.json() == res_known.json()
            assert len(sink.sent) == 2
            raw_reset_tok = sink.sent[1].raw_token

            # Expired token rejected.
            db = app.state.session_factory()
            try:
                reset_row = db.execute(
                    select(VerificationToken).where(VerificationToken.purpose == "password_reset")
                ).scalar_one()
                reset_row.expires_at = utc_now() - timedelta(minutes=1)
                db.commit()
            finally:
                db.close()

            exp_resp = client.post(
                "/api/v1/auth/password/reset/confirm",
                json={"token": raw_reset_tok, "new_password": "ResetStrong!2026"},
                headers={CSRF_HEADER_NAME: pre_csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
            )
            assert exp_resp.status_code == 422

            # Issue fresh reset token and confirm successfully (revokes all sessions).
            client.post(
                "/api/v1/auth/password/reset/request",
                json={"email": "verify@example.com"},
                headers={CSRF_HEADER_NAME: pre_csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
            )
            fresh_tok = sink.sent[-1].raw_token
            done = client.post(
                "/api/v1/auth/password/reset/confirm",
                json={"token": fresh_tok, "new_password": "ResetStrong!2026"},
                headers={CSRF_HEADER_NAME: pre_csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
            )
            assert done.status_code == 200
            assert client.get("/api/v1/auth/me").status_code == 401

            # New password works.
            csrf_new = fetch_csrf_token(client)
            login_new = client.post(
                "/api/v1/auth/login",
                json={"email": "verify@example.com", "password": "ResetStrong!2026"},
                headers={CSRF_HEADER_NAME: csrf_new, "Origin": DEFAULT_ALLOWED_ORIGIN},
            )
            assert login_new.status_code == 200
    finally:
        app.state.engine.dispose()


@pytest.mark.integration
def test_unconfigured_email_sender_reports_false_delivery(client: TestClient) -> None:
    _, csrf = register_user(client, email="nomail@example.com")
    resp = client.post(
        "/api/v1/auth/email/verification/request",
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert resp.status_code == 200
    assert resp.json()["delivered"] is False
    assert resp.json()["provider"] == "disabled"


@pytest.mark.integration
def test_migration_0003_cycle(database_url: str) -> None:
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", database_url)
    command.upgrade(cfg, "0003_verification_tokens")
    engine = create_engine(database_url)
    try:
        assert "verification_tokens" in inspect(engine).get_table_names()
        command.downgrade(cfg, "0002_user_preferences")
        assert "verification_tokens" not in inspect(engine).get_table_names()
        command.upgrade(cfg, "0003_verification_tokens")
        assert "verification_tokens" in inspect(engine).get_table_names()
    finally:
        engine.dispose()
