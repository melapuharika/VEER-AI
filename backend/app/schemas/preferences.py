"""User preference request and response schemas (Phase 3 Task 3.2)."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator

DateFormat = Literal["YYYY-MM-DD", "DD/MM/YYYY", "MM/DD/YYYY"]
ThemeChoice = Literal["system", "light", "dark"]
ReadingDensity = Literal["comfortable", "compact"]


class UserPreferencesResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    date_format: DateFormat
    theme: ThemeChoice
    reading_density: ReadingDensity
    email_security_alerts: bool
    email_product_updates: bool
    reduce_motion: bool
    compact_sidebar: bool
    dashboard_show_activity: bool
    dashboard_show_consent_summary: bool
    updated_at: datetime


class UserPreferencesUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date_format: DateFormat | None = None
    theme: ThemeChoice | None = None
    reading_density: ReadingDensity | None = None
    email_security_alerts: bool | None = None
    email_product_updates: bool | None = None
    reduce_motion: bool | None = None
    compact_sidebar: bool | None = None
    dashboard_show_activity: bool | None = None
    dashboard_show_consent_summary: bool | None = None

    @model_validator(mode="after")
    def _reject_explicit_nulls(self) -> UserPreferencesUpdateRequest:
        for field_name in self.model_fields_set:
            if getattr(self, field_name) is None:
                raise ValueError(f"{field_name} cannot be null.")
        return self
