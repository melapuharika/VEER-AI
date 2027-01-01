"""AI provider abstraction and Nebius Token Factory + NVIDIA Nemotron adapter.

Security & honesty invariants:
- DisabledAIProvider is the fail-closed default; no fake or mocked replies exist in production.
- NEBIUS_API_KEY is strictly backend-only, never logged, never sent to redirects, and scrubbed
  from any exception message or echoed response text.
- Only transient network/timeout/429/5xx failures are retried with bounded exponential backoff
  and jitter. Permanent 4xx auth/validation/authorization errors fail immediately.
"""

from __future__ import annotations

import asyncio
import json
import secrets
import threading
import time
from dataclasses import dataclass
from typing import Any, Literal, Protocol

import httpx

from app.core.config import Settings
from app.core.exceptions import (
    AIProviderError,
    AIProviderNotConfiguredError,
    AIProviderRateLimitError,
    AIProviderTimeoutError,
)
from app.core.logging import get_logger

logger = get_logger(__name__)

_RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})
_MAX_RETRY_AFTER_SLEEP_SECONDS = 5.0
_MAX_RESPONSE_BYTES = 512_000


def _sanitize_header_value(value: str | None, *, max_len: int = 64) -> str | None:
    if not value:
        return None
    cleaned = "".join(ch for ch in value if 32 <= ord(ch) <= 126).strip()
    return cleaned[:max_len] if cleaned else None


def _parse_retry_after(header_value: str | None, *, default_seconds: int = 10) -> int:
    if not header_value:
        return default_seconds
    stripped = header_value.strip()
    if stripped.isdigit():
        return max(1, min(int(stripped), 300))
    return default_seconds


def _jitter_multiplier() -> float:
    """Return a uniform jitter factor in [0.5, 1.5] using stdlib secrets."""
    return 0.5 + (secrets.randbelow(1001) / 1000.0)


@dataclass(frozen=True)
class AIUsage:
    """Token usage metadata when returned by the upstream provider."""

    prompt_tokens: int | None = None
    completion_tokens: int | None = None
    total_tokens: int | None = None


@dataclass(frozen=True)
class AIMetricsSnapshot:
    """Non-sensitive in-process operational metrics for the AI provider."""

    total_requests: int = 0
    total_successes: int = 0
    total_failures: int = 0
    total_retries: int = 0
    total_prompt_tokens: int = 0
    total_completion_tokens: int = 0
    last_latency_ms: int | None = None
    last_status: str | None = None
    last_error_code: str | None = None


@dataclass(frozen=True)
class AIProviderStatus:
    """Reports current AI integration readiness truthfully without exposing secrets."""

    enabled: bool
    provider: Literal["disabled", "nebius"]
    configured: bool
    phase: Literal["phase_1_boundary_only", "phase_5_nebius_nvidia"]
    model_id: str | None = None
    streaming_supported: bool = False
    metrics: AIMetricsSnapshot | None = None


@dataclass(frozen=True)
class AIGenerationRequest:
    """Minimal contract for grounded healthcare information explanations."""

    prompt: str
    system_instruction: str
    request_id: str | None = None
    max_tokens: int = 512
    temperature: float = 0.2


@dataclass(frozen=True)
class AIGenerationResponse:
    """Typed output contract enforcing provenance separation."""

    content: str
    provider: str
    model_id: str
    is_ai_generated: Literal[True] = True
    usage: AIUsage | None = None
    latency_ms: int | None = None
    finish_reason: str | None = None
    retry_count: int = 0


class AIProvider(Protocol):
    """Backend-only abstraction implemented by Nebius/NVIDIA adapter."""

    def status(self) -> AIProviderStatus: ...

    async def generate(self, request: AIGenerationRequest) -> AIGenerationResponse: ...


class DisabledAIProvider:
    """Fail-closed provider that never calls external APIs or fakes responses."""

    def status(self) -> AIProviderStatus:
        return AIProviderStatus(
            enabled=False,
            provider="disabled",
            configured=False,
            phase="phase_1_boundary_only",
            model_id=None,
            streaming_supported=False,
        )

    async def generate(self, request: AIGenerationRequest) -> AIGenerationResponse:
        _ = request
        raise AIProviderNotConfiguredError()


def _parse_optional_nonneg_int(raw: Any) -> int | None:
    if isinstance(raw, bool) or not isinstance(raw, int):
        return None
    return raw if raw >= 0 else None


class NebiusTokenFactoryProvider:
    """OpenAI-compatible backend client for Nebius Token Factory + NVIDIA Nemotron."""

    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model_id: str,
        connect_timeout_seconds: float = 5.0,
        timeout_seconds: float = 30.0,
        max_retries: int = 2,
        retry_base_delay_seconds: float = 0.5,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._api_key = api_key.strip()
        self._base_url = base_url.strip().rstrip("/")
        self._model_id = model_id.strip()
        self._connect_timeout_seconds = connect_timeout_seconds
        self._timeout_seconds = timeout_seconds
        self._max_retries = max(0, min(max_retries, 4))
        self._retry_base_delay_seconds = max(0.05, min(retry_base_delay_seconds, 5.0))
        self._transport = transport

        self._lock = threading.Lock()
        self._total_requests = 0
        self._total_successes = 0
        self._total_failures = 0
        self._total_retries = 0
        self._total_prompt_tokens = 0
        self._total_completion_tokens = 0
        self._last_latency_ms: int | None = None
        self._last_status: str | None = None
        self._last_error_code: str | None = None

    @property
    def _completions_url(self) -> str:
        return f"{self._base_url}/chat/completions"

    def _record_outcome(
        self,
        *,
        success: bool,
        retries: int,
        latency_ms: int,
        usage: AIUsage | None = None,
        error_code: str | None = None,
    ) -> None:
        with self._lock:
            self._total_requests += 1
            self._total_retries += retries
            self._last_latency_ms = latency_ms
            if success:
                self._total_successes += 1
                self._last_status = "ok"
                self._last_error_code = None
                if usage is not None:
                    self._total_prompt_tokens += usage.prompt_tokens or 0
                    self._total_completion_tokens += usage.completion_tokens or 0
            else:
                self._total_failures += 1
                self._last_status = "error"
                self._last_error_code = error_code

    def _metrics_snapshot(self) -> AIMetricsSnapshot:
        with self._lock:
            return AIMetricsSnapshot(
                total_requests=self._total_requests,
                total_successes=self._total_successes,
                total_failures=self._total_failures,
                total_retries=self._total_retries,
                total_prompt_tokens=self._total_prompt_tokens,
                total_completion_tokens=self._total_completion_tokens,
                last_latency_ms=self._last_latency_ms,
                last_status=self._last_status,
                last_error_code=self._last_error_code,
            )

    def _is_configured(self) -> bool:
        return bool(self._api_key and self._base_url.startswith("https://") and self._model_id)

    def status(self) -> AIProviderStatus:
        configured = self._is_configured()
        return AIProviderStatus(
            enabled=configured,
            provider="nebius",
            configured=configured,
            phase="phase_5_nebius_nvidia",
            model_id=self._model_id if configured else None,
            streaming_supported=False,
            metrics=self._metrics_snapshot(),
        )

    def _scrub_secret(self, text: str) -> str:
        if self._api_key and self._api_key in text:
            return text.replace(self._api_key, "[REDACTED]")
        return text

    def _parse_completion(
        self,
        raw_bytes: bytes,
        *,
        latency_ms: int,
        retries: int,
    ) -> AIGenerationResponse:
        if len(raw_bytes) > _MAX_RESPONSE_BYTES:
            raise AIProviderError(
                "AI provider response exceeded maximum permitted size.",
                code="ai_provider_invalid_response",
            )
        try:
            payload = json.loads(raw_bytes.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as exc:
            raise AIProviderError(
                "AI provider returned malformed response data.",
                code="ai_provider_invalid_response",
            ) from exc

        if not isinstance(payload, dict):
            raise AIProviderError(
                "AI provider returned unexpected response format.",
                code="ai_provider_invalid_response",
            )

        choices = payload.get("choices")
        if not isinstance(choices, list) or not choices:
            raise AIProviderError(
                "AI provider returned no completion choices.",
                code="ai_provider_invalid_response",
            )
        first = choices[0]
        if not isinstance(first, dict):
            raise AIProviderError(
                "AI provider returned invalid choice entry.",
                code="ai_provider_invalid_response",
            )
        message = first.get("message")
        if not isinstance(message, dict):
            raise AIProviderError(
                "AI provider returned invalid message payload.",
                code="ai_provider_invalid_response",
            )
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise AIProviderError(
                "AI provider returned an empty response.",
                code="ai_provider_invalid_response",
            )

        finish_raw = first.get("finish_reason")
        finish_reason = finish_raw[:64] if isinstance(finish_raw, str) else None
        model_raw = payload.get("model")
        model_id = (
            model_raw.strip()[:128]
            if isinstance(model_raw, str) and model_raw.strip()
            else self._model_id
        )

        usage_raw = payload.get("usage")
        usage: AIUsage | None = None
        if isinstance(usage_raw, dict):
            usage = AIUsage(
                prompt_tokens=_parse_optional_nonneg_int(usage_raw.get("prompt_tokens")),
                completion_tokens=_parse_optional_nonneg_int(usage_raw.get("completion_tokens")),
                total_tokens=_parse_optional_nonneg_int(usage_raw.get("total_tokens")),
            )

        cleaned_content = self._scrub_secret(content.strip())
        return AIGenerationResponse(
            content=cleaned_content,
            provider="nebius",
            model_id=model_id,
            is_ai_generated=True,
            usage=usage,
            latency_ms=latency_ms,
            finish_reason=finish_reason,
            retry_count=retries,
        )

    def _map_non_retryable_status(self, status_code: int) -> AIProviderError:
        if status_code in {401, 403}:
            return AIProviderError(
                "AI provider authentication failed. Check server configuration.",
                code="ai_provider_auth_failed",
                status_code=502,
            )
        if status_code == 404:
            return AIProviderError(
                "Configured AI model or endpoint was not found at the provider.",
                code="ai_provider_model_not_found",
                status_code=502,
            )
        if status_code in {400, 422}:
            return AIProviderError(
                "AI provider rejected the request parameters.",
                code="ai_provider_request_rejected",
                status_code=502,
            )
        return AIProviderError(
            "AI provider returned an unexpected error status.",
            code="ai_provider_error",
            status_code=502,
        )

    async def generate(self, request: AIGenerationRequest) -> AIGenerationResponse:
        if not self._is_configured():
            raise AIProviderNotConfiguredError()

        timeout = httpx.Timeout(
            connect=self._connect_timeout_seconds,
            read=self._timeout_seconds,
            write=self._timeout_seconds,
            pool=self._connect_timeout_seconds,
        )
        headers: dict[str, str] = {
            "Authorization": f"Bearer {self._api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        safe_rid = _sanitize_header_value(request.request_id)
        if safe_rid:
            headers["X-Request-ID"] = safe_rid

        body = {
            "model": self._model_id,
            "messages": [
                {"role": "system", "content": request.system_instruction},
                {"role": "user", "content": request.prompt},
            ],
            "max_tokens": max(64, min(request.max_tokens, 4096)),
            "temperature": max(0.0, min(request.temperature, 1.0)),
            "stream": False,
        }

        started = time.monotonic()
        retries_used = 0
        last_error: Exception | None = None

        async with httpx.AsyncClient(
            timeout=timeout,
            transport=self._transport,
            follow_redirects=False,
        ) as client:
            for attempt in range(self._max_retries + 1):
                try:
                    response = await client.post(
                        self._completions_url,
                        headers=headers,
                        json=body,
                    )
                except httpx.TimeoutException as exc:
                    last_error = AIProviderTimeoutError()
                    if attempt < self._max_retries:
                        retries_used += 1
                        delay = min(
                            self._retry_base_delay_seconds * (2**attempt) * _jitter_multiplier(),
                            _MAX_RETRY_AFTER_SLEEP_SECONDS,
                        )
                        logger.warning(
                            "ai_provider_retry",
                            provider="nebius",
                            reason="timeout",
                            attempt=attempt + 1,
                            request_id=safe_rid,
                        )
                        await asyncio.sleep(delay)
                        continue
                    latency_ms = int((time.monotonic() - started) * 1000)
                    self._record_outcome(
                        success=False,
                        retries=retries_used,
                        latency_ms=latency_ms,
                        error_code="ai_provider_timeout",
                    )
                    logger.warning(
                        "ai_provider_failed",
                        provider="nebius",
                        model_id=self._model_id,
                        error_code="ai_provider_timeout",
                        retry_count=retries_used,
                        latency_ms=latency_ms,
                        request_id=safe_rid,
                    )
                    raise last_error from exc
                except httpx.NetworkError as exc:
                    last_error = AIProviderError(
                        "Unable to reach AI provider. Please try again later.",
                        code="ai_provider_network_error",
                        status_code=502,
                    )
                    if attempt < self._max_retries:
                        retries_used += 1
                        delay = min(
                            self._retry_base_delay_seconds * (2**attempt) * _jitter_multiplier(),
                            _MAX_RETRY_AFTER_SLEEP_SECONDS,
                        )
                        logger.warning(
                            "ai_provider_retry",
                            provider="nebius",
                            reason="network_error",
                            attempt=attempt + 1,
                            request_id=safe_rid,
                        )
                        await asyncio.sleep(delay)
                        continue
                    latency_ms = int((time.monotonic() - started) * 1000)
                    self._record_outcome(
                        success=False,
                        retries=retries_used,
                        latency_ms=latency_ms,
                        error_code="ai_provider_network_error",
                    )
                    logger.warning(
                        "ai_provider_failed",
                        provider="nebius",
                        model_id=self._model_id,
                        error_code="ai_provider_network_error",
                        retry_count=retries_used,
                        latency_ms=latency_ms,
                        request_id=safe_rid,
                    )
                    raise last_error from exc

                if response.status_code == 200:
                    latency_ms = int((time.monotonic() - started) * 1000)
                    try:
                        parsed = self._parse_completion(
                            response.content,
                            latency_ms=latency_ms,
                            retries=retries_used,
                        )
                    except AIProviderError as exc:
                        self._record_outcome(
                            success=False,
                            retries=retries_used,
                            latency_ms=latency_ms,
                            error_code=exc.code,
                        )
                        logger.warning(
                            "ai_provider_failed",
                            provider="nebius",
                            model_id=self._model_id,
                            error_code=exc.code,
                            status_code=200,
                            retry_count=retries_used,
                            latency_ms=latency_ms,
                            request_id=safe_rid,
                        )
                        raise
                    self._record_outcome(
                        success=True,
                        retries=retries_used,
                        latency_ms=latency_ms,
                        usage=parsed.usage,
                    )
                    logger.info(
                        "ai_provider_completed",
                        provider="nebius",
                        model_id=parsed.model_id,
                        retry_count=retries_used,
                        latency_ms=latency_ms,
                        prompt_tokens=parsed.usage.prompt_tokens if parsed.usage else None,
                        completion_tokens=(
                            parsed.usage.completion_tokens if parsed.usage else None
                        ),
                        total_tokens=parsed.usage.total_tokens if parsed.usage else None,
                        finish_reason=parsed.finish_reason,
                        request_id=safe_rid,
                    )
                    return parsed

                if response.status_code in _RETRYABLE_STATUS_CODES:
                    retry_after = _parse_retry_after(response.headers.get("Retry-After"))
                    if attempt < self._max_retries:
                        retries_used += 1
                        backoff = self._retry_base_delay_seconds * (2**attempt)
                        delay = min(
                            max(backoff, float(retry_after) if response.status_code == 429 else 0.0)
                            * _jitter_multiplier(),
                            _MAX_RETRY_AFTER_SLEEP_SECONDS,
                        )
                        logger.warning(
                            "ai_provider_retry",
                            provider="nebius",
                            status_code=response.status_code,
                            attempt=attempt + 1,
                            request_id=safe_rid,
                        )
                        await asyncio.sleep(delay)
                        continue
                    latency_ms = int((time.monotonic() - started) * 1000)
                    err: AIProviderRateLimitError | AIProviderError
                    if response.status_code == 429:
                        err = AIProviderRateLimitError(retry_after_seconds=retry_after)
                    else:
                        err = AIProviderError(
                            "AI provider is temporarily unavailable. Please try again later.",
                            code="ai_provider_upstream_error",
                            status_code=502,
                        )
                    self._record_outcome(
                        success=False,
                        retries=retries_used,
                        latency_ms=latency_ms,
                        error_code=err.code,
                    )
                    logger.warning(
                        "ai_provider_failed",
                        provider="nebius",
                        model_id=self._model_id,
                        status_code=response.status_code,
                        error_code=err.code,
                        retry_count=retries_used,
                        latency_ms=latency_ms,
                        request_id=safe_rid,
                    )
                    raise err

                # Non-retryable 4xx/other error: fail immediately without retrying.
                latency_ms = int((time.monotonic() - started) * 1000)
                mapped = self._map_non_retryable_status(response.status_code)
                self._record_outcome(
                    success=False,
                    retries=retries_used,
                    latency_ms=latency_ms,
                    error_code=mapped.code,
                )
                logger.warning(
                    "ai_provider_failed",
                    provider="nebius",
                    model_id=self._model_id,
                    status_code=response.status_code,
                    error_code=mapped.code,
                    retry_count=retries_used,
                    latency_ms=latency_ms,
                    request_id=safe_rid,
                )
                raise mapped

        # Defensive fallback (unreachable in normal loop termination).
        raise AIProviderError()


def build_ai_provider(settings: Settings) -> AIProvider:
    """Build the configured backend AI provider; never returns a mock provider."""
    if not settings.ai_provider_enabled or settings.ai_provider_name == "disabled":
        return DisabledAIProvider()
    if settings.ai_provider_name == "nebius":
        return NebiusTokenFactoryProvider(
            api_key=settings.nebius_api_key or "",
            base_url=settings.nebius_base_url or "",
            model_id=settings.nebius_model_id or "",
            connect_timeout_seconds=settings.ai_connect_timeout_seconds,
            timeout_seconds=settings.ai_timeout_seconds,
            max_retries=settings.ai_max_retries,
            retry_base_delay_seconds=settings.ai_retry_base_delay_seconds,
        )
    return DisabledAIProvider()
