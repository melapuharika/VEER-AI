"""FastAPI dependency providers for settings, DB sessions, auth, authz, and rate limits."""

from __future__ import annotations

from collections.abc import Callable, Generator
from dataclasses import dataclass

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.constants import (
    AUDIT_AUTH_CSRF_FAILED,
    AUDIT_AUTH_RATE_LIMITED,
    AUDIT_AUTH_SESSION_INVALID,
    AUDIT_AUTHZ_DENIED,
)
from app.core.exceptions import (
    AuthenticationError,
    AuthorizationError,
    CSRFFailureError,
    RateLimitError,
)
from app.core.rate_limit import RateLimiter
from app.database.session import session_scope
from app.models.session import UserSession
from app.models.user import User
from app.security.csrf import verify_session_bound_csrf
from app.security.password import PasswordService
from app.security.session import hash_ip_address, sanitize_user_agent
from app.services.ai_provider import AIProvider
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService
from app.services.document_storage import DocumentStorage
from app.services.email_service import EmailSender
from app.services.malware_scanner import MalwareScanner
from app.services.ocr_provider import OCRProvider


@dataclass(frozen=True)
class RequestContext:
    """Derived non-sensitive request metadata for auditing and rate limiting."""

    request_id: str | None
    client_ip: str | None
    ip_address_hash: str | None
    user_agent: str | None


def get_app_settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def get_db(request: Request) -> Generator[Session, None, None]:
    yield from session_scope(request.app.state.session_factory)


def get_password_service(request: Request) -> PasswordService:
    svc: PasswordService = request.app.state.password_service
    return svc


def get_rate_limiter(request: Request) -> RateLimiter:
    limiter: RateLimiter = request.app.state.rate_limiter
    return limiter


def get_ai_provider(request: Request) -> AIProvider:
    provider: AIProvider = request.app.state.ai_provider
    return provider


def get_email_sender(request: Request) -> EmailSender:
    sender: EmailSender = request.app.state.email_sender
    return sender


def get_document_storage(request: Request) -> DocumentStorage:
    storage: DocumentStorage = request.app.state.document_storage
    return storage


def get_malware_scanner(request: Request) -> MalwareScanner:
    scanner: MalwareScanner = request.app.state.malware_scanner
    return scanner


def get_ocr_provider(request: Request) -> OCRProvider:
    provider: OCRProvider = request.app.state.ocr_provider
    return provider


def get_client_ip(request: Request, settings: Settings) -> str | None:
    """Return client IP without blindly trusting spoofable X-Forwarded-For headers."""
    peer_ip = request.client.host if request.client else None
    if peer_ip and peer_ip in settings.trusted_proxies_set:
        forwarded_for = request.headers.get("x-forwarded-for")
        if forwarded_for:
            first_hop = forwarded_for.split(",", 1)[0].strip()
            if first_hop:
                return first_hop
    return peer_ip


def get_request_context(
    request: Request,
    settings: Settings = Depends(get_app_settings),
) -> RequestContext:
    client_ip = get_client_ip(request, settings)
    rid = getattr(request.state, "request_id", None)
    return RequestContext(
        request_id=str(rid) if rid else None,
        client_ip=client_ip,
        ip_address_hash=hash_ip_address(settings, client_ip),
        user_agent=sanitize_user_agent(request.headers.get("user-agent")),
    )


def get_audit_service(db: Session = Depends(get_db)) -> AuditService:
    return AuditService(db)


def get_auth_service(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    password_service: PasswordService = Depends(get_password_service),
) -> AuthService:
    return AuthService(db=db, settings=settings, password_service=password_service)


def get_current_session(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    auth_service: AuthService = Depends(get_auth_service),
    ctx: RequestContext = Depends(get_request_context),
) -> UserSession:
    """Authenticate request via HttpOnly opaque session cookie (deny by default)."""
    raw_token = request.cookies.get(settings.session_cookie_name)
    if not raw_token:
        raise AuthenticationError("Authentication required.")

    session_record = auth_service.validate_active_session(raw_token)
    if session_record is None:
        audit = AuditService(db)
        audit.record_and_commit(
            event_type=AUDIT_AUTH_SESSION_INVALID,
            outcome="denied",
            user_id=None,
            request_id=ctx.request_id,
            ip_address_hash=ctx.ip_address_hash,
            user_agent=ctx.user_agent,
            metadata={"path": request.url.path, "reason": "missing_expired_or_revoked"},
        )
        raise AuthenticationError("Session is invalid or expired.")

    return session_record


def get_current_user(
    session_record: UserSession = Depends(get_current_session),
    db: Session = Depends(get_db),
) -> User:
    """Return active authenticated User attached to the validated session."""
    user = session_record.user
    if user is None or not user.is_active:
        db.rollback()
        raise AuthenticationError("Account is inactive or unavailable.")
    return user


def require_csrf_for_session(
    request: Request,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    session_record: UserSession = Depends(get_current_session),
    ctx: RequestContext = Depends(get_request_context),
) -> UserSession:
    """Require valid origin + double-submit + session-bound CSRF token."""
    try:
        verify_session_bound_csrf(request, settings, session_record.csrf_token_hash)
    except CSRFFailureError:
        AuditService(db).record_and_commit(
            event_type=AUDIT_AUTH_CSRF_FAILED,
            outcome="denied",
            user_id=session_record.user_id,
            request_id=ctx.request_id,
            ip_address_hash=ctx.ip_address_hash,
            user_agent=ctx.user_agent,
            metadata={
                "path": request.url.path,
                "method": request.method,
                "reason": "session_csrf_failed",
            },
        )
        raise
    return session_record


def require_role(*allowed_roles: str) -> Callable[..., User]:
    """Build a role-checking authorization dependency."""

    def _checker(
        request: Request,
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
        ctx: RequestContext = Depends(get_request_context),
    ) -> User:
        if current_user.role not in allowed_roles:
            AuditService(db).record_and_commit(
                event_type=AUDIT_AUTHZ_DENIED,
                outcome="denied",
                user_id=current_user.id,
                request_id=ctx.request_id,
                ip_address_hash=ctx.ip_address_hash,
                user_agent=ctx.user_agent,
                metadata={"path": request.url.path, "role": current_user.role},
            )
            raise AuthorizationError("Insufficient permissions for this resource.")
        return current_user

    return _checker


def check_rate_limit(
    *,
    bucket_name: str,
    limit_getter: Callable[[Settings], int],
    window_seconds: int = 60,
) -> Callable[..., None]:
    """Create a FastAPI dependency enforcing per-endpoint sliding-window rate limits."""

    def _enforce(
        request: Request,
        settings: Settings = Depends(get_app_settings),
        limiter: RateLimiter = Depends(get_rate_limiter),
        db: Session = Depends(get_db),
        ctx: RequestContext = Depends(get_request_context),
    ) -> None:
        if not settings.rate_limit_enabled:
            return
        limit = limit_getter(settings)
        client_key = ctx.ip_address_hash or "unknown"
        result = limiter.check(
            f"{bucket_name}:{client_key}",
            limit=limit,
            window_seconds=window_seconds,
        )
        if not result.allowed:
            AuditService(db).record_and_commit(
                event_type=AUDIT_AUTH_RATE_LIMITED,
                outcome="denied",
                user_id=None,
                request_id=ctx.request_id,
                ip_address_hash=ctx.ip_address_hash,
                user_agent=ctx.user_agent,
                metadata={
                    "path": request.url.path,
                    "limiter_key": bucket_name,
                    "status_code": 429,
                },
            )
            raise RateLimitError(result.retry_after_seconds)

    return _enforce
