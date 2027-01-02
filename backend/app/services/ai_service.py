"""Consent-gated, owner-scoped AI assistant orchestration service."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.constants import (
    AUDIT_AI_CHAT_BLOCKED,
    AUDIT_AI_CHAT_COMPLETED,
    AUDIT_AI_CHAT_FAILED,
)
from app.core.exceptions import (
    AIProviderNotConfiguredError,
    AppError,
    AuthorizationError,
    NotFoundError,
    ValidationAppError,
)
from app.models.document import MedicalDocument
from app.models.user import User
from app.repositories.consent_repo import ConsentRepository
from app.repositories.document_repo import DocumentRepository
from app.schemas.ai import (
    AIChatRequest,
    AIChatResponse,
    AIMetricsResponse,
    AISourceExcerpt,
    AIStatusResponse,
    AIUsageResponse,
)
from app.services.ai_provider import AIGenerationRequest, AIProvider
from app.services.ai_safety import (
    ALL_AI_LANGUAGES,
    ALL_AI_MODES,
    DOCUMENT_GROUNDED_REQUIRED_MODES,
    PreparedDocumentExcerpt,
    build_system_instruction,
    build_user_prompt,
    detect_emergency_symptoms,
    detect_prompt_injection,
    extract_safe_document_excerpt,
    get_disclaimer,
    get_emergency_notice,
    sanitize_ai_output,
)
from app.services.audit_service import AuditService
from app.services.document_service import OCR_ATTRIBUTION_NOTICE

_DISABLED_REASON = (
    "Live AI inference is not configured on this server. Set AI_PROVIDER_ENABLED=true, "
    "AI_PROVIDER_NAME=nebius, NEBIUS_API_KEY, NEBIUS_BASE_URL, and a catalog-verified "
    "NEBIUS_MODEL_ID on the backend to enable Nebius Token Factory + NVIDIA Nemotron."
)


class AIAssistantService:
    def __init__(
        self,
        *,
        db: Session,
        settings: Settings,
        ai_provider: AIProvider,
    ) -> None:
        self._db = db
        self._settings = settings
        self._ai_provider = ai_provider
        self._consents = ConsentRepository(db)
        self._docs = DocumentRepository(db)
        self._audit = AuditService(db)

    def _has_active_consent(self, user_id: uuid.UUID, consent_type: str) -> bool:
        latest, _ = self._consents.list_history_for_user(
            user_id,
            consent_type=consent_type,
            offset=0,
            limit=1,
        )
        return bool(latest and latest[0].granted)

    def get_status(self, *, current_user: User) -> AIStatusResponse:
        provider_status = self._ai_provider.status()
        missing: list[str] = []
        if not self._has_active_consent(current_user.id, "ai_disclaimer"):
            missing.append("ai_disclaimer")

        available = provider_status.enabled and provider_status.configured
        reason = (
            "Connected to Nebius Token Factory backend proxy." if available else _DISABLED_REASON
        )
        # Expose operational aggregate metrics ONLY to admin role (prevents cross-user leakage).
        metrics_resp: AIMetricsResponse | None = None
        if current_user.role == "admin" and provider_status.metrics is not None:
            m = provider_status.metrics
            metrics_resp = AIMetricsResponse(
                total_requests=m.total_requests,
                total_successes=m.total_successes,
                total_failures=m.total_failures,
                total_cancelled=m.total_cancelled,
                total_retries=m.total_retries,
                total_prompt_tokens=m.total_prompt_tokens,
                total_completion_tokens=m.total_completion_tokens,
                last_latency_ms=m.last_latency_ms,
                avg_latency_ms=m.avg_latency_ms,
                p50_latency_ms=m.p50_latency_ms,
                p95_latency_ms=m.p95_latency_ms,
                latency_window_size=m.latency_window_size,
                last_status=m.last_status,
                last_error_code=m.last_error_code,
                process_started_at=m.process_started_at,
                error_counts_by_code=dict(m.error_counts_by_code),
            )

        return AIStatusResponse(
            available=available,
            configured=provider_status.configured,
            provider=provider_status.provider,
            model_id=provider_status.model_id,
            phase=provider_status.phase,
            streaming_supported=provider_status.streaming_supported,
            reason=reason,
            supported_modes=list(ALL_AI_MODES),
            supported_languages=list(ALL_AI_LANGUAGES),
            max_input_chars=self._settings.ai_max_input_chars,
            max_output_tokens=self._settings.ai_max_output_tokens,
            max_context_documents=self._settings.ai_max_context_documents,
            required_consents=["ai_disclaimer"],
            missing_consents=missing,
            metrics=metrics_resp,
        )

    def _resolve_authorized_documents(
        self,
        *,
        current_user: User,
        payload: AIChatRequest,
    ) -> list[MedicalDocument]:
        requested_ids = list(dict.fromkeys(payload.document_ids))
        if len(requested_ids) > self._settings.ai_max_context_documents:
            raise ValidationAppError(
                f"At most {self._settings.ai_max_context_documents} documents may be attached."
            )

        needs_health_consent = bool(requested_ids) or payload.mode == "health_history_summary"
        if needs_health_consent and not self._has_active_consent(
            current_user.id, "health_data_notice"
        ):
            raise AuthorizationError(
                "Active health_data_notice consent is required before using document context "
                "with the AI assistant.",
                code="consent_required",
            )

        resolved: list[MedicalDocument] = []
        if requested_ids:
            for doc_id in requested_ids:
                doc = self._docs.get_active_by_id_for_user(doc_id, current_user.id)
                if doc is None:
                    raise NotFoundError("One or more requested documents were not found.")
                if doc.quarantine_status != "clean" or doc.malware_status != "clean":
                    raise AuthorizationError(
                        "Only clean, malware-verified documents may be sent to the AI assistant.",
                        code="document_quarantined",
                    )
                resolved.append(doc)
        elif payload.mode == "health_history_summary":
            resolved = self._docs.list_clean_with_ocr_for_user(
                current_user.id,
                limit=self._settings.ai_max_context_documents,
            )

        return resolved

    def _build_excerpts(
        self,
        *,
        docs: list[MedicalDocument],
    ) -> tuple[list[PreparedDocumentExcerpt], bool]:
        eligible_docs = [
            doc for doc in docs if doc.ocr_extracted_text and doc.ocr_extracted_text.strip()
        ]
        if not eligible_docs:
            return [], False

        per_doc_budget = max(300, self._settings.ai_max_doc_context_chars // len(eligible_docs))
        excerpts: list[PreparedDocumentExcerpt] = []
        injection_found = False
        for idx, doc in enumerate(eligible_docs, start=1):
            ex = extract_safe_document_excerpt(
                ocr_text=doc.ocr_extracted_text or "",
                max_chars=per_doc_budget,
                document_index=idx,
                document_id=str(doc.id),
                original_filename=doc.original_filename,
            )
            injection_found = injection_found or ex.injection_suspected
            excerpts.append(ex)
        return excerpts, injection_found

    async def chat(
        self,
        *,
        current_user: User,
        payload: AIChatRequest,
        request_id: str | None,
        ip_address_hash: str | None,
        user_agent: str | None,
    ) -> AIChatResponse:
        if len(payload.prompt.strip()) == 0:
            raise ValidationAppError("Prompt must not be blank.")
        if len(payload.prompt) > self._settings.ai_max_input_chars:
            raise ValidationAppError(
                f"Prompt exceeds maximum length of {self._settings.ai_max_input_chars} characters."
            )

        if not self._has_active_consent(current_user.id, "ai_disclaimer"):
            self._audit.record_and_commit(
                event_type=AUDIT_AI_CHAT_BLOCKED,
                outcome="denied",
                user_id=current_user.id,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={"reason": "missing_ai_disclaimer", "ai_mode": payload.mode},
            )
            raise AuthorizationError(
                "Active ai_disclaimer consent is required before using the AI assistant.",
                code="consent_required",
            )

        provider_status = self._ai_provider.status()
        if not provider_status.enabled or not provider_status.configured:
            self._audit.record_and_commit(
                event_type=AUDIT_AI_CHAT_BLOCKED,
                outcome="denied",
                user_id=current_user.id,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={"reason": "provider_not_configured", "ai_mode": payload.mode},
            )
            raise AIProviderNotConfiguredError()

        docs = self._resolve_authorized_documents(current_user=current_user, payload=payload)
        excerpts, doc_injection = self._build_excerpts(docs=docs)

        if payload.mode in DOCUMENT_GROUNDED_REQUIRED_MODES and not excerpts:
            raise ValidationAppError(
                "This mode requires at least one clean document with extracted OCR text. "
                "Upload and process a document first, or switch to General Health Education."
            )

        prompt_injection = doc_injection or detect_prompt_injection(payload.prompt)
        emergency = detect_emergency_symptoms(payload.prompt) or any(
            detect_emergency_symptoms(ex.excerpt_text) for ex in excerpts
        )

        system_instruction = build_system_instruction(
            mode=payload.mode,
            language=payload.language,
        )
        minimized_prompt = build_user_prompt(question=payload.prompt, excerpts=excerpts)

        try:
            gen = await self._ai_provider.generate(
                AIGenerationRequest(
                    prompt=minimized_prompt,
                    system_instruction=system_instruction,
                    request_id=request_id,
                    max_tokens=self._settings.ai_max_output_tokens,
                    temperature=0.2,
                )
            )
        except AppError as exc:
            self._audit.record_and_commit(
                event_type=AUDIT_AI_CHAT_FAILED,
                outcome="failure",
                user_id=current_user.id,
                request_id=request_id,
                ip_address_hash=ip_address_hash,
                user_agent=user_agent,
                metadata={
                    "ai_provider": provider_status.provider,
                    "model_id": provider_status.model_id or "unknown",
                    "ai_mode": payload.mode,
                    "ai_language": payload.language,
                    "status_code": exc.status_code,
                    "ai_status": exc.code,
                    "document_count": len(excerpts),
                },
            )
            raise

        secret_candidates = (
            (self._settings.nebius_api_key,) if self._settings.nebius_api_key else ()
        )
        sanitized_content, output_flags = sanitize_ai_output(
            gen.content,
            secret_values=secret_candidates,
        )
        safety_flags: list[str] = list(output_flags)
        if prompt_injection:
            safety_flags.append("prompt_injection_defended")
        if emergency:
            safety_flags.append("emergency_escalation")

        limitations: list[str] = [
            "AI-generated explanations can contain omissions or errors and are not medical advice.",
        ]
        if docs and not excerpts:
            limitations.append(
                "Attached clean documents did not contain extracted OCR text; "
                "no document-specific findings were used."
            )
        if excerpts and any(ex.page_reference is None for ex in excerpts):
            limitations.append(
                "Page numbers were unavailable in extracted OCR text for one or more sources."
            )
        if payload.mode == "health_history_summary" and not excerpts:
            limitations.append(
                "No clean documents with extracted OCR text were found in your account."
            )

        self._audit.record_and_commit(
            event_type=AUDIT_AI_CHAT_COMPLETED,
            outcome="success",
            user_id=current_user.id,
            request_id=request_id,
            ip_address_hash=ip_address_hash,
            user_agent=user_agent,
            metadata={
                "ai_provider": gen.provider,
                "model_id": gen.model_id,
                "ai_mode": payload.mode,
                "ai_language": payload.language,
                "prompt_tokens": gen.usage.prompt_tokens if gen.usage else None,
                "completion_tokens": gen.usage.completion_tokens if gen.usage else None,
                "total_tokens": gen.usage.total_tokens if gen.usage else None,
                "latency_ms": gen.latency_ms,
                "retry_count": gen.retry_count,
                "finish_reason": gen.finish_reason,
                "document_count": len(excerpts),
                "ai_status": "completed",
                "safety_flag": ",".join(safety_flags) if safety_flags else None,
            },
        )

        usage_resp: AIUsageResponse | None = None
        if gen.usage is not None:
            usage_resp = AIUsageResponse(
                prompt_tokens=gen.usage.prompt_tokens,
                completion_tokens=gen.usage.completion_tokens,
                total_tokens=gen.usage.total_tokens,
            )

        return AIChatResponse(
            content=sanitized_content,
            is_ai_generated=True,
            provider=gen.provider,
            model_id=gen.model_id,
            mode=payload.mode,
            language=payload.language,
            disclaimer=get_disclaimer(payload.language),
            source_excerpts=[
                AISourceExcerpt(
                    document_id=uuid.UUID(ex.document_id),
                    document_label=ex.document_label,
                    original_filename=ex.original_filename,
                    page_reference=ex.page_reference,
                    excerpt_text=ex.excerpt_text,
                    ocr_attribution_notice=OCR_ATTRIBUTION_NOTICE,
                )
                for ex in excerpts
            ],
            emergency_escalation=emergency,
            emergency_notice=get_emergency_notice(payload.language) if emergency else None,
            safety_flags=safety_flags,
            limitations=limitations,
            usage=usage_resp,
            latency_ms=gen.latency_ms,
            finish_reason=gen.finish_reason,
            request_id=request_id,
        )
