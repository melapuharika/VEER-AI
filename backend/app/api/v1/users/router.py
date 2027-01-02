"""Authenticated user profile, preferences, consent, activity, and lifecycle routes."""

from __future__ import annotations

import json
import math
import uuid
from typing import Literal

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.user import User
from app.schemas.activity import ActivityEventResponse, ActivityListResponse
from app.schemas.common import MessageResponse
from app.schemas.consent import (
    ConsentCreateRequest,
    ConsentHistoryResponse,
    ConsentResponse,
    ConsentType,
)
from app.schemas.lifecycle import AccountDeactivateRequest, DataExportMetadataResponse
from app.schemas.preferences import UserPreferencesResponse, UserPreferencesUpdateRequest
from app.schemas.user import UserProfileUpdateRequest, UserResponse
from app.security.csrf import clear_csrf_cookie
from app.security.dependencies import (
    RequestContext,
    check_rate_limit,
    get_app_settings,
    get_current_user,
    get_db,
    get_password_service,
    get_request_context,
    require_csrf_for_session,
)
from app.security.password import PasswordService
from app.security.session import clear_session_cookie
from app.services.lifecycle_service import AccountLifecycleService
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get authenticated user's profile",
)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    user = UserService(db).get_user(current_user)
    return UserResponse.model_validate(user)


@router.patch(
    "/me",
    response_model=UserResponse,
    summary="Update authenticated user's non-medical profile preferences",
    dependencies=[Depends(require_csrf_for_session)],
)
def update_my_profile(
    payload: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    ctx: RequestContext = Depends(get_request_context),
) -> UserResponse:
    updated = UserService(db).update_profile(
        current_user=current_user,
        payload=payload,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return UserResponse.model_validate(updated)


@router.get(
    "/me/consents",
    response_model=list[ConsentResponse],
    summary="List authenticated user's consent history",
)
def list_my_consents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ConsentResponse]:
    records = UserService(db).list_consents(current_user)
    return [ConsentResponse.model_validate(record) for record in records]


@router.get(
    "/me/consents/history",
    response_model=ConsentHistoryResponse,
    summary="List paginated and filterable immutable consent history",
)
def list_my_consent_history(
    consent_type: ConsentType | None = Query(default=None),
    granted: bool | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ConsentHistoryResponse:
    records, total = UserService(db).list_consent_history(
        current_user,
        consent_type=consent_type,
        granted=granted,
        page=page,
        page_size=page_size,
    )
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    return ConsentHistoryResponse(
        items=[ConsentResponse.model_validate(record) for record in records],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post(
    "/me/consents",
    response_model=ConsentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Record a new consent decision for the authenticated user",
    dependencies=[Depends(require_csrf_for_session)],
)
def create_my_consent(
    payload: ConsentCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    ctx: RequestContext = Depends(get_request_context),
) -> ConsentResponse:
    record = UserService(db).record_consent(
        current_user=current_user,
        payload=payload,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return ConsentResponse.model_validate(record)


@router.get(
    "/me/activity",
    response_model=ActivityListResponse,
    summary="List paginated security activity events for the authenticated user",
)
def list_my_activity(
    event_type: str | None = Query(default=None, min_length=1, max_length=64),
    outcome: Literal["success", "failure", "denied"] | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ActivityListResponse:
    events, total = UserService(db).list_activity(
        current_user,
        event_type=event_type,
        outcome=outcome,
        page=page,
        page_size=page_size,
    )
    items = [
        ActivityEventResponse(
            id=event.id,
            event_type=event.event_type,
            outcome=event.outcome,
            request_id=event.request_id,
            metadata=event.metadata_json,
            occurred_at=event.occurred_at,
        )
        for event in events
    ]
    total_pages = max(1, math.ceil(total / page_size)) if total > 0 else 1
    return ActivityListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get(
    "/me/preferences",
    response_model=UserPreferencesResponse,
    summary="Get authenticated user's persistent workspace preferences",
)
def get_my_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserPreferencesResponse:
    prefs = UserService(db).get_preferences(current_user)
    return UserPreferencesResponse.model_validate(prefs)


@router.patch(
    "/me/preferences",
    response_model=UserPreferencesResponse,
    summary="Update authenticated user's persistent workspace preferences",
    dependencies=[Depends(require_csrf_for_session)],
)
def update_my_preferences(
    payload: UserPreferencesUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    ctx: RequestContext = Depends(get_request_context),
) -> UserPreferencesResponse:
    prefs = UserService(db).update_preferences(
        current_user=current_user,
        payload=payload,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return UserPreferencesResponse.model_validate(prefs)


@router.post(
    "/me/deactivate",
    response_model=MessageResponse,
    summary="Reversibly deactivate account, revoke all sessions, and preserve audit records",
    dependencies=[
        Depends(require_csrf_for_session),
        Depends(
            check_rate_limit(
                bucket_name="user_deactivate",
                limit_getter=lambda s: s.rate_limit_account_deactivate_per_minute,
            )
        ),
    ],
)
def deactivate_my_account(
    payload: AccountDeactivateRequest,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    password_service: PasswordService = Depends(get_password_service),
    ctx: RequestContext = Depends(get_request_context),
) -> MessageResponse:
    AccountLifecycleService(
        db=db, settings=settings, password_service=password_service
    ).deactivate_account(
        current_user=current_user,
        current_password=payload.current_password,
        reason=payload.reason,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    clear_session_cookie(response, settings)
    clear_csrf_cookie(response, settings)
    return MessageResponse(message="Account deactivated and all active sessions revoked.")


@router.post(
    "/me/export",
    response_model=DataExportMetadataResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a time-bounded JSON export of the authenticated user's account data",
    dependencies=[
        Depends(require_csrf_for_session),
        Depends(
            check_rate_limit(
                bucket_name="user_data_export",
                limit_getter=lambda s: s.rate_limit_data_export_per_minute,
            )
        ),
    ],
)
def create_my_data_export(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    password_service: PasswordService = Depends(get_password_service),
    ctx: RequestContext = Depends(get_request_context),
) -> DataExportMetadataResponse:
    export = AccountLifecycleService(
        db=db, settings=settings, password_service=password_service
    ).create_data_export(
        current_user=current_user,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return DataExportMetadataResponse.model_validate(export)


@router.get(
    "/me/export/{export_id}",
    summary="Download an unexpired personal data export owned by the authenticated user",
)
def download_my_data_export(
    export_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    password_service: PasswordService = Depends(get_password_service),
    ctx: RequestContext = Depends(get_request_context),
) -> Response:
    payload = AccountLifecycleService(
        db=db, settings=settings, password_service=password_service
    ).download_data_export(
        current_user=current_user,
        export_id=export_id,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    body = json.dumps(payload, indent=2, ensure_ascii=False)
    return JSONResponse(
        content=json.loads(body),
        headers={
            "Content-Disposition": f'attachment; filename="veer-ai-export-{export_id}.json"',
            "Cache-Control": "no-store",
        },
    )


@router.delete(
    "/me/export/{export_id}",
    response_model=MessageResponse,
    summary="Delete a personal data export early",
    dependencies=[Depends(require_csrf_for_session)],
)
def delete_my_data_export(
    export_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    password_service: PasswordService = Depends(get_password_service),
    ctx: RequestContext = Depends(get_request_context),
) -> MessageResponse:
    AccountLifecycleService(
        db=db, settings=settings, password_service=password_service
    ).delete_data_export(
        current_user=current_user,
        export_id=export_id,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
    return MessageResponse(message="Data export deleted.")
