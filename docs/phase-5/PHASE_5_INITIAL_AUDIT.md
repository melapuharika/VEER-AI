# VEER AI — Phase 5 Initial Repository & Security Audit

**Audit Timestamp:** `2027-01-01 21:58 +05:30`
**Branch / HEAD:** `feat/phase-4-document-intelligence` @ `a603f930a50210f497955268cbae645fc9ac6201` (synced with `origin/feat/phase-4-document-intelligence`)
**Working Tree:** Clean except preserved untracked `criptsvalidate_phase4_external.py` (untouched, excluded).
**Environment Variables (Names Only):** `NEBIUS_API_KEY=UNSET`, `NEBIUS_BASE_URL=UNSET`, `NEBIUS_MODEL_ID=UNSET`, `AI_PROVIDER_ENABLED=UNSET`, `AI_PROVIDER_NAME=UNSET`, `NEBIUS_ZDR_VERIFIED=UNSET`, `NEBIUS_BAA_SIGNED=UNSET`, `.env=False`, `backend/.env=False`.

---

## 1. Scope Inspected

- Git branch, HEAD, upstream, remote URL, working-tree status, untracked files.
- Phase 5 backend: `ai_provider.py`, `ai_safety.py`, `ai_service.py`, `schemas/ai.py`, `api/v1/ai/router.py`, `core/config.py`, `core/constants.py`, `core/exceptions.py`, `middleware/security_headers.py`, `security/dependencies.py`, `repositories/document_repo.py`, `main.py`.
- Phase 5 frontend: `AssistantPage.tsx`, `aiClient.ts`, `types/ai.ts`, `types/api.ts`.
- Phase 5 tests: `test_nebius_ai.py`, `phase5Assistant.test.tsx`, `phase5-assistant.spec.ts`.
- Phase 5 docs & risks (`RISK-P5-001`, `RISK-P5-002`, `RISK-P5-003`) and inherited Phase 4 status (`CONDITIONAL ACCEPTANCE`, ClamAV Claim C = `NOT VERIFIED`, formal sign-off = `PENDING`).

## 2. Genuine Gaps Identified for Remediation

| ID | Severity | Area | Finding | Planned Remediation |
| --- | --- | --- | --- | --- |
| GAP-P5-01 | **MEDIUM** | Provider Reliability (`ai_provider.py`) | `client.post(...)` buffers the entire upstream HTTP response body in memory **before** enforcing `_MAX_RESPONSE_BYTES` (`512_000` B), risking memory spikes on oversized `200 OK` responses. | Stream upstream response via `client.stream("POST", ...)` + `aiter_bytes()`, fail fast on `Content-Length > cap` or accumulated bytes `> cap`. |
| GAP-P5-02 | **MEDIUM** | Multi-Tenant Info Disclosure (`ai_service.py`) | `GET /api/v1/ai/status` exposes global cross-user `metrics` (request counts, token usage, last latency/error) to regular `"user"` accounts. | Return `metrics` **only** to `role == "admin"` users (`None` for regular users). |
| GAP-P5-03 | **MEDIUM** | Metrics & Reliability (`RISK-P5-003`) | In-memory metrics track cumulative totals and `last_latency_ms` only (no rolling percentiles, no per-error-code counts, no process start timestamp). Still single-process by architecture. | Add bounded `deque(maxlen=256)` latency ring buffer (`p50`/`p95`/`avg`), allowlisted per-code error counters (`O(1)` memory), `process_started_at`, and `total_cancelled`. Document multi-worker/restart limitation honestly (`MITIGATED`, not `CLOSED`). |
| GAP-P5-04 | **MEDIUM** | Prompt-Injection & Safety (`RISK-P5-002`, `ai_safety.py`) | Static `<UNTRUSTED_DOCUMENT_DATA>` fence tag; omits chat-template markers (`<|im_start|>`, `[INST]`, `<<SYS>>`, `<system>`); no NFKC normalization copy for fullwidth homoglyph bypasses; missing Telugu injection keywords; limited EN/TE emergency & risky output phrases. | Use per-request random nonce fence tag (`secrets.token_hex(6)`), neutralize template/role markers, inspect NFKC-normalized copy (preserving Telugu output verbatim), expand EN/TE emergency/injection/risky-output coverage, and add adversarial tests (`MITIGATED`, never claimed perfect). |
| GAP-P5-05 | **LOW** | Cancellation & Retry-After (`ai_provider.py`) | `asyncio.CancelledError` is not recorded in provider metrics/logs before re-raising; `_parse_retry_after()` ignores RFC 9110 HTTP-date headers. | Handle `CancelledError` cleanly (record `ai_provider_cancelled`, log warning, re-raise) and parse HTTP-date `Retry-After` via stdlib `email.utils.parsedate_to_datetime`. |
| GAP-P5-06 | **LOW** | Schema vs Config Drift (`schemas/ai.py`, `config.py`) | `AIChatRequest.prompt` hardcodes `max_length=12_000` and `document_ids` hardcodes `max_length=5` while `Settings` allows up to `32_000` / `10`; `NEBIUS_MODEL_ID` does not reject non-printable/non-ASCII chars. | Align Pydantic hard ceilings to `32_000` / `10` (enforcing configured limits in `ai_service.py`) and require printable ASCII `33..126` for `NEBIUS_MODEL_ID`. |
| GAP-P5-07 | **BLOCKER (External)** | Live Model Discovery & Inference (`RISK-P5-001`) | No authorized `NEBIUS_API_KEY`, billing approval, or live `/v1/models` catalog check exists in this environment. | Keep `AI_PROVIDER_ENABLED=false` default; record precise external blocker and keep Stage 3/4 **`BLOCKED`**. |
| GAP-P5-08 | **BLOCKER (External)** | Privacy, ZDR & BAA Evidence | Public Nebius docs describe ZDR and HIPAA/BAA availability, **not** proof that this account has ZDR enabled or a signed BAA. | Produce `PHASE_5_PRIVACY_COMPLIANCE_EVIDENCE.md` separating public facts vs account-level evidence vs pending approvals. |

## 3. Existing Strengths Verified (Preserved)

- Fail-closed `DisabledAIProvider` default (`503 ai_provider_not_configured`).
- Backend-only `NEBIUS_API_KEY` (`repr=False`, `SENSITIVE_FIELD_NAMES`, `SRC_SECRET_HITS=0`, `0` secrets in `frontend/dist`).
- HTTPS-only `NEBIUS_BASE_URL`, SSRF metadata-host block, production loopback block, `follow_redirects=False`.
- Session auth (`401`), CSRF (`403`), rate limiting (`429`), `extra="forbid"` rejecting request-body `user_id` (`422`), `ai_disclaimer` / `health_data_notice` consent gates (`403`), foreign doc (`404`), quarantined doc (`403`), `Cache-Control: no-store`.
- Allowlisted `audit_events` metadata with zero prompt/response/OCR/key persistence.
- Responsive `320×640` and WCAG 2.2 AA accessible `AssistantPage.tsx` with honest `streaming_supported: false` and separated verbatim excerpts.
