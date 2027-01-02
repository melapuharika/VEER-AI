"""UserSession repository."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select, update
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

    def get_by_id_for_user(self, session_id: uuid.UUID, user_id: uuid.UUID) -> UserSession | None:
        stmt = select(UserSession).where(
            UserSession.id == session_id,
            UserSession.user_id == user_id,
        )
        return self._db.execute(stmt).scalar_one_or_none()

    def list_for_user(
        self,
        user_id: uuid.UUID,
        *,
        now: datetime,
        include_revoked: bool = False,
        offset: int = 0,
        limit: int = 20,
    ) -> tuple[list[UserSession], int]:
        filters = [UserSession.user_id == user_id]
        if not include_revoked:
            filters.extend(
                [
                    UserSession.revoked_at.is_(None),
                    UserSession.expires_at > now,
                    UserSession.idle_expires_at > now,
                ]
            )

        count_stmt = select(func.count()).select_from(UserSession).where(*filters)
        total = int(self._db.execute(count_stmt).scalar_one())

        stmt = (
            select(UserSession)
            .where(*filters)
            .order_by(
                UserSession.last_seen_at.desc(),
                UserSession.created_at.desc(),
                UserSession.id.desc(),
            )
            .offset(offset)
            .limit(limit)
        )
        items = list(self._db.execute(stmt).scalars().all())
        return items, total

    def revoke_others_for_user(
        self,
        user_id: uuid.UUID,
        *,
        keep_session_id: uuid.UUID,
        when: datetime,
        reason: str,
    ) -> int:
        stmt = (
            update(UserSession)
            .where(
                UserSession.user_id == user_id,
                UserSession.id != keep_session_id,
                UserSession.revoked_at.is_(None),
            )
            .values(revoked_at=when, revocation_reason=reason, updated_at=when)
        )
        result = self._db.execute(stmt)
        return int(result.rowcount or 0)  # type: ignore[attr-defined]

    def revoke_all_for_user(self, user_id: uuid.UUID, *, when: datetime, reason: str) -> int:
        stmt = (
            update(UserSession)
            .where(UserSession.user_id == user_id, UserSession.revoked_at.is_(None))
            .values(revoked_at=when, revocation_reason=reason, updated_at=when)
        )
        result = self._db.execute(stmt)
        return int(result.rowcount or 0)  # type: ignore[attr-defined]
