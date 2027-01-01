"""System liveness and readiness endpoints."""

from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.config import Settings
from app.database.base import utc_now
from app.database.health import check_database_health
from app.schemas.system import HealthResponse, ReadinessChecks, ReadinessResponse
from app.security.dependencies import get_ai_provider, get_app_settings
from app.services.ai_provider import AIProvider

router = APIRouter(tags=["system"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Liveness probe",
)
def health_check(settings: Settings = Depends(get_app_settings)) -> HealthResponse:
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        environment=settings.environment,
        timestamp=utc_now(),
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    summary="Readiness probe including database connectivity",
    responses={503: {"model": ReadinessResponse}},
)
def readiness_check(
    request: Request,
    response: Response,
    settings: Settings = Depends(get_app_settings),
    ai_provider: AIProvider = Depends(get_ai_provider),
) -> ReadinessResponse:
    db_ok, db_label = check_database_health(request.app.state.engine)
    db_status = "ok" if db_ok else "unavailable"
    _ = db_label

    ai_status = ai_provider.status()
    ai_label: Literal["disabled_phase_1", "configured_nebius", "misconfigured"]
    if not ai_status.enabled and ai_status.provider == "disabled":
        ai_label = "disabled_phase_1"
    elif ai_status.configured and ai_status.provider == "nebius":
        ai_label = "configured_nebius"
    else:
        ai_label = "misconfigured"

    checks = ReadinessChecks(
        database=db_status,
        ai_provider=ai_label,
    )

    if not db_ok:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return ReadinessResponse(
            status="not_ready",
            service=settings.app_name,
            version=settings.app_version,
            checks=checks,
            timestamp=utc_now(),
        )

    return ReadinessResponse(
        status="ready",
        service=settings.app_name,
        version=settings.app_version,
        checks=checks,
        timestamp=utc_now(),
    )
