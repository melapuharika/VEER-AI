# Hackathon Compliance Readiness — Nebius & NVIDIA

> **Status:** Architecture & documentation prepared in **Phase 1**. Live Nebius Token Factory and NVIDIA open-source model integration are **NOT implemented yet** and are intentionally deferred to the dedicated AI integration phase.

## 1. Honest Phase 1 Status

| Requirement Area | Phase 1 Status | Notes |
| --- | --- | --- |
| Secure monorepo foundation | Implemented | React/TS frontend + FastAPI backend + PostgreSQL schema |
| Backend-only API key boundary | Implemented | `NEBIUS_API_KEY` exists only as optional backend env var (no `VITE_` exposure) |
| Model-provider abstraction | Implemented | `AIProvider` protocol + fail-closed `DisabledAIProvider` (`backend/app/services/ai_provider.py`) |
| Nebius Token Factory live client | Not Implemented | Deferred to AI integration phase; zero external API calls made in Phase 1 |
| NVIDIA open-source model selection | Not Implemented | No model IDs fabricated or hardcoded; to be selected and verified against live Nebius catalog |
| Live inference verification evidence | Not Available | Must be captured only after real authenticated API execution |

## 2. Required Evidence for Future AI Integration Acceptance

Before claiming hackathon compliance for Nebius + NVIDIA integration in the AI phase, collect and verify:
1. Selected **exact NVIDIA open-source model ID** confirmed available in the active Nebius Token Factory catalog (do not guess IDs).
2. Live backend request/response trace (with API keys and personal/health data redacted) showing HTTP 200 completion, latency, token usage, and returned model identifier.
3. Verification that no API keys appear in frontend bundles (`frontend/dist`), Git history, logs, or screenshots.
4. Automated contract tests (mocked for CI determinism) plus at least one documented manual/gated live smoke test against Nebius Token Factory.
5. Clear UI provenance labeling distinguishing **verbatim source document excerpts** from **AI-generated explanations**, paired with non-diagnostic safety messaging.
6. Evaluation checklist covering hallucination guardrails, prompt-injection resistance from untrusted medical PDFs/text, refusal behavior for diagnostic/prescribing requests, and citation fidelity.
