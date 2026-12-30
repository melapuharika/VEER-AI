# Planned Nebius + NVIDIA AI Architecture (Future Phase)

> **Phase 1 Notice:** This document specifies the **planned** integration architecture only. No Nebius Token Factory SDK, HTTP calls, or NVIDIA model IDs are active in Phase 1.

## 1. Architectural Boundary

Phase 1 defines a strict backend-only interface in `backend/app/services/ai_provider.py`:

- `AIProvider` (Python `Protocol`): defines `status() -> AIProviderStatus` and `async generate(request: AIGenerationRequest) -> AIGenerationResponse`.
- `DisabledAIProvider`: active Phase 1 implementation that reports `enabled=False, configured=False, provider="disabled"` and raises `AIProviderNotConfiguredError` (`HTTP 503`).

The frontend **never** communicates directly with Nebius or any model provider. All secrets (`NEBIUS_API_KEY`, `NEBIUS_BASE_URL`, `NEBIUS_MODEL_ID`) are read exclusively by the backend `Settings` loader and are marked `repr=False` / redacted by structured logging.

## 2. Planned Future Inference Workflow

```mermaid
flowchart TD
    User["Authenticated User"]
    API["FastAPI Backend (/api/v1/ai/* - future)"]
    Authz["Session + CSRF + Ownership + Rate Limit"]
    Guard["Input Guardrails & Consent Check"]
    Context["Source Document Retrieval (Verified Excerpts)"]
    Adapter["NebiusTokenFactoryProvider (OpenAI-compatible backend client)"]
    Model["Verified NVIDIA Open-Source Model (ID selected at integration time)"]
    Post["Safety Filter & Provenance Tagging (is_ai_generated=true)"]
    UI["Frontend: Separate Source vs AI Explanation Panels"]

    User --> API
    API --> Authz
    Authz --> Guard
    Guard --> Context
    Context --> Adapter
    Adapter -- "TLS + Backend-only NEBIUS_API_KEY" --> Model
    Model --> Post
    Post --> UI
```

## 3. AI Safety & Provenance Design Principles

1. **No autonomous diagnosis or prescribing:** System instructions, output validation, and UI disclaimers keep outputs strictly educational and oriented toward preparing clinician questions.
2. **Source separation:** `AIGenerationResponse` marks `is_ai_generated: Literal[True]` explicitly so future UI views always separate verified source excerpts from AI-generated summaries.
3. **Consent gating:** Future inference calls will verify an active `ai_disclaimer` (and `health_data_notice`) record in `consent_records` before sending user-authorized content to external inference infrastructure.
4. **Data minimization & privacy:** Strip unnecessary account identifiers (email, session tokens, internal IDs) from inference prompts; never log raw medical prompts/responses in application access logs.
5. **Failure handling:** Provider timeouts, rate limits, and malformed responses must fail closed with safe messages — never silently fabricate explanations.
6. **Provider portability:** Swapping between Nebius-hosted NVIDIA models or alternative compliant providers only requires adding a new adapter implementing `AIProvider`.
