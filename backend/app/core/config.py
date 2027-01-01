"""Environment-driven application settings with strict production validation."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

_INSECURE_SECRET_MARKERS = (
    "replace_with",
    "replace-with",
    "dev-only",
    "changeme",
    "change-me",
    "change_me",
    "example",
    "secret123",
    "password",
)

_WEAK_DB_PASSWORDS = frozenset(
    {
        "",
        "postgres",
        "password",
        "admin",
        "changeme",
        "veer_local_dev_password_change_me",
    }
)


def _split_csv(value: str | list[str]) -> list[str]:
    if isinstance(value, list):
        return [item.strip() for item in value if item.strip()]
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings(BaseSettings):
    """Typed runtime configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["development", "test", "production"] = "development"
    app_name: str = Field(default="VEER AI", min_length=1, max_length=100)
    app_version: str = Field(default="0.1.0", min_length=1, max_length=32)
    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_format: Literal["json", "console"] = "json"

    # Database
    database_url: str = (
        "postgresql+psycopg://veer_app:veer_local_dev_password_change_me@127.0.0.1:5432/veer_ai"
    )
    db_pool_size: int = Field(default=5, ge=1, le=100)
    db_max_overflow: int = Field(default=10, ge=0, le=100)
    db_pool_timeout: int = Field(default=30, ge=1, le=120)
    db_echo: bool = False

    # Secrets
    session_secret_key: str = Field(
        default="dev-only-session-secret-replace-with-64-hex-chars-min-32",
        min_length=32,
        repr=False,
    )
    csrf_secret_key: str = Field(
        default="dev-only-csrf-secret-replace-with-64-hex-chars-min-32",
        min_length=32,
        repr=False,
    )

    # Cookies and sessions
    session_cookie_name: str = Field(default="veer_session", min_length=1, max_length=64)
    csrf_cookie_name: str = Field(default="veer_csrf", min_length=1, max_length=64)
    session_cookie_secure: bool = False
    session_cookie_samesite: Literal["lax", "strict", "none"] = "lax"
    session_cookie_domain: str | None = None
    session_absolute_ttl_seconds: int = Field(default=604_800, ge=300, le=2_592_000)
    session_idle_ttl_seconds: int = Field(default=86_400, ge=60, le=604_800)

    # CORS / host / transport security
    allowed_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,http://127.0.0.1:8080"
    )
    trusted_hosts: str = "localhost,127.0.0.1,backend,testserver"
    trusted_proxies: str = ""
    hsts_enabled: bool = False

    # Rate limiting
    rate_limit_enabled: bool = True
    rate_limit_backend: Literal["memory", "redis"] = "memory"
    redis_url: str | None = Field(default=None, repr=False)
    redis_key_prefix: str = Field(default="veer:rl", min_length=1, max_length=64)
    rate_limit_fallback_to_memory: bool = True
    rate_limit_auth_register_per_minute: int = Field(default=5, ge=1, le=1000)
    rate_limit_auth_login_per_minute: int = Field(default=10, ge=1, le=1000)
    rate_limit_auth_csrf_per_minute: int = Field(default=60, ge=1, le=5000)
    rate_limit_auth_logout_per_minute: int = Field(default=20, ge=1, le=1000)
    rate_limit_auth_password_change_per_minute: int = Field(default=5, ge=1, le=100)
    rate_limit_auth_email_verify_per_minute: int = Field(default=5, ge=1, le=100)
    rate_limit_auth_password_reset_per_minute: int = Field(default=5, ge=1, le=100)
    rate_limit_data_export_per_minute: int = Field(default=3, ge=1, le=60)
    rate_limit_account_deactivate_per_minute: int = Field(default=3, ge=1, le=60)
    data_export_ttl_seconds: int = Field(default=86_400, ge=300, le=604_800)

    # Credential lifecycle & email delivery boundary
    email_provider: Literal["disabled"] = "disabled"
    email_verify_ttl_seconds: int = Field(default=86_400, ge=300, le=604_800)
    password_reset_ttl_seconds: int = Field(default=3_600, ge=300, le=86_400)
    frontend_base_url: str = "http://localhost:5173"

    # Password hashing (Argon2id)
    argon2_time_cost: int = Field(default=3, ge=1, le=10)
    argon2_memory_cost: int = Field(default=65536, ge=8192, le=1_048_576)
    argon2_parallelism: int = Field(default=4, ge=1, le=16)

    # Phase 5 AI Provider integration (Nebius Token Factory + NVIDIA Nemotron)
    # Disabled by default; never falls back to a mock provider.
    ai_provider_enabled: bool = False
    ai_provider_name: Literal["disabled", "nebius"] = "disabled"
    nebius_api_key: str | None = Field(default=None, repr=False)
    nebius_base_url: str | None = None
    nebius_model_id: str | None = None
    ai_connect_timeout_seconds: float = Field(default=5.0, ge=1.0, le=30.0)
    ai_timeout_seconds: float = Field(default=30.0, ge=2.0, le=120.0)
    ai_max_retries: int = Field(default=2, ge=0, le=4)
    ai_retry_base_delay_seconds: float = Field(default=0.5, ge=0.05, le=5.0)
    ai_max_input_chars: int = Field(default=12_000, ge=200, le=32_000)
    ai_max_output_tokens: int = Field(default=1024, ge=64, le=4096)
    ai_max_context_documents: int = Field(default=5, ge=1, le=10)
    ai_max_doc_context_chars: int = Field(default=6_000, ge=500, le=24_000)
    rate_limit_ai_chat_per_minute: int = Field(default=10, ge=1, le=120)

    # Phase 4 document ingestion, quarantined storage, malware scan & OCR boundaries
    document_storage_backend: Literal["local", "s3"] = "local"
    document_storage_root: str = Field(default="./.veer_quarantine", min_length=1, max_length=255)
    document_max_upload_bytes: int = Field(default=10_485_760, ge=1024, le=52_428_800)
    rate_limit_document_upload_per_minute: int = Field(default=10, ge=1, le=200)
    document_max_processing_attempts: int = Field(default=3, ge=1, le=10)
    document_processing_lock_ttl_seconds: int = Field(default=120, ge=10, le=600)
    document_worker_queue_max_size: int = Field(default=64, ge=1, le=1000)

    # Task 4.4 — S3-compatible encrypted object storage (optional; AWS S3 / MinIO)
    s3_endpoint_url: str | None = None
    s3_bucket_name: str | None = Field(default=None, max_length=63)
    s3_region: str = Field(default="us-east-1", max_length=64)
    s3_access_key_id: str | None = Field(default=None, repr=False)
    s3_secret_access_key: str | None = Field(default=None, repr=False)
    s3_sse_algorithm: Literal["AES256", "aws:kms"] = "AES256"
    s3_kms_key_id: str | None = Field(default=None, repr=False)
    s3_allow_insecure_http_dev: bool = False
    s3_timeout_seconds: float = Field(default=10.0, ge=1.0, le=60.0)

    # Task 4.3 — Malware scanning boundary (fail-closed)
    malware_scanner_provider: Literal["disabled", "clamd", "clamscan"] = "disabled"
    malware_scan_required: bool = True
    clamd_host: str = Field(default="127.0.0.1", min_length=1, max_length=255)
    clamd_port: int = Field(default=3310, ge=1, le=65535)
    clamd_timeout_seconds: float = Field(default=15.0, ge=1.0, le=120.0)
    clamscan_binary_path: str = Field(default="clamscan", min_length=1, max_length=255)

    # Task 4.2 — Opt-in OCR boundary (default strictly disabled)
    ocr_provider_name: Literal["disabled", "tesseract"] = "disabled"
    ocr_tesseract_binary: str = Field(default="tesseract", min_length=1, max_length=255)
    ocr_languages: str = Field(default="eng", min_length=3, max_length=64)
    ocr_timeout_seconds: float = Field(default=20.0, ge=1.0, le=120.0)
    ocr_max_pages: int = Field(default=20, ge=1, le=100)
    ocr_max_image_pixels: int = Field(default=25_000_000, ge=10_000, le=100_000_000)
    ocr_max_text_bytes: int = Field(default=200_000, ge=1024, le=1_000_000)

    @property
    def allowed_origins_list(self) -> list[str]:
        return _split_csv(self.allowed_origins)

    @property
    def trusted_hosts_list(self) -> list[str]:
        return _split_csv(self.trusted_hosts)

    @property
    def trusted_proxies_set(self) -> frozenset[str]:
        return frozenset(_split_csv(self.trusted_proxies))

    @property
    def docs_enabled(self) -> bool:
        return self.environment != "production"

    @property
    def effective_hsts_enabled(self) -> bool:
        return self.hsts_enabled or self.environment == "production"

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")

    @field_validator("session_cookie_domain", mode="before")
    @classmethod
    def _empty_domain_to_none(cls, value: object) -> object:
        if isinstance(value, str) and value.strip() == "":
            return None
        return value

    @field_validator("allowed_origins")
    @classmethod
    def _validate_origins(cls, value: str) -> str:
        origins = _split_csv(value)
        if not origins:
            raise ValueError("ALLOWED_ORIGINS must contain at least one explicit origin.")
        for origin in origins:
            if origin == "*" or "*" in origin:
                raise ValueError(
                    "Wildcard origins are forbidden in ALLOWED_ORIGINS with credentialed requests."
                )
            parsed = urlparse(origin)
            if parsed.scheme not in {"http", "https"} or not parsed.netloc:
                raise ValueError(f"Invalid origin in ALLOWED_ORIGINS: {origin!r}")
        return ",".join(origins)

    @model_validator(mode="after")
    def _validate_security_invariants(self) -> Settings:
        if self.session_cookie_samesite == "none" and not self.session_cookie_secure:
            raise ValueError("SESSION_COOKIE_SECURE must be true when SameSite=None.")

        if self.session_idle_ttl_seconds > self.session_absolute_ttl_seconds:
            raise ValueError(
                "SESSION_IDLE_TTL_SECONDS must not exceed SESSION_ABSOLUTE_TTL_SECONDS."
            )

        if self.session_cookie_name == self.csrf_cookie_name:
            raise ValueError("SESSION_COOKIE_NAME and CSRF_COOKIE_NAME must be distinct.")

        if self.session_secret_key == self.csrf_secret_key:
            raise ValueError("SESSION_SECRET_KEY and CSRF_SECRET_KEY must be distinct.")

        if self.rate_limit_backend == "redis":
            if not self.redis_url:
                raise ValueError("REDIS_URL is required when RATE_LIMIT_BACKEND=redis.")
            if not self.redis_url.startswith(("redis://", "rediss://")):
                raise ValueError("REDIS_URL must start with redis:// or rediss://.")

        if self.document_storage_backend == "s3":
            if not self.s3_bucket_name:
                raise ValueError("S3_BUCKET_NAME is required when DOCUMENT_STORAGE_BACKEND=s3.")
            if self.s3_sse_algorithm == "aws:kms" and not self.s3_kms_key_id:
                raise ValueError("S3_KMS_KEY_ID is required when S3_SSE_ALGORITHM=aws:kms.")
            if self.s3_endpoint_url:
                parsed_s3 = urlparse(self.s3_endpoint_url)
                if parsed_s3.scheme not in {"http", "https"} or not parsed_s3.netloc:
                    raise ValueError("S3_ENDPOINT_URL must be a valid http(s) URL.")
                host = (parsed_s3.hostname or "").lower()
                if host in {"169.254.169.254", "metadata.google.internal", "metadata.internal"}:
                    raise ValueError("S3_ENDPOINT_URL must not target cloud metadata endpoints.")
                if parsed_s3.scheme == "http" and (
                    self.environment == "production" or not self.s3_allow_insecure_http_dev
                ):
                    raise ValueError(
                        "S3_ENDPOINT_URL must use https:// (http:// requires non-production "
                        "S3_ALLOW_INSECURE_HTTP_DEV=true)."
                    )

        if self.ai_provider_enabled:
            if self.ai_provider_name != "nebius":
                raise ValueError("AI_PROVIDER_NAME must be 'nebius' when AI_PROVIDER_ENABLED=true.")
            api_key = (self.nebius_api_key or "").strip()
            if not api_key:
                raise ValueError("NEBIUS_API_KEY is required when AI_PROVIDER_ENABLED=true.")
            lower_key = api_key.lower()
            if self.environment == "production" and any(
                marker in lower_key for marker in _INSECURE_SECRET_MARKERS
            ):
                raise ValueError("NEBIUS_API_KEY appears to contain a placeholder value.")

            model_id = (self.nebius_model_id or "").strip()
            if (
                not model_id
                or "/" not in model_id
                or any(ord(ch) < 33 or ord(ch) > 126 for ch in model_id)
            ):
                raise ValueError(
                    "NEBIUS_MODEL_ID must be a verified non-empty ASCII provider/model identifier "
                    "when AI_PROVIDER_ENABLED=true."
                )

            base_url = (self.nebius_base_url or "").strip()
            if not base_url:
                raise ValueError("NEBIUS_BASE_URL is required when AI_PROVIDER_ENABLED=true.")
            parsed_ai = urlparse(base_url)
            if parsed_ai.scheme != "https" or not parsed_ai.netloc:
                raise ValueError("NEBIUS_BASE_URL must be a valid https:// URL.")
            if parsed_ai.username or parsed_ai.password:
                raise ValueError("NEBIUS_BASE_URL must not embed URL credentials.")
            ai_host = (parsed_ai.hostname or "").lower()
            if ai_host in {"169.254.169.254", "metadata.google.internal", "metadata.internal"}:
                raise ValueError("NEBIUS_BASE_URL must not target cloud metadata endpoints.")
            if self.environment == "production" and ai_host in {"localhost", "127.0.0.1", "::1"}:
                raise ValueError("NEBIUS_BASE_URL must not target loopback hosts in production.")

        if self.environment == "production":
            if self.s3_allow_insecure_http_dev:
                raise ValueError("S3_ALLOW_INSECURE_HTTP_DEV must be false in production.")
            if self.debug:
                raise ValueError("DEBUG must be false in production.")
            if not self.session_cookie_secure:
                raise ValueError("SESSION_COOKIE_SECURE must be true in production.")
            if self.db_echo:
                raise ValueError("DB_ECHO must be false in production.")
            if self.is_sqlite:
                raise ValueError("SQLite is not permitted in production; use PostgreSQL.")
            if not self.database_url.startswith("postgresql+psycopg://"):
                raise ValueError(
                    "Production DATABASE_URL must use the postgresql+psycopg:// driver."
                )

            try:
                parsed_db = make_url(self.database_url)
            except ArgumentError as exc:
                raise ValueError("Production DATABASE_URL is malformed.") from exc
            if (parsed_db.password or "").lower() in _WEAK_DB_PASSWORDS:
                raise ValueError("Production DATABASE_URL contains a weak or placeholder password.")

            for field_name, secret in (
                ("SESSION_SECRET_KEY", self.session_secret_key),
                ("CSRF_SECRET_KEY", self.csrf_secret_key),
            ):
                lower = secret.lower()
                if any(marker in lower for marker in _INSECURE_SECRET_MARKERS):
                    raise ValueError(
                        f"{field_name} appears to contain a placeholder or dev-only value."
                    )
                if len(set(secret)) < 10:
                    raise ValueError(f"{field_name} has insufficient entropy for production.")

            for origin in self.allowed_origins_list:
                if not origin.startswith("https://"):
                    raise ValueError(
                        f"Production ALLOWED_ORIGINS must use https:// (got {origin!r})."
                    )

            if self.session_cookie_name.startswith("__Host-") and self.session_cookie_domain:
                raise ValueError("__Host- prefixed cookies must not specify SESSION_COOKIE_DOMAIN.")

            if "testserver" in self.trusted_hosts_list:
                raise ValueError("'testserver' must not be in production TRUSTED_HOSTS.")

        return self


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached runtime settings instance."""
    return Settings()


def clear_settings_cache() -> None:
    """Clear settings cache (used in tests when overriding env vars)."""
    get_settings.cache_clear()
