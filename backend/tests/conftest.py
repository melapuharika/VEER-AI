"""Shared pytest fixtures for VEER AI Phase 1 backend tests."""

from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from app.core.config import Settings, clear_settings_cache
from app.core.constants import CSRF_HEADER_NAME
from app.core.rate_limit import InMemorySlidingWindowRateLimiter
from app.main import create_app
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

BACKEND_ROOT = Path(__file__).resolve().parent.parent
TEST_SESSION_SECRET = "test-session-secret-0123456789abcdefghijklmnopqrstuvwxyz"
TEST_CSRF_SECRET = "test-csrf-secret-zyxwvutsrqponmlkjihgfedcba9876543210"
DEFAULT_ALLOWED_ORIGIN = "http://localhost:5173"


def _build_alembic_config(database_url: str) -> Config:
    cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_ROOT / "migrations"))
    cfg.set_main_option("sqlalchemy.url", database_url)
    return cfg


def make_test_settings(
    database_url: str,
    **overrides: object,
) -> Settings:
    base: dict[str, object] = {
        "environment": "test",
        "debug": False,
        "log_level": "INFO",
        "log_format": "json",
        "database_url": database_url,
        "session_secret_key": TEST_SESSION_SECRET,
        "csrf_secret_key": TEST_CSRF_SECRET,
        "session_cookie_name": "veer_session",
        "csrf_cookie_name": "veer_csrf",
        "session_cookie_secure": False,
        "session_cookie_samesite": "lax",
        "allowed_origins": DEFAULT_ALLOWED_ORIGIN,
        "trusted_hosts": "localhost,127.0.0.1,testserver",
        "rate_limit_enabled": True,
        "rate_limit_auth_register_per_minute": 50,
        "rate_limit_auth_login_per_minute": 50,
        "rate_limit_auth_csrf_per_minute": 200,
        "rate_limit_auth_logout_per_minute": 50,
        # Faster Argon2id parameters strictly for test execution speed.
        "argon2_time_cost": 1,
        "argon2_memory_cost": 16384,
        "argon2_parallelism": 1,
    }
    base.update(overrides)
    return Settings(**base)  # type: ignore[arg-type]


@pytest.fixture()
def database_url(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> str:
    """Use explicit TEST_DATABASE_URL/DATABASE_URL (PostgreSQL in CI) or isolated SQLite file."""
    env_url = os.environ.get("TEST_DATABASE_URL") or (
        os.environ.get("DATABASE_URL")
        if os.environ.get("DATABASE_URL", "").startswith("postgresql")
        else None
    )
    if env_url:
        monkeypatch.setenv("DATABASE_URL", env_url)
        return env_url

    sqlite_path = tmp_path / "veer_test.db"
    url = f"sqlite+pysqlite:///{sqlite_path.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", url)
    return url


@pytest.fixture()
def migrated_database_url(database_url: str) -> Generator[str, None, None]:
    """Run Alembic migrations cleanly before each test and clean tables afterward."""
    clear_settings_cache()
    cfg = _build_alembic_config(database_url)
    command.upgrade(cfg, "head")
    yield database_url
    clear_settings_cache()


@pytest.fixture()
def app(migrated_database_url: str) -> Generator[FastAPI, None, None]:
    settings = make_test_settings(migrated_database_url)
    limiter = InMemorySlidingWindowRateLimiter()
    test_app = create_app(settings, rate_limiter=limiter)

    # Clear tables between runs when reusing a persistent PostgreSQL database in CI.
    if not settings.is_sqlite:
        with test_app.state.engine.begin() as conn:
            conn.execute(
                text(
                    "TRUNCATE TABLE audit_events, consent_records, user_sessions, "
                    "user_profiles, users RESTART IDENTITY CASCADE"
                )
            )

    yield test_app
    test_app.state.engine.dispose()


@pytest.fixture()
def client(app: FastAPI) -> Generator[TestClient, None, None]:
    with TestClient(app, base_url="http://testserver") as test_client:
        yield test_client


@pytest.fixture()
def db_session(app: FastAPI) -> Generator[Session, None, None]:
    db: Session = app.state.session_factory()
    try:
        yield db
    finally:
        db.close()


def fetch_csrf_token(client: TestClient) -> str:
    resp = client.get("/api/v1/auth/csrf")
    assert resp.status_code == 200
    token = str(resp.json()["csrf_token"])
    assert token
    return token


def register_user(
    client: TestClient,
    *,
    email: str = "patient@example.com",
    password: str = "StrongPass!2026",
    display_name: str = "Test User",
) -> tuple[dict[str, object], str]:
    csrf = fetch_csrf_token(client)
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "display_name": display_name,
            "accept_terms": True,
            "accept_privacy": True,
            "acknowledge_ai_disclaimer": True,
        },
        headers={CSRF_HEADER_NAME: csrf, "Origin": DEFAULT_ALLOWED_ORIGIN},
    )
    assert resp.status_code == 201, resp.text
    body: dict[str, object] = resp.json()
    return body, str(body["csrf_token"])
