"""Integration and security tests for paginated consent history (Phase 3 Task 3.4)."""

from __future__ import annotations

import pytest
from app.core.constants import CSRF_HEADER_NAME
from fastapi import FastAPI
from fastapi.testclient import TestClient
from tests.conftest import DEFAULT_ALLOWED_ORIGIN, register_user


@pytest.mark.integration
def test_paginated_consent_history_and_immutable_append(client: TestClient) -> None:
    assert client.get("/api/v1/users/me/consents/history").status_code == 401

    _, csrf = register_user(client, email="consenthist@example.com")
    headers = {CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN}

    # Grant, withdraw, and re-grant optional notice (all rows must remain preserved).
    for granted in (True, False, True):
        resp = client.post(
            "/api/v1/users/me/consents",
            json={
                "consent_type": "health_data_notice",
                "policy_version": "1.0.0",
                "granted": granted,
            },
            headers=headers,
        )
        assert resp.status_code == 201

    # Existing list contract remains intact.
    legacy = client.get("/api/v1/users/me/consents")
    assert legacy.status_code == 200
    assert len(legacy.json()) == 6

    # Paginated history metadata & ordering.
    p1 = client.get("/api/v1/users/me/consents/history?page=1&page_size=4")
    assert p1.status_code == 200
    b1 = p1.json()
    assert b1["total"] == 6
    assert b1["total_pages"] == 2
    assert len(b1["items"]) == 4

    # Filtering by consent_type & granted status.
    filtered = client.get(
        "/api/v1/users/me/consents/history?consent_type=health_data_notice&granted=false"
    )
    assert filtered.status_code == 200
    fbody = filtered.json()
    assert fbody["total"] == 1
    assert fbody["items"][0]["granted"] is False

    # Invalid consent type rejected.
    assert (
        client.get("/api/v1/users/me/consents/history?consent_type=invalid_policy").status_code
        == 422
    )
    assert client.get("/api/v1/users/me/consents/history?page_size=250").status_code == 422


@pytest.mark.security
def test_consent_history_cross_user_isolation(app: FastAPI) -> None:
    with TestClient(app) as client_a, TestClient(app) as client_b:
        _, csrf_a = register_user(client_a, email="cha@example.com")
        register_user(client_b, email="chb@example.com")

        client_a.post(
            "/api/v1/users/me/consents",
            json={"consent_type": "health_data_notice", "policy_version": "1.0.0", "granted": True},
            headers={CSRF_HEADER_NAME: csrf_a, "Origin": DEFAULT_ALLOWED_ORIGIN},
        )
        assert client_a.get("/api/v1/users/me/consents/history").json()["total"] == 4
        assert client_b.get("/api/v1/users/me/consents/history").json()["total"] == 3
