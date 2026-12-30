"""ConsentRecord repository (append-only consent decision log)."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.consent import ConsentRecord


class ConsentRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def add(
        self,
        *,
        user_id: uuid.UUID,
        consent_type: str,
        policy_version: str,
        granted: bool,
        recorded_at: datetime,
        source: str = "web",
    ) -> ConsentRecord:
        record = ConsentRecord(
            user_id=user_id,
            consent_type=consent_type,
            policy_version=policy_version,
            granted=granted,
            source=source,
            recorded_at=recorded_at,
        )
        self._db.add(record)
        self._db.flush()
        return record

    def list_for_user(self, user_id: uuid.UUID, *, limit: int = 100) -> list[ConsentRecord]:
        stmt = (
            select(ConsentRecord)
            .where(ConsentRecord.user_id == user_id)
            .order_by(ConsentRecord.recorded_at.desc(), ConsentRecord.created_at.desc())
            .limit(limit)
        )
        return list(self._db.execute(stmt).scalars().all())
