# VEER AI — Phase 5 Test Evidence

**Date:** `2027-01-01 21:06–21:20 +05:30`
**Important Distinction:** Every provider response in automated CI tests below uses **mocked stubs** (`httpx.MockTransport` on backend, Playwright `page.route` / Vitest `fetch` mocks on frontend). **Live Nebius Token Factory inference was NOT executed (`BLOCKED`).**

---

## 1. Backend Verification

| Command | Result | Exit Code | Notes |
| --- | --- | --- | --- |
| `uv run --no-sync ruff check . ..\scripts\validate_phase4_external.py` | `All checks passed!` | `0` | After wrapping 6 `E501` lines in `ai_safety.py` / `ai_service.py` |
| `uv run --no-sync ruff format --check . ..\scripts\validate_phase4_external.py` | `109 files already formatted` | `0` | Formatted `config.py`, `ai_safety.py`, `ai_service.py` |
| `uv run --no-sync mypy app` | `Success: no issues found in 81 source files` | `0` | Strict mode enabled |
| `uv run --no-sync pytest --cov=app --cov-report=term-missing` | **`95 passed, 5 warnings in 42.39s`**, **`93%` total cov** | `0` | `ai/router.py` `100%`, `schemas/ai.py` `100%`, `ai_safety.py` `92%`, `ai_provider.py` `91%`, `ai_service.py` `89%` (`TOTAL: 3838 stmts, 254 miss`) |
| `uv run --no-sync pytest tests/integration/test_nebius_ai.py -v` | **`4 passed, 1 warning in 2.90s`** | `0` | Re-run post-format |
| `uv run --no-sync pip-audit` | `No known vulnerabilities found` | `0` | Skips editable `veer-ai-backend (0.1.0)` |
| OpenAPI path inventory check | `31` unique paths (incl. `/api/v1/ai/status`, `/api/v1/ai/chat`) | `0` | All Phase 1–4 routes preserved |

*(Note: 5 pre-existing non-blocking pytest warnings — `1× StarletteDeprecationWarning` on `httpx` vs `httpx2`, `4×` Python 3.15 SQLite `ResourceWarning`s in `test_documents.py` and `test_security_controls.py`.)*

### Coverage Matrix — `backend/tests/integration/test_nebius_ai.py` (Mocked `httpx.MockTransport`)
- **Configuration & Factory:** Default disabled passes with zero creds; missing key/model/base URL, `http://`, SSRF metadata IP (`169.254.169.254`), embedded URL creds, invalid model ID, production placeholder key, and production loopback host all fail validation; `TEST_API_KEY` absent from `repr(settings)`.
- **Provider Behavior:** URL slash normalization, `Authorization: Bearer`, `X-Request-ID`, `stream: false`, usage parsing, metrics snapshot, secret scrubbing if echoed in content, **zero retries** on `400`/`401`/`403`/`404`/`422`, transient `503` recovery on retry 1, exhausted `429` respecting `Retry-After`, exhausted timeout → `504`, malformed JSON / empty choices / blank content fail closed.
- **Safety & Privacy:** `</UNTRUSTED_DOCUMENT_DATA>` breakout neutralized to `[filtered-tag]`, prompt injection detected & flagged, English + Telugu emergency symptoms trigger `emergency_escalation=True` + `108` notice, risky diagnostic output triggers `diagnosis_or_rx_caution` + scrubs `Bearer` token, email/`user_id`/`original_filename` absent from LLM prompt, `audit_events` rows contain zero prompt/response/OCR/API-key text.
- **Authz & Consent:** Unauthenticated (`401`), missing CSRF (`403`), extra `user_id` body field (`422`), disabled provider (`503`), missing `ai_disclaimer` (`403`), revoked `ai_disclaimer` (`403`), missing `health_data_notice` with doc (`403`), foreign `document_id` (`404`), quarantined doc (`403`), missing OCR in required mode (`422`), `health_history_summary` owner-only isolation, `Cache-Control: no-store`.

---

## 2. Frontend Verification

| Command | Result | Exit Code | Notes |
| --- | --- | --- | --- |
| `npm run lint` (`eslint .`) | Clean | `0` | Zero warnings/errors |
| `npm run typecheck` (`tsc -b --noEmit`) | Clean | `0` | Fixed `Badge variant="blue"` in `AssistantPage.tsx` |
| `npm test` (`vitest run`) | **`Test Files 7 passed (7), Tests 32 passed (32)`** (`13.27s`) | `0` | Includes `phase5Assistant.test.tsx` (`2/2`) + all Phase 2–4 tests (`30/30`) |
| `npm run build` (`tsc -b && vite build`) | Built in `11.09s` | `0` | `AssistantPage-Bzp6ub21.js` `15.99 kB` (`5.51 kB` gzip); `index-BCHZZ8I3.js` `405.13 kB` (`123.78 kB` gzip) |
| `npm audit --audit-level=moderate` | `found 0 vulnerabilities` | `0` | Clean |
| `frontend/dist` bundle secret scan | `0` secrets (`1` regex substring hit verified as React's `"mask-type"`) | `0` | Zero `NEBIUS_API_KEY`, `VITE_NEBIUS`, `api.tokenfactory.nebius.com`, or `Bearer ` |
| `npx playwright test --workers=2 --reporter=list` (prior run on fresh Phase 5 `dist/`) | `8 passed` pre-existing, `1` strict-mode selector in new `phase5-assistant.spec.ts` | `1` | `getByText('Connected')` matched badge + alert text |
| `npx playwright test tests/e2e/phase5-assistant.spec.ts --reporter=list` (after `{ exact: true }` fix) | **`1 passed (5.0s)`** | `0` | Connected status, Telugu grounded response, separated excerpts, `Page 1`, `Tokens: 137`, `320×640` overflow `false`, `0` WCAG 2.2 AA violations |

Combined Playwright result against fresh Phase 5 production build: **`9/9` passed** (8 existing + 1 Phase 5 re-run after strict selector fix).

Fresh Chromium Web Vitals from Playwright (`2027-01-01 21:18 +05:30`):
- `/` → `ttfbMs: 7.6`, `fcpMs: 344`, `lcpMs: 344`, `cls: 0`
- `/login` → `ttfbMs: 9.3`, `fcpMs: 148`, `lcpMs: 148`, `cls: 0`
- `/dashboard` → `ttfbMs: 72`, `fcpMs: 180`, `lcpMs: 244`, `cls: 0.0224`

---

## 3. Live Nebius Inference Verification

- **Status:** **`BLOCKED`**
- **Environment Checked (names only):** `NEBIUS_API_KEY=UNSET`, `NEBIUS_BASE_URL=UNSET`, `NEBIUS_MODEL_ID=UNSET`, `AI_PROVIDER_ENABLED=UNSET`, `.env=False`, `backend/.env=False`.
- **Remaining Prerequisite:** Provision an authorized Nebius Token Factory account/billing setup, confirm exact NVIDIA Nemotron model ID via `GET https://api.tokenfactory.nebius.com/v1/models`, supply backend env vars securely, and execute one minimal synthetic non-PHI prompt recording redacted HTTP `200`, returned `model`, latency, and token usage.
