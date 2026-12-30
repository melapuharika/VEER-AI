"""UserPreference repository with concurrency-safe default creation."""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.models.preference import UserPreference


class PreferenceRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def get_by_user_id(self, user_id: uuid.UUID) -> UserPreference | None:
        stmt = select(UserPreference).where(UserPreference.user_id == user_id)
        return self._db.execute(stmt).scalar_one_or_none()

    def get_or_create_defaults(self, user_id: uuid.UUID) -> tuple[UserPreference, bool]:
        """Return existing preferences or atomically initialize safe defaults."""
        existing = self.get_by_user_id(user_id)
        if existing is not None:
            return existing, False

        record = UserPreference(user_id=user_id)
        self._db.add(record)
        try:
            self._db.flush()
            return record, True
        except IntegrityError:
            self._db.rollback()
            concurrent = self.get_by_user_id(user_id)
            if concurrent is None:
                raise AppError("Failed to initialize user preferences.") from None
            return concurrent, False
