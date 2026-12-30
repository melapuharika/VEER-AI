"""Integration tests covering registration, login, session lifecycle, profile, and consents."""

from __future__ import annotations

from datetime import timedelta

import pytest
from app.core.constants import CSRF_HEADER_NAME
from app.database.base import utc_now
from app.models.session import UserSession
from app.models.user import User
from app.security.session import hash_session_token
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session
from tests.conftest import DEFAULT_ALLOWED_ORIGIN, fetch_csrf_token, register_user


@pytest.mark.integration
def test_register_me_logout_and_revoked_session_rejected(
    client: TestClient,
    db_session: Session,
) -> None:
    reg_body, csrf_token = register_user(client, email="Alice@Example.com", display_name="Alice")
    user_data = reg_body["user"]
    assert isinstance(user_data, dict)
    assert user_data["email"] == "alice@example.com"
    assert user_data["role"] == "user"
    assert "password_hash" not in user_data

    # Authenticated /auth/me succeeds.
    me_resp = client.get("/api/v1/auth/me")
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "alice@example.com"

    # Initial consents were persisted on registration.
    consents_resp = client.get("/api/v1/users/me/consents")
    assert consents_resp.status_code == 200
    consent_types = {row["consent_type"] for row in consents_resp.json()}
    assert consent_types == {"terms_of_service", "privacy_policy", "ai_disclaimer"}

    # Capture raw session token to verify replay fails after logout.
    raw_session_token = client.cookies.get("veer_session")
    assert raw_session_token is not None

    # Logout revokes session and clears cookies.
    logout_resp = client.post(
        "/api/v1/auth/logout",
        headers={CSRF_HEADER_NAME: csrf_token, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert logout_resp.status_code == 200

    assert client.get("/api/v1/auth/me").status_code == 401

    # Replaying the revoked raw token must be denied.
    client.cookies.set("veer_session", raw_session_token)
    assert client.get("/api/v1/auth/me").status_code == 401

    # DB record shows revoked_at timestamp and reason.
    token_hash = hash_session_token(client.app.state.settings, raw_session_token)  # type: ignore[attr-defined]
    sess = db_session.execute(
        select(UserSession).where(UserSession.session_token_hash == token_hash)
    ).scalar_one()
    assert sess.revoked_at is not None
    assert sess.revocation_reason == "user_logout"


@pytest.mark.integration
def test_duplicate_account_registration_rejected(client: TestClient) -> None:
    register_user(client, email="dup@example.com")
    csrf = fetch_csrf_token(client)
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": "DUP@example.com",
            "password": "AnotherStrong!2026",
            "display_name": "Duplicate",
            "accept_terms": True,
            "accept_privacy": True,
            "acknowledge_ai_disclaimer": True,
        },
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert resp.status_code == 409
    assert resp.json()["error"]["code"] == "email_already_exists"


@pytest.mark.integration
def test_login_invalid_and_valid_and_session_rotation(
    client: TestClient,
    db_session: Session,
) -> None:
    register_user(client, email="bob@example.com", password="BobStrong!2026")
    old_token = client.cookies.get("veer_session")
    assert old_token is not None

    csrf = fetch_csrf_token(client)

    # Wrong password rejected with generic error.
    bad_pw = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "WrongPassword!99"},
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert bad_pw.status_code == 401
    assert bad_pw.json()["error"]["code"] == "invalid_credentials"

    # Unknown email returns identical error code & message.
    unknown = client.post(
        "/api/v1/auth/login",
        json={"email": "nobody@example.com", "password": "WrongPassword!99"},
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert unknown.status_code == 401
    assert unknown.json()["error"]["code"] == "invalid_credentials"
    assert unknown.json()["error"]["message"] == bad_pw.json()["error"]["message"]

    # Valid login succeeds and rotates session token.
    ok_login = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "BobStrong!2026"},
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert ok_login.status_code == 200
    new_token = client.cookies.get("veer_session")
    assert new_token is not None
    assert new_token != old_token

    old_hash = hash_session_token(client.app.state.settings, old_token)  # type: ignore[attr-defined]
    old_session = db_session.execute(
        select(UserSession).where(UserSession.session_token_hash == old_hash)
    ).scalar_one()
    assert old_session.revoked_at is not None
    assert old_session.revocation_reason == "rotated_on_login"


@pytest.mark.integration
def test_expired_and_inactive_accounts_rejected(client: TestClient, db_session: Session) -> None:
    register_user(client, email="exp@example.com")
    raw_token = client.cookies.get("veer_session")
    assert raw_token is not None

    token_hash = hash_session_token(client.app.state.settings, raw_token)  # type: ignore[attr-defined]
    sess = db_session.execute(
        select(UserSession).where(UserSession.session_token_hash == token_hash)
    ).scalar_one()
    sess.idle_expires_at = utc_now() - timedelta(minutes=5)
    db_session.commit()

    assert client.get("/api/v1/auth/me").status_code == 401

    # Inactive user cannot log in.
    user = db_session.execute(select(User).where(User.email == "exp@example.com")).scalar_one()
    user.is_active = False
    db_session.commit()

    csrf = fetch_csrf_token(client)
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "exp@example.com", "password": "StrongPass!2026"},
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert resp.status_code == 401


@pytest.mark.integration
def test_profile_update_and_append_only_consent(client: TestClient) -> None:
    _, csrf = register_user(client, email="pref@example.com", display_name="Initial Name")

    patch_resp = client.patch(
        "/api/v1/users/me",
        json={
            "display_name": "Updated Name",
            "preferred_language": "en-US",
            "timezone": "Asia/Kolkata",
        },
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert patch_resp.status_code == 200
    profile = patch_resp.json()["profile"]
    assert profile["display_name"] == "Updated Name"
    assert profile["preferred_language"] == "en-US"
    assert profile["timezone"] == "Asia/Kolkata"

    consent_resp = client.post(
        "/api/v1/users/me/consents",
        json={
            "consent_type": "health_data_notice",
            "policy_version": "1.0.0",
            "granted": True,
        },
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert consent_resp.status_code == 201
    assert consent_resp.json()["consent_type"] == "health_data_notice"

    all_consents = client.get("/api/v1/users/me/consents").json()
    assert len(all_consents) == 4
