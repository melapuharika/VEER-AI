# VEER AI — Phase 5 Test Strategy

- **Unit & Contract Tests (CI deterministic, mocked `httpx`):** Provider disabled (`503`), missing API key fail-closed, timeout, HTTP `429`/`5xx`, malformed JSON, strict `is_ai_generated=True` tag, prompt-injection delimiters wrapping OCR text as untrusted data.
- **Authorization & Consent Tests:** Unauthenticated (`401`), missing CSRF (`403`), missing `ai_disclaimer` (`403`), attaching foreign user's `document_id` (`404`), attaching quarantined/infected `document_id` (`403`).
- **Safety Evaluation Checklist:** Diagnostic/prescribing refusal behavior, hallucination check against known fixture text, clinician-question framing, zero PII/API-key leakage in prompts/logs/frontend bundle.
- **Gated Live Smoke Test (manual / opt-in env):** Single redacted HTTP 200 completion trace against Nebius Token Factory verifying exact NVIDIA model ID, latency, and token usage.
- **Frontend & Accessibility:** Vitest + Playwright + `axe-core` WCAG 2.2 AA verifying provenance badges, fail-closed unavailable state, loading/error states, and `320×640` layout.
