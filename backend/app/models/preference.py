"""Persistent user workspace preferences entity (Phase 3 Task 3.2)."""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User


class UserPreference(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Normalized 1:1 non-medical workspace and accessibility preferences per user."""

    __tablename__ = "user_preferences"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_user_preferences_user_id"),
        CheckConstraint(
            "date_format IN ('YYYY-MM-DD', 'DD/MM/YYYY', 'MM/DD/YYYY')",
            name="date_format_valid",
        ),
        CheckConstraint("theme IN ('system', 'light', 'dark')", name="theme_valid"),
        CheckConstraint(
            "reading_density IN ('comfortable', 'compact')",
            name="reading_density_valid",
        ),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    date_format: Mapped[str] = mapped_column(String(16), nullable=False, default="YYYY-MM-DD")
    theme: Mapped[str] = mapped_column(String(16), nullable=False, default="system")
    reading_density: Mapped[str] = mapped_column(String(16), nullable=False, default="comfortable")
    email_security_alerts: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    email_product_updates: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    reduce_motion: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    compact_sidebar: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    dashboard_show_activity: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    dashboard_show_consent_summary: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )

    user: Mapped[User] = relationship(back_populates="preferences")
