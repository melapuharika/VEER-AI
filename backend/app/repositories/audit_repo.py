"""AuditEvent repository."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import func, select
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

    def list_for_user(
        self,
        user_id: uuid.UUID,
        *,
        event_type: str | None = None,
        outcome: str | None = None,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[AuditEvent], int]:
        filters = [AuditEvent.user_id == user_id]
        if event_type is not None:
            filters.append(AuditEvent.event_type == event_type)
        if outcome is not None:
            filters.append(AuditEvent.outcome == outcome)

        count_stmt = select(func.count()).select_from(AuditEvent).where(*filters)
        total = int(self._db.execute(count_stmt).scalar_one())

        stmt = (
            select(AuditEvent)
            .where(*filters)
            .order_by(
                AuditEvent.occurred_at.desc(),
                AuditEvent.created_at.desc(),
                AuditEvent.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        )
        items = list(self._db.execute(stmt).scalars().all())
        return items, total
