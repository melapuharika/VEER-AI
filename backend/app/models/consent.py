"""Append-only consent history entity."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UTCDateTime, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User


class ConsentRecord(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Records each consent grant or withdrawal with policy version and UTC timestamp."""

    __tablename__ = "consent_records"
    __table_args__ = (
        CheckConstraint(
            "consent_type IN ("
            "'terms_of_service', 'privacy_policy', 'health_data_notice', 'ai_disclaimer'"
            ")",
            name="consent_type_valid",
        ),
        Index(
            "ix_consent_records_user_type_recorded",
            "user_id",
            "consent_type",
            "recorded_at",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    consent_type: Mapped[str] = mapped_column(String(64), nullable=False)
    policy_version: Mapped[str] = mapped_column(String(32), nullable=False)
    granted: Mapped[bool] = mapped_column(Boolean, nullable=False)
    source: Mapped[str] = mapped_column(String(32), nullable=False, default="web")
    recorded_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)

    user: Mapped[User] = relationship(back_populates="consents")
