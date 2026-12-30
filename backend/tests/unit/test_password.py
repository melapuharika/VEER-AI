"""Unit tests for Argon2id password hashing and policy validation."""

from __future__ import annotations

import pytest
from app.core.config import Settings
from app.security.password import PasswordService, validate_password_policy


@pytest.mark.unit
def test_argon2id_hash_and_verify() -> None:
    settings = Settings(
        environment="test",
        argon2_time_cost=1,
        argon2_memory_cost=16384,
        argon2_parallelism=1,
    )
    svc = PasswordService(settings)
    plain = "SecureClinical!2026"
    digest = svc.hash_password(plain)

    assert digest.startswith("$argon2id$")
    assert plain not in digest
    assert svc.verify_password(plain, digest) is True
    assert svc.verify_password("WrongPassword!2026", digest) is False
    assert svc.verify_password(plain, "not-a-valid-hash") is False
    assert svc.needs_rehash(digest) is False
    # Dummy check must safely complete without raising.
    svc.verify_dummy("any-password-value")


@pytest.mark.unit
@pytest.mark.parametrize(
    ("password", "email", "should_pass"),
    [
        ("StrongPass!2026", "user@example.com", True),
        ("short1A!", "user@example.com", False),
        ("            ", "user@example.com", False),
        ("password1234", "user@example.com", False),
        ("aaaaaaaaaaaa", "user@example.com", False),
        ("lowercaseonlyletters", "user@example.com", False),
        ("HarikaStrong!2026", "harika@example.com", False),
    ],
)
def test_password_policy(password: str, email: str, should_pass: bool) -> None:
    errors = validate_password_policy(password, email=email)
    assert (len(errors) == 0) is should_pass
