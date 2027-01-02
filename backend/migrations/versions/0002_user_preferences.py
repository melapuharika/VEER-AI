"""Add user_preferences table (Phase 3 Task 3.2).

Revision ID: 0002_user_preferences
Revises: 0001_initial_foundation
Create Date: 2026-12-30 18:15:00+00:00
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002_user_preferences"
down_revision: str | None = "0001_initial_foundation"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_preferences",
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Uuid(as_uuid=True), nullable=False),
        sa.Column("date_format", sa.String(length=16), nullable=False),
        sa.Column("theme", sa.String(length=16), nullable=False),
        sa.Column("reading_density", sa.String(length=16), nullable=False),
        sa.Column("email_security_alerts", sa.Boolean(), nullable=False),
        sa.Column("email_product_updates", sa.Boolean(), nullable=False),
        sa.Column("reduce_motion", sa.Boolean(), nullable=False),
        sa.Column("compact_sidebar", sa.Boolean(), nullable=False),
        sa.Column("dashboard_show_activity", sa.Boolean(), nullable=False),
        sa.Column("dashboard_show_consent_summary", sa.Boolean(), nullable=False),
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
            "date_format IN ('YYYY-MM-DD', 'DD/MM/YYYY', 'MM/DD/YYYY')",
            name=op.f("ck_user_preferences_date_format_valid"),
        ),
        sa.CheckConstraint(
            "theme IN ('system', 'light', 'dark')",
            name=op.f("ck_user_preferences_theme_valid"),
        ),
        sa.CheckConstraint(
            "reading_density IN ('comfortable', 'compact')",
            name=op.f("ck_user_preferences_reading_density_valid"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name=op.f("fk_user_preferences_user_id_users"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_preferences")),
        sa.UniqueConstraint("user_id", name="uq_user_preferences_user_id"),
    )


def downgrade() -> None:
    op.drop_table("user_preferences")
