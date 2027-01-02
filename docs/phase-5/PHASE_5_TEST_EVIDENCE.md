# VEER AI — Phase 5 Test Evidence

**Date:** `2027-01-01 22:02–22:06 +05:30`
**Important Distinction:** Every provider response in automated CI tests below uses **mocked stubs** (`httpx.MockTransport` on backend, Playwright `page.route` / Vitest `fetch` mocks on frontend). **Live Nebius Token Factory inference was NOT executed (`BLOCKED`).** `docs/phase-5/evidence/` intentionally contains no fabricated live traces.

---

## 1. Backend Verification

| Command | Result | Exit Code | Notes |
| --- | --- | --- | --- |
| `uv run --no-sync ruff check . ..\scripts\validate_phase4_external.py` | `All checks passed!` | `0` | After fixing `SIM102`, `RUF001` fullwidth test helper, and `_FENCE_TAG_RE` inline flag |
| `uv run --no-sync ruff format --check . ..\scripts\validate_phase4_external.py` | `109 files already formatted` | `0` | Clean |
| `uv run --no-sync mypy app` | `Success: no issues found in 81 source files` | `0` | Strict mode |
| `uv run --no-sync pytest --cov=app --cov-report=term-missing` | **`96 passed, 5 warnings in 41.99s`**, **`94%` total cov** | `0` | `ai/router.py` `100%`, `schemas/ai.py` `100%`, `ai_safety.py` `95%`, `ai_provider.py` `92%`, `ai_service.py` `91%`, `malware_scanner.py` `97%` (`TOTAL: 3920 stmts, 251 miss`) |
| `uv run --no-sync pip-audit` | `No known vulnerabilities found` | `0` | Skips editable `veer-ai-backend (0.1.0)` |

*(Pre-existing non-blocking pytest warnings: `1× StarletteDeprecationWarning` on `httpx` vs `httpx2`, `4×` Python 3.15 SQLite `ResourceWarning`s in `test_documents.py` and `test_security_controls.py`.)*

### Coverage Matrix — `backend/tests/integration/test_nebius_ai.py` (5 Tests, Mocked `httpx.MockTransport`)
- **Configuration & Factory:** Disabled default (`0` creds); missing key/model/base URL, `http://`, SSRF metadata IP, embedded URL creds, invalid/non-ASCII/control-char model ID, production placeholder key & loopback host rejected; `TEST_API_KEY` absent from `repr(settings)`.
- **Streaming, Reliability & Metrics:** URL normalization, `Authorization: Bearer`, `X-Request-ID`, `stream: false`, usage parsing, key scrubbing, zero retries on `400`/`401`/`403`/`404`/`422`, transient `503` recovery, exhausted `429` (`Retry-After` integer + HTTP-date), timeout → `504`, malformed/empty JSON, **oversized `Content-Length` and chunked streamed `200 OK` rejected**, **`asyncio.CancelledError` tracked & propagated**, **bounded `deque(maxlen=256)` ring buffer (`p50`/`p95`/`avg`, `process_started_at`, allowlisted `error_counts_by_code`)**.
- **Safety & Privacy:** Per-request random nonce fences, inline & multiline chat-template markers (`<|im_start|>`, `[INST]`, `<<SYS>>`, `<system>`, `### System:`) neutralized (real inline bypass defect caught & fixed!), NFKC fullwidth ASCII homoglyph injection + Telugu injection detected, EN + TE expanded emergency symptoms (`heart attack`, `seizure`, `ఛాతీ నొప్పి`, `గుండెపోటు`, `మూర్ఛ`), risky output phrasing (`diagnosis_or_rx_caution`), email/`user_id`/`original_filename` absent from LLM prompt, `audit_events` free of prompt/response/OCR/key text.
- **Authz, Consent & Tenant Isolation:** Unauthenticated (`401`), missing CSRF (`403`), extra `user_id` body field (`422`), disabled provider (`503`), missing/revoked `ai_disclaimer` (`403`), missing `health_data_notice` (`403`), foreign doc (`404`), quarantined doc (`403`), missing OCR (`422`), `health_history_summary` owner-only isolation, `Cache-Control: no-store`, **regular user `metrics=None` vs admin bounded `metrics`**.

---

## 2. Frontend Verification

| Command | Result | Exit Code | Notes |
| --- | --- | --- | --- |
| `npm run lint` (`eslint .`) | Clean | `0` | Zero warnings/errors |
| `npm run typecheck` (`tsc -b --noEmit`) | Clean | `0` | Includes updated optional `AIMetrics` fields |
| `npm test` (`vitest run`) | **`Test Files 7 passed (7), Tests 32 passed (32)`** (`15.06s`) | `0` | Includes `phase5Assistant.test.tsx` (`2/2`) + Phase 2–4 tests (`30/30`) |
| `npm run build` (`tsc -b && vite build`) | Built in `13.53s` | `0` | `AssistantPage-Bzp6ub21.js` `15.99 kB` (`5.51 kB` gzip); `index-BCHZZ8I3.js` `405.13 kB` (`123.78 kB` gzip) |
| `npm audit --audit-level=moderate` | `found 0 vulnerabilities` | `0` | Clean |
| `frontend/dist` strict secret scan | `BUNDLE_STRICT_HITS=0` | `0` | Zero `NEBIUS_API_KEY`, `VITE_NEBIUS`, `api.tokenfactory.nebius.com`, or `Bearer ` |
| `npx playwright test --workers=2 --reporter=list` | **`9 passed (52.5s)`** | `0` | All Phase 2/3/4/5 E2E + `axe-core` WCAG 2.2 AA, `320×640` overflow `false`, `PREVIEW_STOPPED=True` |

Fresh Chromium Web Vitals (`2027-01-01 22:05 +05:30`):
- `/` → `ttfbMs: 11.2`, `fcpMs: 392`, `lcpMs: 392`, `cls: 0`
- `/login` → `ttfbMs: 3.8`, `fcpMs: 156`, `lcpMs: 156`, `cls: 0`
- `/dashboard` → `ttfbMs: 5.5`, `fcpMs: 132`, `lcpMs: 200`, `cls: 0.0224`

---

## 3. Live Nebius Inference Verification

- **Status:** **`BLOCKED`** (`NEBIUS_API_KEY`, `NEBIUS_BASE_URL`, `NEBIUS_MODEL_ID`, `AI_PROVIDER_ENABLED`, `NEBIUS_ZDR_VERIFIED`, `NEBIUS_BAA_SIGNED` all `UNSET`; `.env=False`, `backend/.env=False`).
