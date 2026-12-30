"""UserSession repository."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session, joinedload

from app.models.session import UserSession
from app.models.user import User


class SessionRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def create(
        self,
        *,
        user_id: uuid.UUID,
        session_token_hash: str,
        csrf_token_hash: str,
        expires_at: datetime,
        idle_expires_at: datetime,
        now: datetime,
        ip_address_hash: str | None = None,
        user_agent: str | None = None,
    ) -> UserSession:
        record = UserSession(
            user_id=user_id,
            session_token_hash=session_token_hash,
            csrf_token_hash=csrf_token_hash,
            expires_at=expires_at,
            idle_expires_at=idle_expires_at,
            last_seen_at=now,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
        )
        self._db.add(record)
        self._db.flush()
        return record

    def get_by_token_hash(self, token_hash: str) -> UserSession | None:
        stmt = (
            select(UserSession)
            .options(joinedload(UserSession.user).joinedload(User.profile))
            .where(UserSession.session_token_hash == token_hash)
        )
        return self._db.execute(stmt).scalar_one_or_none()

    def revoke(self, record: UserSession, *, when: datetime, reason: str) -> None:
        record.revoked_at = when
        record.revocation_reason = reason
        self._db.add(record)

    def revoke_all_for_user(self, user_id: uuid.UUID, *, when: datetime, reason: str) -> int:
        stmt = (
            update(UserSession)
            .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=when, revocation_reason=reason, updated_at=when)
        )
        result = self._db.execute(stmt)
        return int(result.rowcount or 0)  # type: ignore[attr-defined]
