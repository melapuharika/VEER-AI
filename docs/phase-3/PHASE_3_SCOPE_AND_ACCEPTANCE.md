# VEER AI — Phase 3 Scope & Acceptance Criteria (Backend & Database Expansion)

**Branch:** `feat/phase-3-backend`  
**Base Commit (Accepted Phase 2):** `218b707825c04fa6c38f4b60960a4135f516cac7`  
**Date:** 2026-12-30

> **Roadmap Note:** No standalone "10-phase roadmap" file exists in this repository. Phase 3 scope below is aligned strictly with the Phase 3 mandate (*Backend and Database Expansion*) and the exact backend gaps documented during Phases 1 and 2 (`DashboardPage`, `SettingsPage`, `ProfilePage`, `PrivacyConsentsPage`).

## 1. In-Scope Areas

1. **Task 3.1 (Started & Implemented First):**
   - Active session listing (`GET /api/v1/auth/sessions`), single-session revocation (`DELETE /api/v1/auth/sessions/{session_id}`), and revoke-other-sessions (`POST /api/v1/auth/sessions/revoke-others`).
   - User-scoped paginated/filterable security activity feed (`GET /api/v1/users/me/activity`).
2. **Task 3.2 (Planned):** Dedicated `user_preferences` table + Alembic revision `0002_*` (reading density, notification prefs, locale defaults synced across devices).
3. **Task 3.3 (Planned):** Credential lifecycle (`POST /api/v1/auth/change-password`, email verification tokens, password-reset tokens with non-enumerating responses and pluggable email sender boundary).
4. **Task 3.4 (Planned):** Paginated consent ledger endpoint (`/api/v1/users/me/consents/history`) while preserving backward-compatible `GET /api/v1/users/me/consents` list contract.
5. **Task 3.5 (Planned):** Self-service account data export metadata & soft-deletion/deactivation workflow (`POST /api/v1/users/me/deactivate`) with confirmation and session revocation.
6. **Task 3.6 (Planned):** Redis-backed `RateLimiter` adapter (optional/feature-flagged) for multi-instance deployment.

## 2. Strictly Out-of-Scope

- Phase 4: Medical document upload, object storage, OCR, ingestion, or clinical extraction pipelines.
- Phase 5: Live Nebius Token Factory inference, NVIDIA model deployment, RAG, or medical prompt execution.

## 3. Acceptance Criteria for Phase 3

- Zero regression across existing Phase 1/2 API contracts and tests.
- All new endpoints strictly enforce authentication, session-bound CSRF on mutations, user-ownership scoping, safe pagination bounds, and sanitized schemas.
- Alembic migrations remain reversible (`upgrade → downgrade → upgrade`) and verified against PostgreSQL 16 in CI when available.
- Complete unit, integration, and security test coverage + Ruff/Mypy/pip-audit green.
