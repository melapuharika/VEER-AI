"""Application-level exceptions mapped cleanly to HTTP error envelopes."""

from __future__ import annotations

from typing import Any


class AppError(Exception):
    """Base error with safe public message and machine-readable code."""

    def __init__(
        self,
        message: str,
        *,
        code: str = "app_error",
        status_code: int = 500,
        details: list[dict[str, Any]] | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.details = details
        self.headers = headers or {}


class AuthenticationError(AppError):
    def __init__(
        self, message: str = "Authentication required.", *, code: str = "unauthorized"
    ) -> None:
        super().__init__(message, code=code, status_code=401)


class AuthorizationError(AppError):
    def __init__(self, message: str = "Access denied.", *, code: str = "forbidden") -> None:
        super().__init__(message, code=code, status_code=403)


class CSRFFailureError(AppError):
    def __init__(self, message: str = "Invalid or missing CSRF token.") -> None:
        super().__init__(message, code="csrf_failed", status_code=403)


class NotFoundError(AppError):
    def __init__(self, message: str = "Requested resource was not found.") -> None:
        super().__init__(message, code="not_found", status_code=404)


class ConflictError(AppError):
    def __init__(self, message: str = "Resource conflict.", *, code: str = "conflict") -> None:
        super().__init__(message, code=code, status_code=409)


class ValidationAppError(AppError):
    def __init__(
        self,
        message: str = "Validation failed.",
        *,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message, code="validation_error", status_code=422, details=details)


class RateLimitError(AppError):
    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__(
            "Too many requests. Please try again later.",
            code="rate_limited",
            status_code=429,
            headers={"Retry-After": str(max(1, retry_after_seconds))},
        )


class ServiceUnavailableError(AppError):
    def __init__(self, message: str = "Service temporarily unavailable.") -> None:
        super().__init__(message, code="service_unavailable", status_code=503)


class AIProviderNotConfiguredError(AppError):
    def __init__(self) -> None:
        super().__init__(
            "AI inference provider is not configured on this server.",
            code="ai_provider_not_configured",
            status_code=503,
        )


class AIProviderTimeoutError(AppError):
    def __init__(self, message: str = "AI provider request timed out. Please retry.") -> None:
        super().__init__(message, code="ai_provider_timeout", status_code=504)


class AIProviderRateLimitError(AppError):
    def __init__(self, retry_after_seconds: int = 10) -> None:
        super().__init__(
            "AI provider rate limit reached. Please wait briefly and retry.",
            code="ai_provider_rate_limited",
            status_code=429,
            headers={"Retry-After": str(max(1, retry_after_seconds))},
        )


class AIProviderError(AppError):
    def __init__(
        self,
        message: str = "AI provider could not complete the request. Please try again.",
        *,
        code: str = "ai_provider_error",
        status_code: int = 502,
    ) -> None:
        super().__init__(message, code=code, status_code=status_code)
