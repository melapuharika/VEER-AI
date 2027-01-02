"""Integration tests for Phase 3 session management and user activity feed APIs."""

from __future__ import annotations

import pytest
from app.core.constants import CSRF_HEADER_NAME
from fastapi import FastAPI
from fastapi.testclient import TestClient
from tests.conftest import DEFAULT_ALLOWED_ORIGIN, fetch_csrf_token, register_user


def _login(client: TestClient, email: str, password: str) -> str:
    csrf = fetch_csrf_token(client)
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert resp.status_code == 200, resp.text
    return str(resp.json()["csrf_token"])


@pytest.mark.integration
def test_list_sessions_revoke_others_and_revoke_single(app: FastAPI) -> None:
    with TestClient(app) as client1, TestClient(app) as client2, TestClient(app) as client3:
        register_user(client1, email="multisess@example.com", password="MultiStrong!2026")
        _login(client2, "multisess@example.com", "MultiStrong!2026")
        csrf3 = _login(client3, "multisess@example.com", "MultiStrong!2026")

        listed = client3.get("/api/v1/auth/sessions")
        assert listed.status_code == 200
        body = listed.json()
        assert body["total"] == 3
        assert sum(1 for item in body["items"] if item["is_current"]) == 1

        # Revoke all sibling sessions while keeping caller active.
        rev_others = client3.post(
            "/api/v1/auth/sessions/revoke-others",
            headers={CSRF_HEADER_NAME: csrf3, "Origin": DEFAULT_ALLOWED_ORIGIN},
        )
        assert rev_others.status_code == 200
        assert rev_others.json()["revoked_count"] == 2

        assert client1.get("/api/v1/auth/me").status_code == 401
        assert client2.get("/api/v1/auth/me").status_code == 401
        assert client3.get("/api/v1/auth/me").status_code == 200

        # Active list now has only 1 session; include_revoked shows all 3.
        assert client3.get("/api/v1/auth/sessions").json()["total"] == 1
        assert client3.get("/api/v1/auth/sessions?include_revoked=true").json()["total"] == 3

        # Revoking current session by ID clears access immediately.
        current_id = client3.get("/api/v1/auth/sessions").json()["items"][0]["id"]
        rev_self = client3.delete(
            f"/api/v1/auth/sessions/{current_id}",
            headers={CSRF_HEADER_NAME: csrf3, "Origin": DEFAULT_ALLOWED_ORIGIN},
        )
        assert rev_self.status_code == 200
        assert client3.get("/api/v1/auth/me").status_code == 401


@pytest.mark.integration
def test_activity_feed_pagination_and_filtering(client: TestClient) -> None:
    _, csrf = register_user(client, email="activity@example.com", display_name="Activity User")

    client.patch(
        "/api/v1/users/me",
        json={"display_name": "Activity Updated"},
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    client.post(
        "/api/v1/users/me/consents",
        json={"consent_type": "health_data_notice", "policy_version": "1.0.0", "granted": True},
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )

    page1 = client.get("/api/v1/users/me/activity?page=1&page_size=2")
    assert page1.status_code == 200
    body = page1.json()
    assert body["total"] >= 3
    assert len(body["items"]) == 2
    assert body["total_pages"] >= 2

    filtered = client.get("/api/v1/users/me/activity?event_type=user.profile.updated")
    assert filtered.status_code == 200
    items = filtered.json()["items"]
    assert len(items) == 1
    assert items[0]["event_type"] == "user.profile.updated"
    assert items[0]["outcome"] == "success"

    # Bounds validation rejects invalid page size.
    assert client.get("/api/v1/users/me/activity?page_size=500").status_code == 422
    assert client.get("/api/v1/users/me/activity?outcome=invalid").status_code == 422
