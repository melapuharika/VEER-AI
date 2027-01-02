"""Single-use hashed verification and password-reset token model (Phase 3 Task 3.3)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UTCDateTime, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User


class VerificationToken(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Stores keyed HMAC-SHA256 digests of single-use email-verify / password-reset tokens."""

    __tablename__ = "verification_tokens"
    __table_args__ = (
        UniqueConstraint("token_hash", name="uq_verification_tokens_token_hash"),
        CheckConstraint(
            "purpose IN ('email_verify', 'password_reset')",
            name="purpose_valid",
        ),
        Index(
            "ix_verification_tokens_user_purpose_consumed",
            "user_id",
            "purpose",
            "consumed_at",
        ),
        Index("ix_verification_tokens_expires_at", "expires_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    token_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    purpose: Mapped[str] = mapped_column(String(32), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    consumed_at: Mapped[datetime | None] = mapped_column(UTCDateTime(), nullable=True)

    user: Mapped[User] = relationship(back_populates="verification_tokens")
