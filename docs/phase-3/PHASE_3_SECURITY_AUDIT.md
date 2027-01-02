# VEER AI — Phase 3 Security Audit

**Branch:** `feat/phase-3-backend` (`fe26053`)  
**Date:** 2026-12-31  
**Scope:** Backend Phase 3 code, database schemas, credential lifecycle, data export, Redis rate limiter adapter, frontend integration, and dependency CVEs.

## 1. Security Controls Verified

| Control | Implementation Evidence | Status |
| --- | --- | --- |
| Password hashing | Argon2id (`argon2-cffi`), policy validation rejects email local-part reuse and weak passwords, timing-equalized dummy check on unknown login email | **PASS** |
| Session storage & rotation | Opaque CSPRNG tokens stored only as keyed HMAC-SHA256 digests (`session_token_hash`, `csrf_token_hash`); login rotates pre-existing sessions | **PASS** |
| Cross-user IDOR defense | `DELETE /auth/sessions/{id}`, `GET/DELETE /users/me/export/{id}` filter strictly by `user_id` and return `404` on foreign or missing IDs | **PASS** |
| CSRF protection | All state-changing endpoints enforce Origin + double-submit; authenticated mutations enforce session-bound CSRF digest comparison | **PASS** |
| Verification / reset tokens | Stored only as HMAC digests (`token_hash`); single-use atomic `UPDATE ... WHERE consumed_at IS NULL AND expires_at > :now`; password reset returns generic non-enumerating message and revokes all sessions | **PASS** |
| Email honesty | `UnconfiguredEmailSender` returns `delivered=False, provider="disabled"` without logging raw tokens or fabricating delivery | **PASS** |
| Export hygiene | `MAX_EXPORT_BYTES = 2_000_000`, `Cache-Control: no-store`, `Content-Disposition: attachment`, `410 Gone` + payload scrub on expiry, verified live output excludes `password_hash` and `csrf_token_hash` | **PASS** |
| Reversible account deactivation | Requires current password + explicit `confirm: true`; sets `is_active=False`, records `deactivated_at`, revokes all active sessions, preserves immutable audit & consent records | **PASS** |
| Rate limiting | In-memory sliding window active by default; optional atomic Lua `RedisSlidingWindowRateLimiter` never logs Redis URLs/credentials (`repr=False`) and supports explicit fallback policy | **PASS** |
| Frontend storage & XSS | Scan of `frontend/src` and `frontend/dist/assets/*.js`: 0 auth tokens in `localStorage`/`sessionStorage` (only non-sensitive sidebar collapse flag `'1'`/`'0'`), 0 `eval`/`new Function`/`document.write`, 0 app `dangerouslySetInnerHTML`, 0 leaked secrets | **PASS** |
| Backend dependencies (`pip-audit`) | `uv run --no-sync pip-audit` -> `No known vulnerabilities found` (skips local editable `veer-ai-backend`) | **PASS** |
| Frontend dependencies (`npm audit`) | `npm audit --audit-level=moderate` -> `found 0 vulnerabilities` | **PASS** |

## 2. Findings & Classifications

| ID | Severity | Finding | Status |
| --- | --- | --- | --- |
| P3-SEC-01 | `LOW` | `users/router.py` `download_my_data_export` calls `JSONResponse(content=json.loads(json.dumps(payload, indent=2)))`, performing redundant serialize/deserialize and ignoring `indent=2`. No security impact. | Open (cleanup candidate) |
| P3-SEC-02 | `INFORMATIONAL` | `confirm_password_reset` calls `self._db.rollback()` when `new_password` fails password policy, leaving the single-use token valid until expiry so a legitimate user can retry with a compliant password. Consider documenting or adding explicit reset-confirm retry cap if SMTP is later enabled. | Documented |
| P3-SEC-03 | `INFORMATIONAL` | `StarletteDeprecationWarning: Using httpx with starlette.testclient is deprecated; install httpx2 instead.` (1 warning in pytest). | Tracked |
| P3-SEC-04 | `INFORMATIONAL` | `local_dev` / unconfigured host lacks SMTP provider, Redis server, and PostgreSQL 16 runtime. No fake connectivity is claimed. | External limitation |

## 3. Compliance Boundary

- VEER AI does **not** claim HIPAA, SOC 2, ISO 27001, or any formal regulatory certification. No medical records or PHI are collected in Phase 3.

**Unresolved Critical / High / Medium Security Defects:** **0**
