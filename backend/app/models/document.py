"""MedicalDocument ORM model storing metadata for quarantined uploads."""

from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    Uuid,
)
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
            "malware_status IN "
            "('unscanned', 'scanning', 'clean', 'infected', 'scan_unavailable', 'scan_error')",
            name="malware_status_valid",
        ),
        CheckConstraint(
            "ocr_status IN "
            "('deferred', 'pending', 'processing', 'completed', 'failed', 'rejected')",
            name="ocr_status_valid",
        ),
        CheckConstraint("storage_backend IN ('local', 's3')", name="storage_backend_valid"),
        CheckConstraint("processing_attempts >= 0", name="processing_attempts_non_negative"),
        CheckConstraint("max_processing_attempts >= 1", name="max_processing_attempts_positive"),
        Index("ix_medical_documents_user_created", "user_id", "created_at"),
        Index(
            "ix_medical_documents_queue",
            "deleted_at",
            "quarantine_status",
            "ocr_status",
            "processing_attempts",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(128), nullable=False, unique=True)
    storage_backend: Mapped[str] = mapped_column(String(16), nullable=False, default="local")
    storage_encrypted: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    content_type: Mapped[str] = mapped_column(String(64), nullable=False)
    byte_size: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hex: Mapped[str] = mapped_column(String(64), nullable=False)

    # Task 4.3 — Quarantine & malware scanning state
    quarantine_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="quarantined"
    )
    malware_status: Mapped[str] = mapped_column(String(24), nullable=False, default="unscanned")
    malware_scanner: Mapped[str | None] = mapped_column(String(64), nullable=True)
    malware_scanned_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Task 4.2 — Opt-in OCR processing state (never logged)
    ocr_status: Mapped[str] = mapped_column(String(24), nullable=False, default="deferred")
    ocr_provider: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ocr_extracted_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    ocr_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    ocr_page_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    ocr_error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ocr_content_sha256: Mapped[str | None] = mapped_column(String(64), nullable=True)
    ocr_processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Task 4.3 — Idempotent bounded processing & lease columns
    processing_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    max_processing_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    processing_locked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    processing_lock_owner: Mapped[str | None] = mapped_column(String(64), nullable=True)

    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
