"""Audit logging service with strict metadata allowlist sanitization."""

from __future__ import annotations

import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.core.constants import ALLOWED_AUDIT_METADATA_KEYS, SENSITIVE_FIELD_NAMES
from app.core.logging import get_logger
from app.database.base import utc_now
from app.models.audit import AuditEvent
from app.repositories.audit_repo import AuditRepository

logger = get_logger(__name__)


def sanitize_audit_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    """Keep only allowlisted non-sensitive scalar/list metadata fields."""
    if not metadata:
        return {}
    safe: dict[str, Any] = {}
    for key, value in metadata.items():
        lower_key = str(key).lower()
        if lower_key in SENSITIVE_FIELD_NAMES:
            continue
        if lower_key not in ALLOWED_AUDIT_METADATA_KEYS:
            continue
        if isinstance(value, (str, int, float, bool)) or value is None:
            safe[key] = value[:200] if isinstance(value, str) else value
        elif isinstance(value, list):
            safe[key] = [str(item)[:64] for item in value[:20]]
    return safe


class AuditService:
    """Persists security audit events and mirrors non-sensitive telemetry to logs."""

    def __init__(self, db: Session) -> None:
        self._db = db
        self._repo = AuditRepository(db)

    def record(
        self,
        *,
        event_type: str,
        outcome: str,
        user_id: uuid.UUID | None = None,
        request_id: str | None = None,
        ip_address_hash: str | None = None,
        user_agent: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        safe_metadata = sanitize_audit_metadata(metadata)
        event = self._repo.add(
            event_type=event_type,
            outcome=outcome,
            occurred_at=utc_now(),
            user_id=user_id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata=safe_metadata,
        )
        logger.info(
            "audit_event",
            event_type=event_type,
            outcome=outcome,
            user_id=str(user_id) if user_id else None,
            request_id=request_id,
        )
        return event

    def record_and_commit(
        self,
        *,
        event_type: str,
        outcome: str,
        user_id: uuid.UUID | None = None,
        request_id: str | None = None,
        ip_address_hash: str | None = None,
        user_agent: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        event = self.record(
            event_type=event_type,
            outcome=outcome,
            user_id=user_id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata=metadata,
        )
        self._db.commit()
        return event
