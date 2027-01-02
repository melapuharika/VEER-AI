# VEER AI — Phase 3 Test Strategy

- **Unit Tests:** Schema bounds validation (pagination, filter enums), `AuditService` metadata allowlist, session current-flag logic.
- **Integration Tests (`tests/integration/test_sessions_and_activity.py`):**
  - Multiple concurrent sessions for same user listed accurately (`is_current` identifies active cookie).
  - `include_revoked=false` vs `include_revoked=true` behavior.
  - `DELETE /api/v1/auth/sessions/{id}` revokes target session (and clears cookies if revoking current session).
  - `POST /api/v1/auth/sessions/revoke-others` revokes all sibling sessions while keeping caller active.
  - `GET /api/v1/users/me/activity` pagination, `event_type` filtering, and `outcome` filtering.
- **Security Tests (`tests/security/test_sessions_and_activity_security.py`):**
  - Unauthenticated calls return `401`.
  - Cross-user `DELETE /auth/sessions/{user_b_session_id}` returns `404` and leaves User B's session active.
  - Cross-user isolation on `GET /auth/sessions` and `GET /users/me/activity`.
  - Missing/invalid CSRF rejected with `403` and recorded in `audit_events`.
  - Responses never contain `session_token_hash`, `csrf_token_hash`, `ip_address_hash`, or raw session cookie strings.
- **Static & Supply-Chain Gates:** `ruff check .`, `ruff format --check .`, `mypy app` (strict), `pytest --cov=app`, `pip-audit`.
- **PostgreSQL Parity:** CI executes all migrations and tests against `postgres:16-alpine` (local host lacks Docker/PostgreSQL; documented transparently).
