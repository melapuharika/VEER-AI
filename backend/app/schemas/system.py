"""System health and readiness schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class HealthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ok"]
    service: str
    version: str
    environment: str
    timestamp: datetime


class ReadinessChecks(BaseModel):
    model_config = ConfigDict(extra="forbid")

    database: Literal["ok", "unavailable"]
    ai_provider: Literal["disabled_phase_1", "configured_nebius", "misconfigured"]


class ReadinessResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["ready", "not_ready"]
    service: str
    version: str
    checks: ReadinessChecks
    timestamp: datetime
