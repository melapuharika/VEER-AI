"""Consent-gated, owner-scoped Nebius + NVIDIA AI assistant endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.user import User
from app.schemas.ai import AIChatRequest, AIChatResponse, AIStatusResponse
from app.security.dependencies import (
    RequestContext,
    check_rate_limit,
    get_ai_provider,
    get_app_settings,
    get_current_user,
    get_db,
    get_request_context,
    require_csrf_for_session,
)
from app.services.ai_provider import AIProvider
from app.services.ai_service import AIAssistantService

router = APIRouter(prefix="/ai", tags=["ai"])


def _service(db: Session, settings: Settings, ai_provider: AIProvider) -> AIAssistantService:
    return AIAssistantService(db=db, settings=settings, ai_provider=ai_provider)


@router.get(
    "/status",
    response_model=AIStatusResponse,
    summary="Report non-sensitive AI provider availability and consent readiness",
)
def get_ai_status(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    ai_provider: AIProvider = Depends(get_ai_provider),
) -> AIStatusResponse:
    return _service(db, settings, ai_provider).get_status(current_user=current_user)


@router.post(
    "/chat",
    response_model=AIChatResponse,
    summary="Generate an educational, non-diagnostic AI explanation via Nebius Token Factory",
    dependencies=[
        Depends(require_csrf_for_session),
        Depends(
            check_rate_limit(
                bucket_name="ai_chat",
                limit_getter=lambda s: s.rate_limit_ai_chat_per_minute,
            )
        ),
    ],
)
async def ai_chat(
    payload: AIChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_app_settings),
    ai_provider: AIProvider = Depends(get_ai_provider),
    ctx: RequestContext = Depends(get_request_context),
) -> AIChatResponse:
    return await _service(db, settings, ai_provider).chat(
        current_user=current_user,
        payload=payload,
        request_id=ctx.request_id,
        ip_address_hash=ctx.ip_address_hash,
        user_agent=ctx.user_agent,
    )
