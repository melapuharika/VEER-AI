"""VEER AI FastAPI application factory and lifespan management."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.v1.router import api_v1_router
from app.core.config import Settings, get_settings
from app.core.constants import API_V1_PREFIX, CSRF_HEADER_NAME, REQUEST_ID_HEADER_NAME
from app.core.error_handlers import register_exception_handlers
from app.core.logging import configure_logging, get_logger
from app.core.rate_limit import RateLimiter, build_rate_limiter
from app.database.session import build_engine, build_session_factory
from app.middleware.access_log import AccessLogMiddleware
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.security.password import PasswordService
from app.services.ai_provider import AIProvider, build_ai_provider
from app.services.document_storage import DocumentStorage, build_document_storage
from app.services.email_service import EmailSender, UnconfiguredEmailSender
from app.services.malware_scanner import MalwareScanner, build_malware_scanner
from app.services.ocr_provider import OCRProvider, build_ocr_provider

logger = get_logger(__name__)


def create_app(
    settings: Settings | None = None,
    *,
    rate_limiter: RateLimiter | None = None,
    ai_provider: AIProvider | None = None,
    email_sender: EmailSender | None = None,
    document_storage: DocumentStorage | None = None,
    malware_scanner: MalwareScanner | None = None,
    ocr_provider: OCRProvider | None = None,
) -> FastAPI:
    """Create and configure a FastAPI application instance."""
    resolved_settings = settings or get_settings()
    configure_logging(
        log_level=resolved_settings.log_level,
        log_format=resolved_settings.log_format,
    )

    engine = build_engine(resolved_settings)
    session_factory = build_session_factory(engine)
    password_service = PasswordService(resolved_settings)
    resolved_limiter = rate_limiter or build_rate_limiter(resolved_settings)
    resolved_ai_provider = ai_provider or build_ai_provider(resolved_settings)
    resolved_email_sender = email_sender or UnconfiguredEmailSender()
    resolved_storage = document_storage or build_document_storage(resolved_settings)
    resolved_scanner = malware_scanner or build_malware_scanner(resolved_settings)
    resolved_ocr = ocr_provider or build_ocr_provider(resolved_settings)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        logger.info(
            "application_starting",
            app_name=resolved_settings.app_name,
            version=resolved_settings.app_version,
            environment=resolved_settings.environment,
        )
        yield
        logger.info("application_stopping")
        app.state.engine.dispose()

    docs_url = "/docs" if resolved_settings.docs_enabled else None
    redoc_url = "/redoc" if resolved_settings.docs_enabled else None
    openapi_url = "/openapi.json" if resolved_settings.docs_enabled else None

    app = FastAPI(
        title=resolved_settings.app_name,
        version=resolved_settings.app_version,
        description=(
            "VEER AI Phase 1 backend foundation. Provides secure authentication, "
            "opaque server-managed sessions, CSRF protection, consent tracking, "
            "audit logging, and PostgreSQL persistence. Clinical AI features are "
            "not enabled in Phase 1."
        ),
        docs_url=docs_url,
        redoc_url=redoc_url,
        openapi_url=openapi_url,
        lifespan=lifespan,
    )

    app.state.settings = resolved_settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.password_service = password_service
    app.state.rate_limiter = resolved_limiter
    app.state.ai_provider = resolved_ai_provider
    app.state.email_sender = resolved_email_sender
    app.state.document_storage = resolved_storage
    app.state.malware_scanner = resolved_scanner
    app.state.ocr_provider = resolved_ocr

    # Middleware runs LIFO (last added wraps outermost).
    # Order from outermost to innermost:
    # RequestID -> SecurityHeaders -> AccessLog -> TrustedHost -> CORS -> Router
    app.add_middleware(
        CORSMiddleware,
        allow_origins=resolved_settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "PUT", "DELETE", "OPTIONS"],
        allow_headers=[
            "Content-Type",
            "Accept",
            CSRF_HEADER_NAME,
            REQUEST_ID_HEADER_NAME,
            "X-Document-Filename",
        ],
        expose_headers=[REQUEST_ID_HEADER_NAME, "Retry-After"],
    )
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=resolved_settings.trusted_hosts_list,
    )
    app.add_middleware(AccessLogMiddleware)
    app.add_middleware(SecurityHeadersMiddleware, settings=resolved_settings)
    app.add_middleware(RequestIDMiddleware)

    register_exception_handlers(app)
    app.include_router(api_v1_router, prefix=API_V1_PREFIX)

    return app


app = create_app()
