"""Security control verification tests."""

from __future__ import annotations

import logging

import pytest
from app.core.constants import CSRF_HEADER_NAME
from app.core.rate_limit import InMemorySlidingWindowRateLimiter
from app.main import create_app
from app.models.audit import AuditEvent
from app.models.session import UserSession
from app.security.dependencies import require_role
from app.services.audit_service import sanitize_audit_metadata
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from tests.conftest import (
    DEFAULT_ALLOWED_ORIGIN,
    fetch_csrf_token,
    make_test_settings,
    register_user,
)


@pytest.mark.security
def test_raw_session_token_never_stored_in_database(
    client: TestClient,
    db_session: Session,
) -> None:
    register_user(client, email="hashcheck@example.com")
    raw_session_token = client.cookies.get("veer_session")
    assert raw_session_token is not None

    sessions = list(db_session.execute(select(UserSession)).scalars().all())
    assert len(sessions) == 1
    assert sessions[0].session_token_hash != raw_session_token
    assert len(sessions[0].session_token_hash) == 64


@pytest.mark.security
def test_cookie_and_security_headers(client: TestClient) -> None:
    csrf = fetch_csrf_token(client)
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "headers@example.com",
            "password": "K9!mP4vX2rQ8tL",
            "display_name": "Headers User",
            "accept_terms": True,
            "accept_privacy": True,
            "acknowledge_ai_disclaimer": True,
        },
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert resp.status_code == 201

    set_cookies = resp.headers.get_list("set-cookie")
    session_cookie_hdr = next(c for c in set_cookies if c.startswith("veer_session="))
    lower_cookie = session_cookie_hdr.lower()
    assert "httponly" in lower_cookie
    assert "samesite=lax" in lower_cookie
    assert "path=/" in lower_cookie
    assert "max-age=" in lower_cookie

    assert resp.headers["x-content-type-options"] == "nosniff"
    assert resp.headers["x-frame-options"] == "DENY"
    assert resp.headers["referrer-policy"] == "no-referrer"
    assert "default-src 'none'" in resp.headers["content-security-policy"]
    assert resp.headers["cache-control"] == "no-store"
    assert "x-request-id" in resp.headers


@pytest.mark.security
def test_production_cookie_sets_secure_and_hsts(migrated_database_url: str) -> None:
    # Verify SecurityHeadersMiddleware applies HSTS and Secure cookie flag when enabled.
    settings = make_test_settings(
        migrated_database_url,
        session_cookie_secure=True,
        hsts_enabled=True,
        allowed_origins="https://app.veer-ai.example",
    )
    app = create_app(settings)
    with TestClient(app, base_url="https://testserver") as c:
        csrf_resp = c.get("/api/v1/auth/csrf")
        assert csrf_resp.status_code == 200
        assert "strict-transport-security" in csrf_resp.headers
        csrf = csrf_resp.json()["csrf_token"]

        reg = c.post(
            "/api/v1/auth/register",
            json={
                "email": "secure@example.com",
                "password": "Z7#qW3nB6yM1pR",
                "display_name": "Secure User",
                "accept_terms": True,
                "accept_privacy": True,
                "acknowledge_ai_disclaimer": True,
            },
            headers={CSRF_HEADER_NAME: csrf, "Origin": "https://app.veer-ai.example"},
        )
        assert reg.status_code == 201
        session_cookie = next(
            h for h in reg.headers.get_list("set-cookie") if h.startswith("veer_session=")
        )
        assert "secure" in session_cookie.lower()
    app.state.engine.dispose()


@pytest.mark.security
def test_csrf_protections_enforce_origin_cookie_signature_and_session_binding(
    client: TestClient,
) -> None:
    # Missing CSRF header rejected on register.
    missing = client.post(
        "/api/v1/auth/register",
        json={
            "email": "nocsrf@example.com",
            "password": "StrongPass!2026",
            "display_name": "No CSRF",
            "accept_terms": True,
            "accept_privacy": True,
            "acknowledge_ai_disclaimer": True,
        },
        headers={"Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert missing.status_code == 403
    assert missing.json()["error"]["code"] == "csrf_failed"

    # Untrusted origin rejected even with valid CSRF token.
    valid_csrf = fetch_csrf_token(client)
    bad_origin = client.post(
        "/api/v1/auth/register",
        json={
            "email": "badorigin@example.com",
            "password": "StrongPass!2026",
            "display_name": "Bad Origin",
            "accept_terms": True,
            "accept_privacy": True,
            "acknowledge_ai_disclaimer": True,
        },
        headers={CSRF_HEADER_NAME: valid_csrf, "Origin": "https://evil.example"},
    )
    assert bad_origin.status_code == 403
    assert bad_origin.json()["error"]["code"] == "csrf_failed"

    # Forged signature rejected even when cookie matches header.
    forged = "a" * 32 + "." + "0" * 64
    client.cookies.set("veer_csrf", forged)
    forged_resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "forged@example.com",
            "password": "StrongPass!2026",
            "display_name": "Forged",
            "accept_terms": True,
            "accept_privacy": True,
            "acknowledge_ai_disclaimer": True,
        },
        headers={CSRF_HEADER_NAME: forged, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert forged_resp.status_code == 403

    # Clear manual cookie to avoid httpx duplicate cookie entries before legitimate registration.
    client.cookies.delete("veer_csrf")
    _, _active_csrf = register_user(client, email="bound@example.com")
    # Force a validly signed but different CSRF token.
    client.cookies.set("veer_csrf", valid_csrf)
    cross_logout = client.post(
        "/api/v1/auth/logout",
        headers={CSRF_HEADER_NAME: valid_csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert cross_logout.status_code == 403
    assert cross_logout.json()["error"]["code"] == "csrf_failed"


@pytest.mark.security
def test_unauthorized_and_cross_user_isolation(app: FastAPI) -> None:
    with TestClient(app) as client_a, TestClient(app) as client_b:
        assert client_a.get("/api/v1/auth/me").status_code == 401
        assert client_a.get("/api/v1/users/me").status_code == 401
        assert client_a.get("/api/v1/users/me/consents").status_code == 401

        body_a, csrf_a = register_user(client_a, email="usera@example.com", display_name="User A")
        body_b, csrf_b = register_user(client_b, email="userb@example.com", display_name="User B")

        user_a_id = body_a["user"]["id"]  # type: ignore[index]
        user_b_id = body_b["user"]["id"]  # type: ignore[index]
        assert user_a_id != user_b_id

        # Attempt to inject another user's ID (must be rejected by extra="forbid").
        tamper = client_a.patch(
            "/api/v1/users/me",
            json={"user_id": user_b_id, "display_name": "Hacked"},
            headers={CSRF_HEADER_NAME: csrf_a, "Origin": DEFAULT_ALLOWED_ORIGIN},
        )
        assert tamper.status_code == 422

        # User B's profile and consents remain isolated from User A.
        client_a.post(
            "/api/v1/users/me/consents",
            json={"consent_type": "health_data_notice", "policy_version": "1.0.0", "granted": True},
            headers={CSRF_HEADER_NAME: csrf_a, "Origin": DEFAULT_ALLOWED_ORIGIN},
        )
        assert len(client_a.get("/api/v1/users/me/consents").json()) == 4
        assert len(client_b.get("/api/v1/users/me/consents").json()) == 3
        assert client_b.get("/api/v1/users/me").json()["profile"]["display_name"] == "User B"

        # Cleanly sign out User B.
        assert (
            client_b.post(
                "/api/v1/auth/logout",
                headers={CSRF_HEADER_NAME: csrf_b, "Origin": DEFAULT_ALLOWED_ORIGIN},
            ).status_code
            == 200
        )


@pytest.mark.security
def test_role_based_authorization_denies_standard_user(app: FastAPI) -> None:
    @app.get("/api/v1/_test_admin_only", dependencies=[Depends(require_role("admin"))])
    def _admin_only() -> dict[str, str]:
        return {"status": "ok"}

    with TestClient(app) as client:
        register_user(client, email="regular@example.com")
        resp = client.get("/api/v1/_test_admin_only")
        assert resp.status_code == 403
        assert resp.json()["error"]["code"] == "forbidden"


@pytest.mark.security
def test_rate_limiting_enforced_with_retry_after(migrated_database_url: str) -> None:
    settings = make_test_settings(
        migrated_database_url,
        rate_limit_enabled=True,
        rate_limit_auth_login_per_minute=2,
    )
    app = create_app(settings, rate_limiter=InMemorySlidingWindowRateLimiter())
    with TestClient(app) as client:
        csrf = fetch_csrf_token(client)
        headers = {CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN}
        payload = {"email": "nobody@example.com", "password": "BadPassword!123"}

        assert client.post("/api/v1/auth/login", json=payload, headers=headers).status_code == 401
        assert client.post("/api/v1/auth/login", json=payload, headers=headers).status_code == 401

        limited = client.post("/api/v1/auth/login", json=payload, headers=headers)
        assert limited.status_code == 429
        assert "retry-after" in limited.headers
        assert limited.json()["error"]["code"] == "rate_limited"
    app.state.engine.dispose()


@pytest.mark.security
def test_cors_allows_configured_origin_and_denies_unknown(client: TestClient) -> None:
    allowed = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": DEFAULT_ALLOWED_ORIGIN,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": f"Content-Type,{CSRF_HEADER_NAME}",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == DEFAULT_ALLOWED_ORIGIN
    assert allowed.headers["access-control-allow-credentials"] == "true"

    denied = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "https://untrusted.example",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in denied.headers


@pytest.mark.security
def test_no_sensitive_data_in_logs_or_audit_events(
    client: TestClient,
    db_session: Session,
    caplog: pytest.LogCaptureFixture,
) -> None:
    secret_password = "UltraSecretPassword!999"
    with caplog.at_level(logging.INFO):
        register_user(client, email="audit@example.com", password=secret_password)

    combined_logs = "\n".join(rec.getMessage() for rec in caplog.records)
    assert secret_password not in combined_logs

    raw_cookie = client.cookies.get("veer_session")
    assert raw_cookie is not None
    assert raw_cookie not in combined_logs

    events = list(db_session.execute(select(AuditEvent)).scalars().all())
    assert len(events) >= 1
    for evt in events:
        serialized = str(evt.metadata_json)
        assert secret_password not in serialized
        assert raw_cookie not in serialized

    sanitized = sanitize_audit_metadata(
        {
            "password": "leak",
            "session_token": "leak",
            "clinical_note": "phi-should-be-dropped",
            "reason": "user_logout",
        }
    )
    assert sanitized == {"reason": "user_logout"}


@pytest.mark.security
def test_unexpected_exception_masks_internal_details(app: FastAPI) -> None:
    @app.get("/api/v1/_test_crash")
    def _crash() -> None:
        raise RuntimeError("secret-db-password-stack-trace")

    with TestClient(app, raise_server_exceptions=False) as client:
        resp = client.get("/api/v1/_test_crash")
        assert resp.status_code == 500
        text = resp.text
        assert "secret-db-password-stack-trace" not in text
        assert resp.json()["error"]["code"] == "internal_error"


@pytest.mark.security
def test_session_csrf_failure_records_audit_event(
    client: TestClient,
    db_session: Session,
) -> None:
    register_user(client, email="csrfaudit@example.com")
    resp = client.patch(
        "/api/v1/users/me",
        json={"display_name": "Should Fail"},
        headers={CSRF_HEADER_NAME: "wrong-token", "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert resp.status_code == 403
    events = list(
        db_session.execute(select(AuditEvent).where(AuditEvent.event_type == "auth.csrf.failed"))
        .scalars()
        .all()
    )
    assert len(events) == 1
    assert events[0].outcome == "denied"


@pytest.mark.security
def test_security_headers_present_on_trusted_host_and_cors_preflight(client: TestClient) -> None:
    bad_host = client.get("/api/v1/health", headers={"Host": "evil.example"})
    assert bad_host.status_code == 400
    assert bad_host.headers["x-content-type-options"] == "nosniff"
    assert bad_host.headers["x-frame-options"] == "DENY"

    preflight = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": DEFAULT_ALLOWED_ORIGIN,
            "Access-Control-Request-Method": "POST",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["x-content-type-options"] == "nosniff"
    assert preflight.headers["x-frame-options"] == "DENY"


@pytest.mark.security
def test_profile_patch_rejects_explicit_null_and_ignores_spoofed_xff(client: TestClient) -> None:
    _, csrf = register_user(client, email="nullcheck@example.com")
    resp = client.patch(
        "/api/v1/users/me",
        json={"display_name": None},
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert resp.status_code == 422

    # Confirm untrusted X-Forwarded-For does not override client IP resolution.
    from app.security.dependencies import get_client_ip
    from starlette.requests import Request

    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [(b"x-forwarded-for", b"203.0.113.99")],
        "client": ("198.51.100.10", 12345),
    }
    req = Request(scope)
    assert get_client_ip(req, client.app.state.settings) == "198.51.100.10"  # type: ignore[attr-defined]
