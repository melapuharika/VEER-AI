"""Argon2id password hashing and NIST-aligned password policy validation."""

from __future__ import annotations

import re

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.core.config import Settings

MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128

_COMMON_WEAK_PASSWORDS = frozenset(
    {
        "password1234",
        "password12345",
        "123456789012",
        "qwertyuiop12",
        "letmein12345",
        "welcome12345",
        "admin1234567",
        "changeme1234",
        "veerai123456",
    }
)

_UPPER_RE = re.compile(r"[A-Z]")
_LOWER_RE = re.compile(r"[a-z]")
_DIGIT_RE = re.compile(r"\d")
_SYMBOL_RE = re.compile(r"[^A-Za-z0-9\s]")


def build_password_hasher(settings: Settings) -> PasswordHasher:
    """Create an Argon2id PasswordHasher configured from runtime settings."""
    return PasswordHasher(
        time_cost=settings.argon2_time_cost,
        memory_cost=settings.argon2_memory_cost,
        parallelism=settings.argon2_parallelism,
        hash_len=32,
        salt_len=16,
        type=Type.ID,
    )


class PasswordService:
    """Handles password hashing, verification, rehashing, and timing equalization."""

    def __init__(self, settings: Settings) -> None:
        self._hasher = build_password_hasher(settings)
        # Pre-computed dummy hash prevents user-enumeration via timing side-channels.
        self._dummy_hash = self._hasher.hash("veer-ai-constant-time-dummy-value-never-used")

    def hash_password(self, plain_password: str) -> str:
        return self._hasher.hash(plain_password)

    def verify_password(self, plain_password: str, password_hash: str) -> bool:
        try:
            return bool(self._hasher.verify(password_hash, plain_password))
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return False

    def verify_dummy(self, plain_password: str) -> None:
        """Perform a full Argon2id verification against a dummy hash for unknown users."""
        try:
            self._hasher.verify(self._dummy_hash, plain_password)
        except (VerifyMismatchError, VerificationError, InvalidHashError):
            return

    def needs_rehash(self, password_hash: str) -> bool:
        try:
            return bool(self._hasher.check_needs_rehash(password_hash))
        except InvalidHashError:
            return True


def validate_password_policy(password: str, *, email: str | None = None) -> list[str]:
    """Validate password complexity and safety rules. Returns list of error messages."""
    errors: list[str] = []

    if len(password) < MIN_PASSWORD_LENGTH:
        errors.append(f"Password must be at least {MIN_PASSWORD_LENGTH} characters long.")
    if len(password) > MAX_PASSWORD_LENGTH:
        errors.append(f"Password must be at most {MAX_PASSWORD_LENGTH} characters long.")
    if not password.strip():
        errors.append("Password cannot be blank or whitespace only.")
        return errors

    if password.lower() in _COMMON_WEAK_PASSWORDS:
        errors.append("Password is too common and easily guessed.")

    if len(set(password)) < 5:
        errors.append("Password must contain a wider variety of characters.")

    categories = sum(
        bool(pattern.search(password)) for pattern in (_UPPER_RE, _LOWER_RE, _DIGIT_RE, _SYMBOL_RE)
    )
    if categories < 3:
        errors.append(
            "Password must include at least three of: uppercase letter, "
            "lowercase letter, number, or symbol."
        )

    if email and "@" in email:
        local_part = email.split("@", 1)[0].strip().lower()
        if len(local_part) >= 4 and local_part in password.lower():
            errors.append("Password must not contain your email username.")

    return errors
