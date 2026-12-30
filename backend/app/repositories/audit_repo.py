"""AuditEvent repository."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models.audit import AuditEvent


class AuditRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(
        self,
        *,
        event_type: str,
        outcome: str,
        occurred_at: datetime,
        user_id: uuid.UUID | None = None,
        request_id: str | None = None,
        ip_address_hash: str | None = None,
        user_agent: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditEvent:
        event = AuditEvent(
            user_id=user_id,
            event_type=event_type,
            outcome=outcome,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata_json=metadata or {},
            occurred_at=occurred_at,
        )
        self._db.add(event)
        self._db.flush()
        return event
