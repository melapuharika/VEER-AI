# VEER AI — Phase 5 Security & Privacy Review

**Date:** `2027-01-01 22:07 +05:30`
**Reviewer:** Automated static/code/adversarial-test security pass (independent human security sign-off **`PENDING APPROVAL`**)
**Open Critical / High Code Findings:** **`0`**
**Live Provider Security Verification:** **`BLOCKED`** (requires active Nebius credentials & org ZDR verification)
**Inherited Phase 4 Risk (`RISK-P4-001`):** **`OPEN`** (ClamAV Claim C = **`NOT VERIFIED`**; Phase 4 remains **`CONDITIONAL ACCEPTANCE`**)

---

## 1. Security Control Verification

| Control Area | Verification Evidence | Status |
| --- | --- | --- |
| **Backend-only API credentials** | `nebius_api_key` uses `Field(repr=False)`, listed in `SENSITIVE_FIELD_NAMES`; `SRC_SECRET_HITS=0` in `backend/app` & `frontend/src`; `frontend/dist` contains `0` secrets (`mask-type` false-positive inspected and confirmed benign). | **PASS** |
| **Config & SSRF hardening** | `Settings._validate_security_invariants()` enforces `AI_PROVIDER_NAME=nebius`, non-empty key/model, `https://` only, no embedded URL credentials, blocks `169.254.169.254` / `metadata.google.internal` / `metadata.internal`, blocks loopback and placeholder keys in production. `httpx.AsyncClient(follow_redirects=False)` prevents auth-header redirect leaks. | **PASS** |
| **Auth, CSRF, Session Identity, Rate Limiting & Metrics Isolation** | `/api/v1/ai/status` requires session (`401`); aggregate `metrics` exposed **only** to `role == "admin"` (`None` for regular users); `/api/v1/ai/chat` enforces CSRF (`403`), rate limit (`429`), `extra="forbid"` rejecting request-body `user_id` (`422`). | **PASS** |
| **Consent & Document Ownership** | Active `ai_disclaimer` required for every inference call (`403`); active `health_data_notice` required when attaching docs or using `health_history_summary` (`403`); foreign/missing `document_id` returns `404`; quarantined/non-clean docs return `403`. | **PASS** |
| **Prompt-Injection Defense** | Per-request random nonce `<UNTRUSTED_DOCUMENT_DATA_{nonce}>` fences, inline/multiline template-marker stripping (`<|im_start|>`, `[INST]`, `<<SYS>>`, `<system>`, `### System:` — inline bypass caught & fixed!), NFKC homoglyph detection copy, EN + Telugu injection detection setting `prompt_injection_defended`. | **PASS** *(defense-in-depth; not claimed perfect)* |
| **Healthcare Safety Safeguards** | Non-diagnostic system rules (EN/TE), expanded EN/TE emergency escalation (`108`/`911`), expanded risky-output phrasing (`diagnosis_or_rx_caution`), UI separates `AI Generated` explanation from verbatim `Source Document Excerpts (Unverified OCR)`. | **PASS** *(heuristic; `RISK-P5-002` `MITIGATED`)* |
| **Logging, Streaming Bounds & Retry Safety** | `client.stream` + `aiter_bytes` + `Content-Length` fast-fail caps upstream responses at `512_000` B; `CancelledError` tracked & propagated; RFC 9110 `Retry-After` integer + HTTP-date parsed; `audit_events` allowlisted with zero prompt/response/OCR/key text; `Cache-Control: no-store` on `/api/v1/ai/*`. | **PASS** |
| **Dependency Audits** | `pip-audit` (`0` CVEs, skips editable `veer-ai-backend 0.1.0`), `npm audit --audit-level=moderate` (`0` vulnerabilities). | **PASS** |

## 2. Official Nebius Data-Retention & Healthcare Compliance Findings (`2027-01-01`)

Per official Nebius Token Factory documentation reviewed via web search on `2027-01-01`:
- **Data Role & Training:** Nebius operates as a **Data Processor** under its DPA for API content; customer prompts/outputs are **not** used to train models (unless explicitly submitted for custom fine-tuning).
- **Zero Data Retention (ZDR):** Supported as an **organization-level console setting** — when enabled, supported chat-completion prompts/outputs are processed in memory and not persisted. Must be explicitly verified ON before any sensitive staging/production use.
- **HIPAA / BAA:** Nebius supports HIPAA workloads **strictly subject to a signed Business Associate Agreement (BAA)** and adherence to Nebius HIPAA Implementation Guidelines. Compliance is **not** automatic at signup.
- **Security Logs:** Infrastructure/security metadata logs may be retained (e.g. up to 24 months) without API prompt/completion payloads.

> **Mandatory Gate Before Real Patient Data:** Do **not** transmit real patient health information (PHI/ePHI) to Nebius until: (1) ZDR is enabled & verified in the Nebius console, (2) a signed BAA / regional data-residency approval is in place, (3) privacy/consent policies are finalized, **and** (4) `RISK-P4-001` (ClamAV Claim C) is resolved.

## 3. Residual Risks & Remediation Owners

| Risk ID | Severity | Description | Owner | Status |
| --- | --- | --- | --- | --- |
| `RISK-P4-001` | Medium (High pre-PHI) | ClamAV `1.5.5` Claim C (live official EICAR detection) unverified — inherited from Phase 4 Conditional Acceptance. | `VEER AI Project Team — Security & Infrastructure Lead` | **`OPEN`** |
| `RISK-P5-001` | Medium (Blocker for Phase 5 full closeout) | Live Nebius Token Factory inference & exact Nemotron model catalog behavior unverified (no credentials/billing). | `VEER AI Project Team — AI & Platform Lead` | **`BLOCKED`** |
| `RISK-P5-002` | Low–Medium | Regex/delimiter defenses (even with nonce fences, inline marker stripping, NFKC copy, & expanded EN/TE patterns) remain heuristic defense-in-depth, not infallible clinical classifiers. | `VEER AI Project Team — Healthcare Safety Reviewer` | **`MITIGATED`** |
| `RISK-P5-003` | Low | Metrics now use bounded `deque(maxlen=256)` ring buffer, allowlisted error-code counts, `process_started_at`, and admin-only exposure, but remain per-process (reset on restart / not multi-worker aggregated). | `VEER AI Project Team — Platform Lead` | **`MITIGATED`** |
