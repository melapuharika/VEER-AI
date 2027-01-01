"""Pydantic schemas for Phase 5 Nebius + NVIDIA AI assistant endpoints."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.services.ai_safety import AILanguage, AIMode


class AIUsageResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


class AIMetricsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    total_requests: int
    total_successes: int
    total_failures: int
    total_cancelled: int = 0
    total_retries: int
    total_prompt_tokens: int
    total_completion_tokens: int
    last_latency_ms: int | None = None
    avg_latency_ms: int | None = None
    p50_latency_ms: int | None = None
    p95_latency_ms: int | None = None
    latency_window_size: int = 0
    last_status: str | None = None
    last_error_code: str | None = None
    process_started_at: str | None = None
    error_counts_by_code: dict[str, int] = Field(default_factory=dict)


class AIStatusResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    available: bool
    configured: bool
    provider: Literal["disabled", "nebius"]
    model_id: str | None = None
    phase: Literal["phase_1_boundary_only", "phase_5_nebius_nvidia"]
    streaming_supported: bool = False
    reason: str
    supported_modes: list[AIMode]
    supported_languages: list[AILanguage]
    max_input_chars: int
    max_output_tokens: int
    max_context_documents: int
    required_consents: list[str]
    missing_consents: list[str]
    metrics: AIMetricsResponse | None = None


class AIChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt: str = Field(..., min_length=1, max_length=32_000)
    mode: AIMode = "general_education"
    language: AILanguage = "en"
    document_ids: list[uuid.UUID] = Field(default_factory=list, max_length=10)


class AISourceExcerpt(BaseModel):
    model_config = ConfigDict(extra="forbid")

    document_id: uuid.UUID
    document_label: str
    original_filename: str
    page_reference: str | None
    excerpt_text: str
    ocr_attribution_notice: str


class AIChatResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    content: str
    is_ai_generated: Literal[True] = True
    provider: str
    model_id: str
    mode: AIMode
    language: AILanguage
    disclaimer: str
    source_excerpts: list[AISourceExcerpt]
    emergency_escalation: bool
    emergency_notice: str | None = None
    safety_flags: list[str]
    limitations: list[str]
    usage: AIUsageResponse | None = None
    latency_ms: int | None = None
    finish_reason: str | None = None
    request_id: str | None = None
