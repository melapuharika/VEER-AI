"""CSRF protection using signed double-submit cookies, Origin checks, and session binding."""

from __future__ import annotations

import hmac
import secrets
from urllib.parse import urlparse

from fastapi import Request, Response

from app.core.config import Settings
from app.core.constants import CSRF_HEADER_NAME
from app.core.exceptions import CSRFFailureError
from app.security.session import hash_csrf_token, keyed_sha256_hex


def issue_csrf_token(settings: Settings) -> str:
    """Issue an HMAC-signed CSRF token (`<nonce>.<signature>`)."""
    nonce = secrets.token_urlsafe(32)
    sig = keyed_sha256_hex(settings.csrf_secret_key, nonce, domain="veer-csrf-cookie")
    return f"{nonce}.{sig}"


def verify_csrf_signature(settings: Settings, token: str | None) -> bool:
    """Verify format and HMAC signature of a CSRF token in constant time."""
    if not token or "." not in token:
        return False
    parts = token.split(".", 1)
    if len(parts) != 2:
        return False
    nonce, provided_sig = parts
    if len(nonce) < 16 or len(provided_sig) != 64:
        return False
    expected_sig = keyed_sha256_hex(settings.csrf_secret_key, nonce, domain="veer-csrf-cookie")
    return hmac.compare_digest(provided_sig, expected_sig)


def set_csrf_cookie(response: Response, settings: Settings, csrf_token: str) -> None:
    """Set readable CSRF cookie paired with X-CSRF-Token header."""
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        max_age=settings.session_absolute_ttl_seconds,
        path="/",
        domain=settings.session_cookie_domain,
        secure=settings.session_cookie_secure,
        httponly=False,
        samesite=settings.session_cookie_samesite,
    )


def clear_csrf_cookie(response: Response, settings: Settings) -> None:
    """Clear CSRF cookie on logout."""
    response.delete_cookie(
        key=settings.csrf_cookie_name,
        path="/",
        domain=settings.session_cookie_domain,
        secure=settings.session_cookie_secure,
        httponly=False,
        samesite=settings.session_cookie_samesite,
    )


def verify_request_origin(request: Request, settings: Settings) -> None:
    """Validate Origin (or Referer origin) header when supplied by a browser."""
    allowed = set(settings.allowed_origins_list)

    origin = request.headers.get("origin")
    if origin is not None:
        if origin not in allowed:
            raise CSRFFailureError("Request origin is not permitted.")
        return

    referer = request.headers.get("referer")
    if referer is not None:
        parsed = urlparse(referer)
        if not parsed.scheme or not parsed.netloc:
            raise CSRFFailureError("Invalid request referer.")
        referer_origin = f"{parsed.scheme}://{parsed.netloc}"
        if referer_origin not in allowed:
            raise CSRFFailureError("Request referer origin is not permitted.")


def verify_double_submit_csrf(request: Request, settings: Settings) -> str:
    """Validate Origin, double-submit cookie/header equality, and HMAC signature."""
    verify_request_origin(request, settings)

    cookie_token = request.cookies.get(settings.csrf_cookie_name)
    header_token = request.headers.get(CSRF_HEADER_NAME)

    if not cookie_token or not header_token:
        raise CSRFFailureError("Missing CSRF cookie or header.")

    if not hmac.compare_digest(cookie_token, header_token):
        raise CSRFFailureError("CSRF token mismatch.")

    if not verify_csrf_signature(settings, header_token):
        raise CSRFFailureError("CSRF token signature is invalid.")

    return header_token


def verify_session_bound_csrf(
    request: Request,
    settings: Settings,
    expected_csrf_token_hash: str,
) -> str:
    """Validate double-submit CSRF AND confirm token is bound to the active DB session."""
    header_token = verify_double_submit_csrf(request, settings)
    computed_hash = hash_csrf_token(settings, header_token)
    if not hmac.compare_digest(computed_hash, expected_csrf_token_hash):
        raise CSRFFailureError("CSRF token is not valid for the active session.")
    return header_token
