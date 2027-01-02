"""Authentication and session lifecycle API endpoints."""

from __future__ import annotations

import hmac
import math
import uuid

from fastapi import APIRouter, Depends, Query, Request, Response, status

from app.core.config import Settings
from app.core.constants import AUDIT_AUTH_CSRF_FAILED
from app.core.exceptions import CSRFFailureError
from app.models.session import UserSession
from app.models.user import User
from app.schemas.auth import (
    AuthSessionResponse,
    ChangePasswordRequest,
    CSRFTokenResponse,
    EmailVerificationRequestResponse,
    LoginRequest,
    PasswordResetConfirmRequest,
    PasswordResetRequest,
    RegisterRequest,
    RevokeSessionsResponse,
    SessionListResponse,
    SessionSummaryResponse,
    TokenConfirmRequest,
)
from app.schemas.common import MessageResponse
from app.schemas.user import UserResponse
from app.security.csrf import (
    clear_csrf_cookie,
    issue_csrf_token,
    set_csrf_cookie,
    verify_csrf_signature,
    verify_double_submit_csrf,
)
from app.security.dependencies import (
    RequestContext,
    check_rate_limit,
    get_app_settings,
    get_audit_service,
    get_auth_service,
    get_current_session,
    get_current_user,
    get_email_sender,
    get_request_context,
    require_csrf_for_session,
)
from app.security.session import (
    clear_session_cookie,
    hash_csrf_token,
    set_session_cookie,
)
from app.services.audit_service import AuditService
from app.services.auth_service import AuthService
from app.services.email_service import EmailSender

router = APIRouter(prefix="/auth", tags=["auth"])


def _verify_pre_auth_csrf(
    request: Request,
    settings: Settings,
    audit: AuditService,
    ctx: RequestContext,
) -> None:
    try:
        verify_double_submit_csrf(request, settings)
    except CSRFFailureError:
        audit.record_and_commit(
            event_type=AUDIT_AUTH_CSRF_FAILED,
            outcome="denied",
            user_id=None,
            request_id=ctx.request_id,
            ip_address_hash=ctx.ip_address_hash,
            user_agent=ctx.user_agent,
            metadata={"path": request.url.path, "method": request.method},
        )
        raise


@router.get(
    "/csrf",
    response_model=CSRFTokenResponse,
    summary="Issue or retrieve a signed CSRF token cookie",
    dependencies=[
        Depends(
            check_rate_limit(
                bucket_name="auth_csrf",
                limit_getter=lambda s: s.rate_limit_auth_csrf_per_minute,
            )
        )
    ],
)
def get_csrf_token(
    request: Request,
    response: Response,
    settings: Settings = Depends(get_app_settings),
    auth_service: AuthService = Depends(get_auth_service),
) -> CSRFTokenResponse:
    existing_csrf = request.cookies.get(settings.csrf_cookie_name)
    raw_session_token = request.cookies.get(settings.session_cookie_name)

    if raw_session_token:
        session_record = auth_service.validate_active_session(raw_session_token)
        if session_record is not None:
            if (
                existing_csrf
                and verify_csrf_signature(settings, existing_csrf)
                and hmac.compare_digest(
                    hash_csrf_token(settings, existing_csrf),
                    session_record.csrf_token_hash,
                )
            ):
                return CSRFTokenResponse(csrf_token=existing_csrf)
            rotated = auth_service.rotate_session_csrf(session_record)
            set_csrf_cookie(response, settings, rotated)
            return CSRFTokenResponse(csrf_token=rotated)

    if existing_csrf and verify_csrf_signature(settings, existing_csrf):
        return CSRFTokenResponse(csrf_token=existing_csrf)

    token = issue_csrf_token(settings)
    set_csrf_cookie(response, settings, token)
    return CSRFTokenResponse(csrf_token=token)


@router.post(
    "/register",
    response_model=AuthSessionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user account and start an authenticated session",
    dependencies=[
        Depends(
            check_rate_limit(
                bucket_name="auth_register",
                limit_getter=lambda s: s.rate_limit_auth_register_per_minute,
            )
        )
    ],
)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    settings: Settings = Depends(get_app_settings),
    auth_service: AuthService = Depends(get_auth_service),
    audit: AuditService = Depends(get_audit_service),
    ctx: RequestContext = Depends(get_request_context),
) -> AuthSessionResponse:
    _verify_pre_auth_csrf(request, settings, audit, ctx)

    auth_session = auth_service.register(
        email=str(payload.email),
        password=payload.password,
        display_name=payload.display_name,
        accept_terms=payload.accept_terms,
        accept_privacy=payload.accept_privacy,
        acknowledge_ai_disclaimer=payload.acknowledge_ai_disclaimer,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    set_session_cookie(response, settings, auth_session.raw_session_token)
    set_csrf_cookie(response, settings, auth_session.raw_csrf_token)

    return AuthSessionResponse(
        user=UserResponse.model_validate(auth_session.user),
        csrf_token=auth_session.raw_csrf_token,
        session_expires_at=auth_session.session.expires_at,
    )


@router.post(
    "/login",
    response_model=AuthSessionResponse,
    summary="Authenticate user credentials and create a rotated opaque session",
    dependencies=[
        Depends(
            check_rate_limit(
                bucket_name="auth_login",
                limit_getter=lambda s: s.rate_limit_auth_login_per_minute,
            )
        )
    ],
)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    settings: Settings = Depends(get_app_settings),
    auth_service: AuthService = Depends(get_auth_service),
    audit: AuditService = Depends(get_audit_service),
    ctx: RequestContext = Depends(get_request_context),
) -> AuthSessionResponse:
    _verify_pre_auth_csrf(request, settings, audit, ctx)

    existing_token = request.cookies.get(settings.session_cookie_name)
    auth_session = auth_service.login(
        email=str(payload.email),
        password=payload.password,
        existing_raw_session_token=existing_token,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    set_session_cookie(response, settings, auth_session.raw_session_token)
    set_csrf_cookie(response, settings, auth_session.raw_csrf_token)

    return AuthSessionResponse(
        user=UserResponse.model_validate(auth_session.user),
        csrf_token=auth_session.raw_csrf_token,
        session_expires_at=auth_session.session.expires_at,
    )


@router.post(
    "/logout",
    response_model=MessageResponse,
    summary="Revoke the active session and clear authentication cookies",
    dependencies=[
        Depends(
            check_rate_limit(
                bucket_name="auth_logout",
                limit_getter=lambda s: s.rate_limit_auth_logout_per_minute,
            )
        )
    ],
)
def logout(
    response: Response,
    settings: Settings = Depends(get_app_settings),
    session_record: UserSession = Depends(require_csrf_for_session),
    auth_service: AuthService = Depends(get_auth_service),
    ctx: RequestContext = Depends(get_request_context),
) -> MessageResponse:
    auth_service.logout(
        session_record,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    clear_session_cookie(response, settings)
    clear_csrf_cookie(response, settings)
    return MessageResponse(message="Signed out successfully.")


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Return the currently authenticated user",
)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.get(
    "/sessions",
    response_model=SessionListResponse,
    summary="List paginated sessions owned by the authenticated user",
)
def list_my_sessions(
    include_revoked: bool = Query(default=False),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_session: UserSession = Depends(get_current_session),
    auth_service: AuthService = Depends(get_auth_service),
) -> SessionListResponse:
    records, total = auth_service.list_sessions(
        user_id=current_session.user_id,
        include_revoked=include_revoked,
        page=page,
        page_size=page_size,
    )
    items = [
        SessionSummaryResponse(
            id=record.id,
            is_current=record.id == current_session.id,
            user_agent=record.user_agent,
            created_at=record.created_at,
            last_seen_at=record.last_seen_at,
            expires_at=record.expires_at,
            idle_expires_at=record.idle_expires_at,
            revoked_at=record.revoked_at,
            revocation_reason=record.revocation_reason,
        )
        for record in records
    ]
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    return SessionListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post(
    "/sessions/revoke-others",
    response_model=RevokeSessionsResponse,
    summary="Revoke all active sessions except the caller's current session",
)
def revoke_other_sessions(
    current_session: UserSession = Depends(require_csrf_for_session),
    auth_service: AuthService = Depends(get_auth_service),
    ctx: RequestContext = Depends(get_request_context),
) -> RevokeSessionsResponse:
    revoked_count = auth_service.revoke_other_sessions(
        current_session=current_session,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return RevokeSessionsResponse(
        revoked_count=revoked_count,
        message=f"Revoked {revoked_count} other active session(s).",
    )


@router.delete(
    "/sessions/{session_id}",
    response_model=MessageResponse,
    summary="Revoke a specific session owned by the authenticated user",
)
def revoke_session(
    session_id: uuid.UUID,
    response: Response,
    settings: Settings = Depends(get_app_settings),
    current_session: UserSession = Depends(require_csrf_for_session),
    auth_service: AuthService = Depends(get_auth_service),
    ctx: RequestContext = Depends(get_request_context),
) -> MessageResponse:
    revoked_current = auth_service.revoke_session_by_id(
        current_session=current_session,
        target_session_id=session_id,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    if revoked_current:
        clear_session_cookie(response, settings)
        clear_csrf_cookie(response, settings)
        return MessageResponse(message="Current session revoked and cookies cleared.")
    return MessageResponse(message="Session revoked successfully.")


@router.post(
    "/change-password",
    response_model=RevokeSessionsResponse,
    summary="Change authenticated user's password and revoke other active sessions",
    dependencies=[
        Depends(
            check_rate_limit(
                bucket_name="auth_change_password",
                limit_getter=lambda s: s.rate_limit_auth_password_change_per_minute,
            )
        )
    ],
)
def change_password(
    payload: ChangePasswordRequest,
    current_session: UserSession = Depends(require_csrf_for_session),
    auth_service: AuthService = Depends(get_auth_service),
    ctx: RequestContext = Depends(get_request_context),
) -> RevokeSessionsResponse:
    revoked_count = auth_service.change_password(
        current_session=current_session,
        current_password=payload.current_password,
        new_password=payload.new_password,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return RevokeSessionsResponse(
        revoked_count=revoked_count,
        message="Password updated. Other active sessions were revoked.",
    )


@router.post(
    "/email/verification/request",
    response_model=EmailVerificationRequestResponse,
    summary="Request an email verification token (truthfully reports delivery status)",
    dependencies=[
        Depends(
            check_rate_limit(
                bucket_name="auth_email_verify_req",
                limit_getter=lambda s: s.rate_limit_auth_email_verify_per_minute,
            )
        )
    ],
)
def request_email_verification(
    current_user: User = Depends(get_current_user),
    _csrf_session: UserSession = Depends(require_csrf_for_session),
    auth_service: AuthService = Depends(get_auth_service),
    email_sender: EmailSender = Depends(get_email_sender),
    ctx: RequestContext = Depends(get_request_context),
) -> EmailVerificationRequestResponse:
    already_verified, delivery = auth_service.request_email_verification(
        user=current_user,
        email_sender=email_sender,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    if already_verified or delivery is None:
        return EmailVerificationRequestResponse(
            already_verified=True,
            delivered=False,
            provider="none",
            message="Email address is already verified.",
        )
    msg = (
        "Verification instructions dispatched."
        if delivery.delivered
        else "Verification token generated, but email delivery is not configured on this server."
    )
    return EmailVerificationRequestResponse(
        already_verified=False,
        delivered=delivery.delivered,
        provider=delivery.provider,
        message=msg,
    )


@router.post(
    "/email/verification/confirm",
    response_model=MessageResponse,
    summary="Confirm email ownership with a single-use verification token",
    dependencies=[
        Depends(
            check_rate_limit(
                bucket_name="auth_email_verify_confirm",
                limit_getter=lambda s: s.rate_limit_auth_email_verify_per_minute,
            )
        )
    ],
)
def confirm_email_verification(
    payload: TokenConfirmRequest,
    request: Request,
    settings: Settings = Depends(get_app_settings),
    auth_service: AuthService = Depends(get_auth_service),
    audit: AuditService = Depends(get_audit_service),
    ctx: RequestContext = Depends(get_request_context),
) -> MessageResponse:
    _verify_pre_auth_csrf(request, settings, audit, ctx)
    auth_service.confirm_email_verification(
        raw_token=payload.token,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return MessageResponse(message="Email verified successfully.")


@router.post(
    "/password/reset/request",
    response_model=MessageResponse,
    summary="Request a password reset (generic anti-enumeration response)",
    dependencies=[
        Depends(
            check_rate_limit(
                bucket_name="auth_password_reset_req",
                limit_getter=lambda s: s.rate_limit_auth_password_reset_per_minute,
            )
        )
    ],
)
def request_password_reset(
    payload: PasswordResetRequest,
    request: Request,
    settings: Settings = Depends(get_app_settings),
    auth_service: AuthService = Depends(get_auth_service),
    email_sender: EmailSender = Depends(get_email_sender),
    audit: AuditService = Depends(get_audit_service),
    ctx: RequestContext = Depends(get_request_context),
) -> MessageResponse:
    _verify_pre_auth_csrf(request, settings, audit, ctx)
    auth_service.request_password_reset(
        email=str(payload.email),
        email_sender=email_sender,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return MessageResponse(
        message="If an active account matches that email, reset instructions have been processed."
    )


@router.post(
    "/password/reset/confirm",
    response_model=MessageResponse,
    summary="Reset password with a single-use token and revoke all sessions",
    dependencies=[
        Depends(
            check_rate_limit(
                bucket_name="auth_password_reset_confirm",
                limit_getter=lambda s: s.rate_limit_auth_password_reset_per_minute,
            )
        )
    ],
)
def confirm_password_reset(
    payload: PasswordResetConfirmRequest,
    request: Request,
    response: Response,
    settings: Settings = Depends(get_app_settings),
    auth_service: AuthService = Depends(get_auth_service),
    audit: AuditService = Depends(get_audit_service),
    ctx: RequestContext = Depends(get_request_context),
) -> MessageResponse:
    _verify_pre_auth_csrf(request, settings, audit, ctx)
    auth_service.confirm_password_reset(
        raw_token=payload.token,
        new_password=payload.new_password,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    clear_session_cookie(response, settings)
    clear_csrf_cookie(response, settings)
    return MessageResponse(message="Password reset successfully. Please sign in again.")
