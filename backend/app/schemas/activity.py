"""User security activity feed response schemas (Phase 3)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ActivityEventResponse(BaseModel):
    """Non-sensitive view of a user's own security audit event."""

    model_config = ConfigDict(extra="forbid")

    id: uuid.UUID
    event_type: str
    outcome: str
    request_id: str | None = None
    metadata: dict[str, Any]
    occurred_at: datetime


class ActivityListResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    items: list[ActivityEventResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
