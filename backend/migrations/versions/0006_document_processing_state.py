"""Extend medical_documents with malware scan, OCR, storage, and worker lease columns.

Revision ID: 0006_document_processing_state
Revises: 0005_medical_documents
Create Date: 2026-12-31 09:00:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0006_document_processing_state"
down_revision: str | None = "0005_medical_documents"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("medical_documents") as batch_op:
        batch_op.add_column(
            sa.Column(
                "storage_backend", sa.String(length=16), nullable=False, server_default="local"
            )
        )
        batch_op.add_column(
            sa.Column("storage_encrypted", sa.Boolean(), nullable=False, server_default=sa.false())
        )
        batch_op.add_column(
            sa.Column(
                "malware_status",
                sa.String(length=24),
                nullable=False,
                server_default="unscanned",
            )
        )
        batch_op.add_column(sa.Column("malware_scanner", sa.String(length=64), nullable=True))
        batch_op.add_column(
            sa.Column("malware_scanned_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(sa.Column("ocr_provider", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("ocr_extracted_text", sa.Text(), nullable=True))
        batch_op.add_column(sa.Column("ocr_confidence", sa.Float(), nullable=True))
        batch_op.add_column(sa.Column("ocr_page_count", sa.Integer(), nullable=True))
        batch_op.add_column(sa.Column("ocr_error_code", sa.String(length=64), nullable=True))
        batch_op.add_column(sa.Column("ocr_content_sha256", sa.String(length=64), nullable=True))
        batch_op.add_column(
            sa.Column("ocr_processed_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(
            sa.Column(
                "processing_attempts", sa.Integer(), nullable=False, server_default=sa.text("0")
            )
        )
        batch_op.add_column(
            sa.Column(
                "max_processing_attempts", sa.Integer(), nullable=False, server_default=sa.text("3")
            )
        )
        batch_op.add_column(
            sa.Column("processing_locked_at", sa.DateTime(timezone=True), nullable=True)
        )
        batch_op.add_column(sa.Column("processing_lock_owner", sa.String(length=64), nullable=True))

        batch_op.drop_constraint(op.f("ck_medical_documents_ocr_status_valid"), type_="check")
        batch_op.create_check_constraint(
            op.f("ck_medical_documents_ocr_status_valid"),
            "ocr_status IN ('deferred', 'pending', 'processing', 'completed', 'failed', 'rejected')",
        )
        batch_op.create_check_constraint(
            op.f("ck_medical_documents_malware_status_valid"),
            "malware_status IN ('unscanned', 'scanning', 'clean', 'infected', 'scan_unavailable', 'scan_error')",
        )
        batch_op.create_check_constraint(
            op.f("ck_medical_documents_storage_backend_valid"),
            "storage_backend IN ('local', 's3')",
        )
        batch_op.create_check_constraint(
            op.f("ck_medical_documents_processing_attempts_non_negative"),
            "processing_attempts >= 0",
        )
        batch_op.create_check_constraint(
            op.f("ck_medical_documents_max_processing_attempts_positive"),
            "max_processing_attempts >= 1",
        )

    op.create_index(
        "ix_medical_documents_queue",
        "medical_documents",
        ["deleted_at", "quarantine_status", "ocr_status", "processing_attempts"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_medical_documents_queue", table_name="medical_documents")

    with op.batch_alter_table("medical_documents") as batch_op:
        batch_op.drop_constraint(
            op.f("ck_medical_documents_max_processing_attempts_positive"), type_="check"
        )
        batch_op.drop_constraint(
            op.f("ck_medical_documents_processing_attempts_non_negative"), type_="check"
        )
        batch_op.drop_constraint(op.f("ck_medical_documents_storage_backend_valid"), type_="check")
        batch_op.drop_constraint(op.f("ck_medical_documents_malware_status_valid"), type_="check")
        batch_op.drop_constraint(op.f("ck_medical_documents_ocr_status_valid"), type_="check")
        batch_op.create_check_constraint(
            op.f("ck_medical_documents_ocr_status_valid"),
            "ocr_status IN ('deferred', 'pending', 'completed', 'failed')",
        )

        batch_op.drop_column("processing_lock_owner")
        batch_op.drop_column("processing_locked_at")
        batch_op.drop_column("max_processing_attempts")
        batch_op.drop_column("processing_attempts")
        batch_op.drop_column("ocr_processed_at")
        batch_op.drop_column("ocr_content_sha256")
        batch_op.drop_column("ocr_error_code")
        batch_op.drop_column("ocr_page_count")
        batch_op.drop_column("ocr_confidence")
        batch_op.drop_column("ocr_extracted_text")
        batch_op.drop_column("ocr_provider")
        batch_op.drop_column("malware_scanned_at")
        batch_op.drop_column("malware_scanner")
        batch_op.drop_column("malware_status")
        batch_op.drop_column("storage_encrypted")
        batch_op.drop_column("storage_backend")
