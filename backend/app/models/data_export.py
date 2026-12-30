"""Ephemeral personal data export entity (Phase 3 Task 3.5)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, CheckConstraint, ForeignKey, Index, Integer, String, Uuid
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UTCDateTime, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User

JSONType = JSONB().with_variant(JSON(), "sqlite")


class DataExport(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Stores time-bounded, strictly user-owned JSON export snapshots (no secrets/hashes)."""

    __tablename__ = "data_exports"
    __table_args__ = (
        CheckConstraint("status IN ('ready', 'expired')", name="status_valid"),
        CheckConstraint("format IN ('json')", name="format_valid"),
        CheckConstraint("byte_size >= 0", name="byte_size_non_negative"),
        CheckConstraint("downloaded_count >= 0", name="downloaded_count_non_negative"),
        Index("ix_data_exports_user_expires", "user_id", "expires_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="ready")
    format: Mapped[str] = mapped_column(String(16), nullable=False, default="json")
    payload_json: Mapped[dict[str, Any] | None] = mapped_column(JSONType, nullable=True)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    expires_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)
    downloaded_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    user: Mapped[User] = relationship(back_populates="data_exports")
