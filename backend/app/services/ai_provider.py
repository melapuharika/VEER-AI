"""AI provider abstraction boundary prepared for future Nebius + NVIDIA integration.

Phase 1 intentionally ships ONLY this interface boundary and a fail-closed
DisabledAIProvider. No external API calls are made, no model IDs are hardcoded,
and no fabricated inference output is ever produced.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Protocol

from app.core.exceptions import AIProviderNotConfiguredError


@dataclass(frozen=True)
class AIProviderStatus:
    """Reports current AI integration readiness truthfully."""

    enabled: bool
    provider: Literal["disabled", "nebius"]
    configured: bool
    phase: Literal["phase_1_boundary_only"]


@dataclass(frozen=True)
class AIGenerationRequest:
    """Minimal contract for future grounded healthcare information explanations."""

    prompt: str
    system_instruction: str
    request_id: str | None = None
    max_tokens: int = 512


@dataclass(frozen=True)
class AIGenerationResponse:
    """Typed output contract enforcing provenance separation in future phases."""

    content: str
    provider: str
    model_id: str
    is_ai_generated: Literal[True] = True


class AIProvider(Protocol):
    """Backend-only abstraction implemented by Nebius/NVIDIA adapter in a later phase."""

    def status(self) -> AIProviderStatus: ...

    async def generate(self, request: AIGenerationRequest) -> AIGenerationResponse: ...


class DisabledAIProvider:
    """Fail-closed Phase 1 provider that never calls external APIs or fakes responses."""

    def status(self) -> AIProviderStatus:
        return AIProviderStatus(
            enabled=False,
            provider="disabled",
            configured=False,
            phase="phase_1_boundary_only",
        )

    async def generate(self, request: AIGenerationRequest) -> AIGenerationResponse:
        raise AIProviderNotConfiguredError()
