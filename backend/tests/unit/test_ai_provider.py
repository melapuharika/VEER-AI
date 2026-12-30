"""Unit tests confirming Phase 1 AI provider boundary fails closed."""

from __future__ import annotations

import asyncio

import pytest
from app.core.exceptions import AIProviderNotConfiguredError
from app.services.ai_provider import AIGenerationRequest, DisabledAIProvider


@pytest.mark.unit
def test_disabled_ai_provider_reports_truthful_status_and_fails_closed() -> None:
    provider = DisabledAIProvider()
    status = provider.status()

    assert status.enabled is False
    assert status.configured is False
    assert status.provider == "disabled"
    assert status.phase == "phase_1_boundary_only"

    with pytest.raises(AIProviderNotConfiguredError) as exc_info:
        asyncio.run(
            provider.generate(
                AIGenerationRequest(
                    prompt="Explain lab result",
                    system_instruction="Informational only",
                )
            )
        )
    assert exc_info.value.status_code == 503
