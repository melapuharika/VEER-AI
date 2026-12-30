"""Opaque session token generation, keyed HMAC hashing, and cookie helpers."""

from __future__ import annotations

import hashlib
import hmac
import secrets

from fastapi import Response

from app.core.config import Settings


def generate_opaque_token(nbytes: int = 32) -> str:
    """Generate a URL-safe cryptographically secure random token (256 bits default)."""
    return secrets.token_urlsafe(nbytes)


def keyed_sha256_hex(secret_key: str, value: str, *, domain: str) -> str:
    """Compute a domain-separated HMAC-SHA256 hex digest."""
    message = f"{domain}:{value}".encode()
    return hmac.new(secret_key.encode("utf-8"), message, hashlib.sha256).hexdigest()


def hash_session_token(settings: Settings, raw_token: str) -> str:
    """Compute the database lookup digest for an opaque session token."""
    return keyed_sha256_hex(settings.session_secret_key, raw_token, domain="veer-session")


def hash_csrf_token(settings: Settings, raw_token: str) -> str:
    """Compute the session-bound digest for a CSRF token."""
    return keyed_sha256_hex(settings.csrf_secret_key, raw_token, domain="veer-csrf-db")


def hash_verification_token(settings: Settings, raw_token: str, *, purpose: str) -> str:
    """Compute a domain-separated keyed digest for single-use verification/reset tokens."""
    return keyed_sha256_hex(settings.session_secret_key, raw_token, domain=f"veer-tok-{purpose}")


def hash_ip_address(settings: Settings, ip_address: str | None) -> str | None:
    """Privacy-preserving keyed digest of a client IP address for audit correlation."""
    if not ip_address:
        return None
    return keyed_sha256_hex(settings.session_secret_key, ip_address, domain="veer-ip")


def sanitize_user_agent(user_agent: str | None, max_length: int = 512) -> str | None:
    """Strip control characters and bound length of User-Agent values."""
    if not user_agent:
        return None
    cleaned = "".join(ch for ch in user_agent if 32 <= ord(ch) <= 126)
    cleaned = cleaned.strip()
    return cleaned[:max_length] if cleaned else None


def set_session_cookie(response: Response, settings: Settings, raw_session_token: str) -> None:
    """Attach HttpOnly opaque session cookie with environment-appropriate security flags."""
    response.set_cookie(
        key=settings.session_cookie_name,
        value=raw_session_token,
        max_age=settings.session_absolute_ttl_seconds,
        path="/",
        domain=settings.session_cookie_domain,
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite=settings.session_cookie_samesite,
    )


def clear_session_cookie(response: Response, settings: Settings) -> None:
    """Expire and remove the session cookie."""
    response.delete_cookie(
        key=settings.session_cookie_name,
        path="/",
        domain=settings.session_cookie_domain,
        secure=settings.session_cookie_secure,
        httponly=True,
        samesite=settings.session_cookie_samesite,
    )
