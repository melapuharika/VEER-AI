"""Shared domain and protocol constants for VEER AI Phase 1."""

from __future__ import annotations

API_V1_PREFIX = "/api/v1"
CSRF_HEADER_NAME = "X-CSRF-Token"
REQUEST_ID_HEADER_NAME = "X-Request-ID"

ALLOWED_ROLES = ("user", "admin")
ALLOWED_CONSENT_TYPES = (
    "terms_of_service",
    "privacy_policy",
    "health_data_notice",
    "ai_disclaimer",
)
ALLOWED_AUDIT_OUTCOMES = ("success", "failure", "denied")
ALLOWED_DATE_FORMATS = ("YYYY-MM-DD", "DD/MM/YYYY", "MM/DD/YYYY")
ALLOWED_THEMES = ("system", "light", "dark")
ALLOWED_READING_DENSITIES = ("comfortable", "compact")
ALLOWED_DOCUMENT_MIME_TYPES = ("application/pdf", "image/png", "image/jpeg")
ALLOWED_QUARANTINE_STATUSES = ("quarantined", "clean", "rejected")
ALLOWED_MALWARE_STATUSES = (
    "unscanned",
    "scanning",
    "clean",
    "infected",
    "scan_unavailable",
    "scan_error",
)
ALLOWED_OCR_STATUSES = ("deferred", "pending", "processing", "completed", "failed", "rejected")
ALLOWED_STORAGE_BACKENDS = ("local", "s3")

CURRENT_POLICY_VERSION = "1.0.0"

# Audit event types recorded by the Phase 1 foundation.
AUDIT_AUTH_REGISTER = "auth.register"
AUDIT_AUTH_LOGIN = "auth.login"
AUDIT_AUTH_LOGOUT = "auth.logout"
AUDIT_AUTH_SESSION_REVOKED = "auth.session.revoked"
AUDIT_AUTH_SESSIONS_REVOKED_OTHERS = "auth.sessions.revoked_others"
AUDIT_AUTH_SESSION_INVALID = "auth.session.invalid"
AUDIT_AUTH_CSRF_FAILED = "auth.csrf.failed"
AUDIT_AUTH_RATE_LIMITED = "auth.rate_limited"
AUDIT_AUTH_PASSWORD_CHANGED = "auth.password.changed"  # noqa: S105
AUDIT_AUTH_PASSWORD_RESET_REQUESTED = "auth.password.reset_requested"  # noqa: S105
AUDIT_AUTH_PASSWORD_RESET_COMPLETED = "auth.password.reset_completed"  # noqa: S105
AUDIT_AUTH_EMAIL_VERIFY_REQUESTED = "auth.email.verification_requested"
AUDIT_AUTH_EMAIL_VERIFIED = "auth.email.verified"
AUDIT_USER_PROFILE_UPDATED = "user.profile.updated"
AUDIT_USER_PREFERENCES_UPDATED = "user.preferences.updated"
AUDIT_USER_CONSENT_RECORDED = "user.consent.recorded"
AUDIT_USER_ACCOUNT_DEACTIVATED = "user.account.deactivated"
AUDIT_USER_DATA_EXPORT_CREATED = "user.data_export.created"
AUDIT_USER_DATA_EXPORT_DOWNLOADED = "user.data_export.downloaded"
AUDIT_USER_DATA_EXPORT_DELETED = "user.data_export.deleted"
AUDIT_DOCUMENT_UPLOADED = "document.uploaded"
AUDIT_DOCUMENT_SCANNED = "document.malware_scanned"
AUDIT_DOCUMENT_OCR_COMPLETED = "document.ocr_completed"
AUDIT_DOCUMENT_OCR_FAILED = "document.ocr_failed"
AUDIT_DOCUMENT_DOWNLOADED = "document.downloaded"
AUDIT_DOCUMENT_PROCESS_REQUESTED = "document.process_requested"
AUDIT_DOCUMENT_DELETED = "document.deleted"
AUDIT_AI_CHAT_COMPLETED = "ai.chat.completed"
AUDIT_AI_CHAT_FAILED = "ai.chat.failed"
AUDIT_AI_CHAT_BLOCKED = "ai.chat.blocked"
AUDIT_AUTHZ_DENIED = "authz.denied"

# Strict allowlist of keys permitted inside AuditEvent.metadata_json so
# credentials, tokens, cookies, or health data can never leak into audit rows.
ALLOWED_AUDIT_METADATA_KEYS = frozenset(
    {
        "reason",
        "method",
        "path",
        "status_code",
        "consent_type",
        "policy_version",
        "granted",
        "updated_fields",
        "rehashed",
        "role",
        "limiter_key",
        "revoked_count",
        "revoked_current",
        "target_session_id",
        "email_delivered",
        "email_provider",
        "export_id",
        "byte_size",
        "document_id",
        "content_type",
        "ocr_status",
        "malware_status",
        "quarantine_status",
        "scanner_provider",
        "ocr_provider",
        "storage_backend",
        "ocr_error_code",
        "attempt",
        "ai_provider",
        "model_id",
        "ai_mode",
        "ai_language",
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
        "latency_ms",
        "ai_status",
        "document_count",
        "safety_flag",
        "retry_count",
        "finish_reason",
    }
)

SENSITIVE_FIELD_NAMES = frozenset(
    {
        "password",
        "password_confirm",
        "current_password",
        "new_password",
        "password_hash",
        "secret",
        "session_secret_key",
        "csrf_secret_key",
        "token",
        "session_token",
        "csrf_token",
        "api_key",
        "x-api-key",
        "nebius_api_key",
        "authorization",
        "cookie",
        "set-cookie",
        "x-csrf-token",
    }
)
