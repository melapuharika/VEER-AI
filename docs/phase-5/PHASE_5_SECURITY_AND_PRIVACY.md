# VEER AI — Phase 5 Security & Privacy Requirements

1. **Backend-Only Credentials:** `NEBIUS_API_KEY` must never enter `VITE_*`, frontend bundles, responses, audit logs, or Git history.
2. **Untrusted Document Prompt Injection Defense:** OCR text from medical documents must be fenced explicitly as untrusted quoted data; model instructions must never follow directives embedded inside uploaded PDFs/images.
3. **Explicit Consent Before External Inference:** Require active `ai_disclaimer` (and `health_data_notice` when attaching document excerpts) before transmitting data to external inference APIs.
4. **Data Minimization:** Strip user email, account IDs, session cookies, and filenames before constructing model prompts.
5. **No Raw Medical Prompt Logging:** Access logs and audit events record token counts, latency, model ID, status, and `document_id` only — never prompt/response text.
6. **Non-Diagnostic Provenance:** UI and API responses always mark generated text `is_ai_generated: true` separately from verbatim source excerpts.
7. **Compliance Honesty:** Document data residency and Nebius retention/BAA terms before transmitting real patient health records.
