"""DataExport repository with expiration scrubbing and strict ownership lookups."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.data_export import DataExport


class DataExportRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def create(
        self,
        *,
        user_id: uuid.UUID,
        payload: dict[str, Any],
        byte_size: int,
        expires_at: datetime,
    ) -> DataExport:
        record = DataExport(
            user_id=user_id,
            status="ready",
            format="json",
            payload_json=payload,
            byte_size=byte_size,
            expires_at=expires_at,
            downloaded_count=0,
        )
        self._db.add(record)
        self._db.flush()
        return record

    def get_by_id_for_user(self, export_id: uuid.UUID, user_id: uuid.UUID) -> DataExport | None:
        stmt = select(DataExport).where(
            DataExport.id == export_id,
            DataExport.user_id == user_id,
        )
        return self._db.execute(stmt).scalar_one_or_none()

    def scrub_expired_for_user(self, user_id: uuid.UUID, *, now: datetime) -> int:
        stmt = (
            update(DataExport)
            .where(
                DataExport.user_id == user_id,
                DataExport.status == "ready",
                DataExport.expires_at <= now,
            )
            .values(status="expired", payload_json=None, byte_size=0, updated_at=now)
        )
        result = self._db.execute(stmt)
        return int(result.rowcount or 0)  # type: ignore[attr-defined]

    def delete(self, record: DataExport) -> None:
        self._db.delete(record)
        self._db.flush()
