"""Authenticated user profile and consent foundation routes (strict self-ownership)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.models.user import User
from app.schemas.consent import ConsentCreateRequest, ConsentResponse
from app.schemas.user import UserProfileUpdateRequest, UserResponse
from app.security.dependencies import (
    RequestContext,
    get_current_user,
    get_db,
    get_request_context,
    require_csrf_for_session,
)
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
