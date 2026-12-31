# VEER AI — Phase 3 API Inventory

**Generated from:** Live FastAPI `app.openapi()["paths"]` on `feat/phase-3-backend` (`fe26053`)  
**Total Endpoints:** **27** (`/api/v1` prefix)

| Method | Path | Summary | Auth | CSRF |
| --- | --- | --- | --- | --- |
| `GET` | `/api/v1/health` | Liveness probe | Public | No |
| `GET` | `/api/v1/ready` | Readiness probe including database connectivity | Public | No |
| `GET` | `/api/v1/auth/csrf` | Issue or retrieve a signed CSRF token cookie | Public/Session | No |
| `POST` | `/api/v1/auth/register` | Register a new user account and start an authenticated session | Public | Double-submit + Origin |
| `POST` | `/api/v1/auth/login` | Authenticate user credentials and create a rotated opaque session | Public | Double-submit + Origin |
| `POST` | `/api/v1/auth/logout` | Revoke the active session and clear authentication cookies | Session | Session-bound + Origin |
| `GET` | `/api/v1/auth/me` | Return the currently authenticated user | Session | No |
| `GET` | `/api/v1/auth/sessions` | List paginated sessions owned by the authenticated user | Session | No |
| `POST` | `/api/v1/auth/sessions/revoke-others` | Revoke all active sessions except the caller's current session | Session | Session-bound + Origin |
| `DELETE` | `/api/v1/auth/sessions/{session_id}` | Revoke a specific session owned by the authenticated user (`404` if missing/foreign) | Session | Session-bound + Origin |
| `POST` | `/api/v1/auth/change-password` | Change authenticated user's password and revoke other active sessions | Session | Session-bound + Origin |
| `POST` | `/api/v1/auth/email/verification/request` | Request an email verification token (truthfully reports delivery status) | Session | Session-bound + Origin |
| `POST` | `/api/v1/auth/email/verification/confirm` | Confirm email ownership with a single-use verification token | Public | Double-submit + Origin |
| `POST` | `/api/v1/auth/password/reset/request` | Request a password reset (generic anti-enumeration response) | Public | Double-submit + Origin |
| `POST` | `/api/v1/auth/password/reset/confirm` | Reset password with a single-use token and revoke all sessions | Public | Double-submit + Origin |
| `GET` | `/api/v1/users/me` | Get authenticated user's profile | Session | No |
| `PATCH` | `/api/v1/users/me` | Update authenticated user's non-medical profile preferences | Session | Session-bound + Origin |
| `GET` | `/api/v1/users/me/consents` | List authenticated user's consent history (backward-compatible array) | Session | No |
| `POST` | `/api/v1/users/me/consents` | Record a new consent decision for the authenticated user | Session | Session-bound + Origin |
| `GET` | `/api/v1/users/me/consents/history` | List paginated and filterable immutable consent history | Session | No |
| `GET` | `/api/v1/users/me/activity` | List paginated security activity events for the authenticated user | Session | No |
| `GET` | `/api/v1/users/me/preferences` | Get authenticated user's persistent workspace preferences | Session | No |
| `PATCH` | `/api/v1/users/me/preferences` | Update authenticated user's persistent workspace preferences | Session | Session-bound + Origin |
| `POST` | `/api/v1/users/me/deactivate` | Reversibly deactivate account, revoke all sessions, and preserve audit records | Session | Session-bound + Origin |
| `POST` | `/api/v1/users/me/export` | Create a time-bounded JSON export of the authenticated user's account data | Session | Session-bound + Origin |
| `GET` | `/api/v1/users/me/export/{export_id}` | Download an unexpired personal data export (`410` when expired, `no-store`) | Session | No |
| `DELETE` | `/api/v1/users/me/export/{export_id}` | Delete a personal data export early | Session | Session-bound + Origin |

## Deferred Endpoints (Explicitly Out of Phase 3 Scope)

- Phase 4: `/api/v1/documents*` (medical document upload, storage, OCR boundary)
- Phase 5: Live AI assistant inference endpoints (Nebius Token Factory / NVIDIA models)
