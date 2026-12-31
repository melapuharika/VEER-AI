# VEER AI — Phase 5 Scope & Acceptance Criteria (Handoff Draft)

> **Handoff Only:** Zero Phase 5 code has been implemented on `feat/phase-4-document-intelligence`. Scope derived strictly from `docs/hackathon/HACKATHON_COMPLIANCE.md`, `docs/hackathon/NEBIUS_NVIDIA_ARCHITECTURE.md`, and `backend/app/services/ai_provider.py`.

## 1. Phase 5 Objective

Integrate **Nebius Token Factory** hosting an authenticated, verified **NVIDIA open-source model** behind VEER AI's backend-only `AIProvider` abstraction, connecting verified user-owned Phase 4 document excerpts (`ocr_extracted_text`) to the Phase 2 `AssistantPage` with strict safety guardrails, source attribution, consent gating, and prompt-injection defense.

## 2. In-Scope

- Select and verify an exact NVIDIA open-source model ID available in the active Nebius Token Factory catalog (never guess or hardcode unverified IDs).
- Implement `NebiusTokenFactoryProvider` (OpenAI-compatible backend HTTP client) adhering to `AIProvider`.
- Add `/api/v1/ai/status` and `/api/v1/ai/chat` (or `/explain`) with session auth, CSRF, rate limiting, `ai_disclaimer` + `health_data_notice` consent checks, and optional document context ID ownership verification.
- Separate **verbatim source document excerpts** from **AI-generated explanations** (`is_ai_generated: Literal[True]`).
- Connect `AssistantPage.tsx` honestly to live `/api/v1/ai/*` status & chat endpoints (retaining fail-closed `503` UI when `AI_PROVIDER_ENABLED=false`).
- Collect redacted live Nebius + NVIDIA inference verification evidence required for hackathon compliance.

## 3. Strictly Out-of-Scope

- Autonomous diagnosis, medication prescribing, clinical triage claims, or fabricating missing lab values.
- Exposing `NEBIUS_API_KEY` to frontend bundles (`VITE_*` strictly forbidden).
