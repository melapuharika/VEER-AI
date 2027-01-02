"""Security tests for Phase 3 session management and activity feed endpoints."""

from __future__ import annotations

import pytest
from app.core.constants import CSRF_HEADER_NAME
from fastapi import FastAPI
from fastapi.testclient import TestClient
from tests.conftest import DEFAULT_ALLOWED_ORIGIN, register_user


@pytest.mark.security
def test_sessions_and_activity_require_auth_and_csrf(client: TestClient) -> None:
    assert client.get("/api/v1/auth/sessions").status_code == 401
    assert client.get("/api/v1/users/me/activity").status_code == 401
    assert client.post("/api/v1/auth/sessions/revoke-others").status_code == 401

    register_user(client, email="csrf3@example.com")
    missing_csrf = client.post(
        "/api/v1/auth/sessions/revoke-others",
        headers={"Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert missing_csrf.status_code == 403
    assert missing_csrf.json()["error"]["code"] == "csrf_failed"


@pytest.mark.security
def test_cross_user_isolation_and_no_sensitive_fields_exposed(app: FastAPI) -> None:
    with TestClient(app) as client_a, TestClient(app) as client_b:
        _, csrf_a = register_user(client_a, email="sec_a@example.com")
        register_user(client_b, email="sec_b@example.com")

        sessions_b = client_b.get("/api/v1/auth/sessions")
        assert sessions_b.status_code == 200
        raw_b = sessions_b.text
        assert "session_token_hash" not in raw_b
        assert "csrf_token_hash" not in raw_b
        assert "ip_address_hash" not in raw_b
        raw_cookie_b = client_b.cookies.get("veer_session")
        assert raw_cookie_b is not None
        assert raw_cookie_b not in raw_b

        session_b_id = sessions_b.json()["items"][0]["id"]

        # Cross-user revoke must return 404 (no enumeration oracle) and leave B active.
        cross_del = client_a.delete(
            f"/api/v1/auth/sessions/{session_b_id}",
            headers={CSRF_HEADER_NAME: csrf_a, "Origin": DEFAULT_ALLOWED_ORIGIN},
        )
        assert cross_del.status_code == 404
        assert client_b.get("/api/v1/auth/me").status_code == 200

        # Activity feed never leaks IP hashes or another user's events.
        act_a = client_a.get("/api/v1/users/me/activity")
        assert act_a.status_code == 200
        assert "ip_address_hash" not in act_a.text
        assert client_b.get("/api/v1/users/me/activity").json()["total"] == 1
