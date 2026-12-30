"""Unit tests for environment configuration and production security invariants."""

from __future__ import annotations

import pytest
from app.core.config import Settings
from pydantic import ValidationError

STRONG_SESSION_SECRET = "a9F3kL8pQ2rT6vX0yZ4bN7mC1dH5jW8sG2eU6iO9"
STRONG_CSRF_SECRET = "z1Y5xW9vU3tS7rQ2pO6nM0lK4jI8hG2fE6dC0bA4"
STRONG_PROD_DB = "postgresql+psycopg://veer_prod:SuperStrong!DB%23Pass99@db.internal:5432/veer_ai"


@pytest.mark.unit
def test_valid_production_configuration() -> None:
    cfg = Settings(
        environment="production",
        debug=False,
        database_url=STRONG_PROD_DB,
        session_secret_key=STRONG_SESSION_SECRET,
        csrf_secret_key=STRONG_CSRF_SECRET,
        session_cookie_secure=True,
        session_cookie_name="__Host-veer_session",
        session_cookie_domain="",
        allowed_origins="https://app.veer-ai.example",
        trusted_hosts="app.veer-ai.example",
    )
    assert cfg.docs_enabled is False
    assert cfg.effective_hsts_enabled is True
    assert cfg.session_cookie_domain is None


@pytest.mark.unit
@pytest.mark.parametrize(
    "overrides",
    [
        {"debug": True},
        {"session_cookie_secure": False},
        {"db_echo": True},
        {"database_url": "sqlite+pysqlite:///tmp/prod.db"},
        {"database_url": "postgresql+psycopg://veer:postgres@db:5432/veer_ai"},
        {"session_secret_key": "dev-only-session-secret-replace-with-64-hex-chars"},
        {"csrf_secret_key": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"},
        {"allowed_origins": "http://app.veer-ai.example"},
        {"allowed_origins": "*"},
        {"trusted_hosts": "app.veer-ai.example,testserver"},
        {"session_cookie_name": "__Host-veer_session", "session_cookie_domain": "veer-ai.example"},
    ],
)
def test_production_rejects_insecure_configurations(overrides: dict[str, object]) -> None:
    params: dict[str, object] = {
        "environment": "production",
        "debug": False,
        "database_url": STRONG_PROD_DB,
        "session_secret_key": STRONG_SESSION_SECRET,
        "csrf_secret_key": STRONG_CSRF_SECRET,
        "session_cookie_secure": True,
        "allowed_origins": "https://app.veer-ai.example",
        "trusted_hosts": "app.veer-ai.example",
    }
    params.update(overrides)
    with pytest.raises(ValidationError):
        Settings(**params)  # type: ignore[arg-type]


@pytest.mark.unit
def test_rejects_identical_session_and_csrf_secrets() -> None:
    with pytest.raises(ValidationError):
        Settings(
            environment="development",
            session_secret_key=STRONG_SESSION_SECRET,
            csrf_secret_key=STRONG_SESSION_SECRET,
        )


@pytest.mark.unit
def test_rejects_wildcard_cors_in_all_environments() -> None:
    with pytest.raises(ValidationError):
        Settings(environment="development", allowed_origins="https://*.example.com")


@pytest.mark.unit
def test_rejects_samesite_none_without_secure() -> None:
    with pytest.raises(ValidationError):
        Settings(
            environment="development",
            session_cookie_samesite="none",
            session_cookie_secure=False,
        )


@pytest.mark.unit
def test_rejects_idle_ttl_greater_than_absolute_ttl() -> None:
    with pytest.raises(ValidationError):
        Settings(
            environment="development",
            session_absolute_ttl_seconds=600,
            session_idle_ttl_seconds=1200,
        )
