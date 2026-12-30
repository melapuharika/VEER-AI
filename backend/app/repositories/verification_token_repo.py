"""VerificationToken repository with atomic single-use consumption."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.models.verification_token import VerificationToken


class VerificationTokenRepository:
    def __init__(self, db: Session) -> None:
        self._db = db

    def invalidate_active(
        self,
        user_id: uuid.UUID,
        *,
        purpose: str,
        when: datetime,
    ) -> int:
        stmt = (
            update(VerificationToken)
            .where(
                VerificationToken.user_id == user_id,
                VerificationToken.purpose == purpose,
                VerificationToken.consumed_at.is_(None),
            )
            .values(consumed_at=when, updated_at=when)
        )
        res = self._db.execute(stmt)
        return int(res.rowcount or 0)  # type: ignore[attr-defined]

    def create(
        self,
        *,
        user_id: uuid.UUID,
        token_hash: str,
        purpose: str,
        expires_at: datetime,
    ) -> VerificationToken:
        record = VerificationToken(
            user_id=user_id,
            token_hash=token_hash,
            purpose=purpose,
            expires_at=expires_at,
        )
        self._db.add(record)
        self._db.flush()
        return record

    def consume_atomically(
        self,
        *,
        token_hash: str,
        purpose: str,
        now: datetime,
    ) -> VerificationToken | None:
        """Atomically mark a valid unconsumed token as consumed (prevents replay races)."""
        update_stmt = (
            update(VerificationToken)
            .where(
                VerificationToken.token_hash == token_hash,
                VerificationToken.purpose == purpose,
                VerificationToken.consumed_at.is_(None),
                VerificationToken.expires_at > now,
            )
            .values(consumed_at=now, updated_at=now)
        )
        result = self._db.execute(update_stmt)
        if int(result.rowcount or 0) != 1:  # type: ignore[attr-defined]
            return None

        select_stmt = select(VerificationToken).where(VerificationToken.token_hash == token_hash)
        return self._db.execute(select_stmt).scalar_one_or_none()
