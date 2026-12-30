"""System liveness and readiness endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response, status

from app.core.config import Settings
from app.database.base import utc_now
from app.database.health import check_database_health
from app.schemas.system import HealthResponse, ReadinessChecks, ReadinessResponse
from app.security.dependencies import get_app_settings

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
) -> ReadinessResponse:
    db_ok, db_label = check_database_health(request.app.state.engine)
    db_status = "ok" if db_ok else "unavailable"
    _ = db_label

    checks = ReadinessChecks(
        database=db_status,
        ai_provider="disabled_phase_1",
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
