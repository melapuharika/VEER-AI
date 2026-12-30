# Security Architecture & Controls — VEER AI Phase 1

## 1. Security Posture Summary

VEER AI Phase 1 implements defense-in-depth tailored to a healthcare-adjacent platform:

- **Deny by default:** Protected endpoints require a validated server-managed session cookie; no unauthenticated access to `/api/v1/auth/me` or `/api/v1/users/*`.
- **Password security:** Argon2id (`argon2-cffi`, `Type.ID`, 64 MiB default memory, `time_cost=3`, `parallelism=4`), complexity/common-password/email-overlap policy checks, automatic rehashing, and constant-time dummy verification for unknown emails.
- **Session management:** 256-bit CSPRNG opaque tokens sent via `HttpOnly`, `SameSite=Lax`, `Path=/` cookies (`Secure` mandatory in production). Only domain-separated HMAC-SHA256 digests (`session_token_hash`) are stored in PostgreSQL. Enforces both absolute TTL (7 days default) and idle timeout (24 hours default). Login rotates any pre-existing session to prevent session fixation.
- **CSRF defense:** Enforces `Origin`/`Referer` allowlist checking, HMAC-signed double-submit cookie/header verification (`X-CSRF-Token`), and session-bound digest validation (`csrf_token_hash`) on authenticated state-changing endpoints.
- **Authorization & tenant isolation:** Every `/api/v1/users/me*` route derives identity strictly from the validated server session (`current_user.id`); client-supplied `user_id` fields are rejected by Pydantic `extra="forbid"`. A reusable `require_role(...)` dependency enforces RBAC.
- **Security headers:**
  - API: `Content-Security-Policy: default-src 'none'; frame-ancestors 'none'; base-uri 'none'`, `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`, `Cross-Origin-Resource-Policy: same-site`, `Cache-Control: no-store` on auth/user routes, and `Strict-Transport-Security` in HTTPS production environments.
  - Nginx frontend shell: restrictive SPA CSP (`script-src 'self'`, `object-src` blocked by `default-src 'self'`, `frame-ancestors 'none'`, `form-action 'self'`), `server_tokens off`, unprivileged container user (`101:101`).
- **CORS & Host validation:** Explicit comma-separated `ALLOWED_ORIGINS` (wildcards rejected in all environments; `http://` rejected in production). `TrustedHostMiddleware` restricts allowed `Host` headers.
- **Rate limiting:** Sliding-window limiter applied to `/auth/register`, `/auth/login`, `/auth/csrf`, and `/auth/logout` with `429 Too Many Requests` + `Retry-After`. `X-Forwarded-For` is ignored unless the peer IP is in `TRUSTED_PROXIES`. Multi-instance deployments must inject a shared Redis-backed `RateLimiter`.
- **Secret management & configuration invariants:** `Settings` rejects production startup with `DEBUG=True`, `DB_ECHO=True`, `SESSION_COOKIE_SECURE=False`, SQLite URLs, placeholder/weak DB passwords, dev/low-entropy/duplicate `SESSION_SECRET_KEY` and `CSRF_SECRET_KEY`, `http://` CORS origins, or `testserver` in `TRUSTED_HOSTS`. OpenAPI docs are disabled in production.
- **Audit logging & redaction:** `structlog` processor redacts sensitive keys (`password`, `secret`, `token`, `cookie`, `authorization`, `api_key`, etc.). `AuditEvent.metadata_json` enforces an explicit key allowlist. IP addresses are persisted only as keyed HMAC-SHA256 digests.
- **Error handling:** Internal stack traces, SQL errors, and raw rejected Pydantic inputs are never returned in HTTP error responses.

## 2. Deployment Requirements (Pre-Production Checklist)

Before any staging or production deployment:
1. Terminate TLS 1.2+/1.3 at a trusted ingress/reverse proxy and enable `ENVIRONMENT=production`, `SESSION_COOKIE_SECURE=true`, `HSTS_ENABLED=true`, and `__Host-veer_session` cookie name (with empty `SESSION_COOKIE_DOMAIN`).
2. Generate distinct 64-hex-character random secrets for `SESSION_SECRET_KEY` and `CSRF_SECRET_KEY` via a secret manager.
3. Configure managed PostgreSQL with strong unique credentials, TLS (`sslmode=require`), automated encrypted backups, and private network access only.
4. Inject a shared Redis-backed `RateLimiter` if running more than one backend replica.
5. Configure centralized immutable log shipping and alerting on repeated `auth.login` failures, `auth.csrf.failed`, and `auth.rate_limited` events.
6. Complete formal privacy, HIPAA/DPDP/GDPR legal review before onboarding any real medical data in subsequent phases.

## 3. Responsible Disclosure & Known Phase 1 Limitations

- Single-instance in-memory rate limiting resets on process restart and is not shared across replicas.
- Email verification workflow, password reset, MFA/TOTP, and session management UI ("sign out all devices") are deferred beyond Phase 1.
- Clinical document storage, encryption-at-rest envelope keys, and AI safety filtering belong to future phases.
