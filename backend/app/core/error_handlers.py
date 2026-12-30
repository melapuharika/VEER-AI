"""Centralized FastAPI exception handlers returning consistent JSON envelopes."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import AppError
from app.core.logging import get_logger

logger = get_logger(__name__)


def _request_id(request: Request) -> str | None:
    rid = getattr(request.state, "request_id", None)
    return str(rid) if rid else None


def _error_payload(
    *,
    code: str,
    message: str,
    request_id: str | None,
    details: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    error_body: dict[str, Any] = {
        "code": code,
        "message": message,
        "request_id": request_id,
    }
    if details:
        error_body["details"] = details
    return {"error": error_body}


def register_exception_handlers(app: FastAPI) -> None:
    """Attach consistent exception handlers without leaking internal traces."""

    @app.exception_handler(AppError)
    async def handle_app_error(request: Request, exc: AppError) -> JSONResponse:
        rid = _request_id(request)
        if exc.status_code >= 500:
            logger.error("app_error", code=exc.code, status_code=exc.status_code, request_id=rid)
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(
                code=exc.code,
                message=exc.message,
                request_id=rid,
                details=exc.details,
            ),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        rid = _request_id(request)
        sanitized_details: list[dict[str, Any]] = []
        for err in exc.errors():
            # Never echo raw rejected input values (may include passwords or secrets).
            loc = ".".join(str(part) for part in err.get("loc", ()))
            sanitized_details.append(
                {
                    "field": loc,
                    "message": str(err.get("msg", "Invalid value.")),
                    "type": str(err.get("type", "value_error")),
                }
            )
        return JSONResponse(
            status_code=422,
            content=_error_payload(
                code="validation_error",
                message="Request validation failed.",
                request_id=rid,
                details=sanitized_details,
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        rid = _request_id(request)
        message = exc.detail if isinstance(exc.detail, str) else "Request failed."
        code_map = {
            400: "bad_request",
            401: "unauthorized",
            403: "forbidden",
            404: "not_found",
            405: "method_not_allowed",
            429: "rate_limited",
        }
        code = code_map.get(exc.status_code, f"http_{exc.status_code}")
        return JSONResponse(
            status_code=exc.status_code,
            content=_error_payload(code=code, message=message, request_id=rid),
        )

    @app.exception_handler(SQLAlchemyError)
    async def handle_database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        rid = _request_id(request)
        logger.error("database_error", error_type=type(exc).__name__, request_id=rid)
        return JSONResponse(
            status_code=503,
            content=_error_payload(
                code="database_error",
                message="A database error occurred. Please try again later.",
                request_id=rid,
            ),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        rid = _request_id(request)
        logger.error("unhandled_exception", error_type=type(exc).__name__, request_id=rid)
        return JSONResponse(
            status_code=500,
            content=_error_payload(
                code="internal_error",
                message="An unexpected internal error occurred.",
                request_id=rid,
            ),
        )
