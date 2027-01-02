"""Consent record schemas."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.constants import CURRENT_POLICY_VERSION

ConsentType = Literal[
    "terms_of_service",
    "privacy_policy",
    "health_data_notice",
    "ai_disclaimer",
]


class ConsentCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    consent_type: ConsentType
    policy_version: str = Field(default=CURRENT_POLICY_VERSION, min_length=1, max_length=32)
    granted: bool


class ConsentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, extra="forbid")

    id: uuid.UUID
    consent_type: ConsentType
    policy_version: str
    granted: bool
    source: str
    recorded_at: datetime


class ConsentHistoryResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[ConsentResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
