# Threat Model — VEER AI Phase 1 (STRIDE)

## 1. Scope & Assets

**Assets in Phase 1:**
- User identity records (`users.email`, `users.password_hash`)
- Opaque session tokens and session records (`user_sessions`)
- Signing secrets (`SESSION_SECRET_KEY`, `CSRF_SECRET_KEY`)
- Consent audit trail (`consent_records`)
- Security audit trail (`audit_events`)
- Database credentials (`DATABASE_URL`)

**Explicitly out of scope in Phase 1:** Uploaded medical documents, clinical records, and live AI model prompts/outputs.

## 2. Trust Boundaries

1. **Untrusted Browser / Network -> Reverse Proxy / SPA Shell**
2. **Reverse Proxy -> FastAPI Backend (`/api/v1`)**
3. **FastAPI Backend -> PostgreSQL Database**
4. **Developer Host / CI Runner -> Git Repository & Secrets**

## 3. STRIDE Analysis

| Threat | Category | Risk | Mitigation Implemented in Phase 1 | Verification |
| --- | --- | --- | --- | --- |
| Credential brute-force / stuffing | Spoofing | High | Argon2id (64 MiB), per-IP sliding-window rate limits, generic login error message, dummy Argon2id check | Unit + Security tests |
| Session token theft via XSS | Spoofing / Info Disclosure | High | `HttpOnly` cookie, no tokens in `localStorage`, restrictive CSP | Security test on cookie & headers |
| Session hijacking from DB leak | Info Disclosure | High | Only HMAC-SHA256 keyed digest stored (`session_token_hash`) | Security test inspecting DB row |
| Session fixation | Spoofing | Medium | Pre-existing session revoked (`rotated_on_login`) on login; fresh token issued | Integration test |
| Cross-Site Request Forgery (CSRF) | Tampering | High | `Origin`/`Referer` check + HMAC-signed double-submit cookie + session-bound `csrf_token_hash` | Security test matrix |
| Cross-user / IDOR access | Elevation of Privilege | Critical | Identity taken only from server session; `/users/me` scoping; `extra="forbid"` rejects `user_id` tampering; RBAC helper | Security isolation test |
| Privilege escalation on registration | Elevation of Privilege | High | Role forced to `"user"` server-side; `role` excluded from `RegisterRequest` | Schema + integration tests |
| Spoofed `X-Forwarded-For` bypassing rate limit | Repudiation / DoS | Medium | Ignored unless direct peer IP is in `TRUSTED_PROXIES` | Code review & config invariant |
| Sensitive data leakage in logs / errors | Info Disclosure | High | `structlog` key redaction, sanitized validation errors (no raw input echo), audit metadata allowlist, masked 500s | Security test with `caplog` & DB inspect |
| Insecure production deployment | Tampering / Info Disclosure | High | Startup validator rejects weak secrets, `DEBUG`, HTTP CORS, SQLite, `Secure=False`, weak DB passwords | Unit tests (`test_config.py`) |
| Database exposed to public network | Info Disclosure | High | Compose binds Postgres to `127.0.0.1:5432` only; internal bridge network | Compose config review |
| Supply-chain dependency vulnerabilities | Tampering | Medium | `npm ci`, locked dependencies, `pip-audit` & `npm audit` in CI | CI workflow + local audit |
| Unbounded login/hash DoS | Denial of Service | Medium | `MAX_PASSWORD_LENGTH=128`, rate limiting, bounded rate limiter key table, Nginx 1 MiB body limit | Unit + Security tests |
| Malicious AI output / misdiagnosis | Safety | Critical (Future) | Phase 1 AI provider disabled (`503`); explicit non-diagnostic disclaimer & consent record | Unit test + UI banner |

## 4. Residual Risks

- Single-node in-memory rate limiter does not protect distributed horizontally scaled deployments (mitigated in prod by injecting Redis backend).
- No account-level distributed lockout yet (IP-only rate limit could be bypassed by botnet rotating IPs; planned hardening in auth expansion phase).
- No MFA/passkeys or email ownership verification in Phase 1 (`is_verified` defaults to `False`).
