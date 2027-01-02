"""Account deactivation and personal data export schemas (Phase 3 Task 3.5)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AccountDeactivateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(min_length=1, max_length=128)
    confirm: Literal[True]
    reason: str | None = Field(default=None, max_length=120)

    @field_validator("reason")
    @classmethod
    def _clean_reason(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = " ".join(value.split())
        return cleaned or None


class DataExportMetadataResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    status: Literal["ready", "expired"]
    format: Literal["json"]
    byte_size: int
    expires_at: datetime
    downloaded_count: int
    created_at: datetime
