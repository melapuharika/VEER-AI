"""MedicalDocument ORM model storing metadata for quarantined uploads."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class MedicalDocument(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "medical_documents"
    __table_args__ = (
        CheckConstraint(
            "content_type IN ('application/pdf', 'image/png', 'image/jpeg')",
            name="content_type_valid",
        ),
        CheckConstraint("byte_size >= 1", name="byte_size_positive"),
        CheckConstraint(
            "quarantine_status IN ('quarantined', 'clean', 'rejected')",
            name="quarantine_status_valid",
        ),
        CheckConstraint(
            "ocr_status IN ('deferred', 'pending', 'completed', 'failed')",
            name="ocr_status_valid",
        ),
        Index("ix_medical_documents_user_created", "user_id", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    content_type: Mapped[str] = mapped_column(String(64), nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hex: Mapped[str] = mapped_column(String(64), nullable=False)
    quarantine_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="quarantined"
    )
    ocr_status: Mapped[str] = mapped_column(String(24), nullable=False, default="deferred")
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
