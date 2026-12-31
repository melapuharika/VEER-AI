"""Add medical_documents metadata table (Phase 4 Task 4.1).

Revision ID: 0005_medical_documents
Revises: 0004_account_lifecycle_and_exports
Create Date: 2026-12-31 08:40:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_medical_documents"
down_revision: str | None = "0004_account_lifecycle_and_exports"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "medical_documents",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("original_filename", sa.String(length=255), nullable=False),
        sa.Column("storage_key", sa.String(length=128), nullable=False),
        sa.Column("content_type", sa.String(length=64), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column("sha256_hex", sa.String(length=64), nullable=False),
        sa.Column("quarantine_status", sa.String(length=24), nullable=False),
        sa.Column("ocr_status", sa.String(length=24), nullable=False),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("CURRENT_TIMESTAMP"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "content_type IN ('application/pdf', 'image/png', 'image/jpeg')",
            name=op.f("ck_medical_documents_content_type_valid"),
        ),
        sa.CheckConstraint(
            "byte_size >= 1",
            name=op.f("ck_medical_documents_byte_size_positive"),
        ),
        sa.CheckConstraint(
            "quarantine_status IN ('quarantined', 'clean', 'rejected')",
            name=op.f("ck_medical_documents_quarantine_status_valid"),
        ),
        sa.CheckConstraint(
            "ocr_status IN ('deferred', 'pending', 'completed', 'failed')",
            name=op.f("ck_medical_documents_ocr_status_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_medical_documents_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_medical_documents")),
        sa.UniqueConstraint("storage_key", name=op.f("uq_medical_documents_storage_key")),
    )
    op.create_index(
        op.f("ix_medical_documents_user_id"), "medical_documents", ["user_id"], unique=False
    )
    op.create_index(
        "ix_medical_documents_user_created",
        "medical_documents",
        ["user_id", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_medical_documents_user_created", table_name="medical_documents")
    op.drop_index(op.f("ix_medical_documents_user_id"), table_name="medical_documents")
    op.drop_table("medical_documents")
