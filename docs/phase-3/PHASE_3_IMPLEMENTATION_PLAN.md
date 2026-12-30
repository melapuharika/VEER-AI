# VEER AI — Phase 3 Implementation Plan

| Task | Scope | Status |
| --- | --- | --- |
| **Task 3.1** | Active session listing/revocation & paginated user security activity APIs (no DB migration required) | **Completed & tested (SQLite; PostgreSQL CI pending)** |
| **Task 3.2** | `user_preferences` model, Alembic migration `0002`, `GET/PATCH /api/v1/users/me/preferences` | Pending |
| **Task 3.3** | `verification_tokens` model, change-password, email verification & password-reset APIs (pluggable mailer interface) | Pending |
| **Task 3.4** | Paginated consent history endpoint (`/api/v1/users/me/consents/history`) | Pending |
| **Task 3.5** | Account deactivation / soft-deletion & JSON metadata export endpoint | Pending |
| **Task 3.6** | Optional Redis-backed `RateLimiter` implementation + contract tests | Pending |
| **Task 3.7** | Wire Phase 2 frontend `DashboardPage` & `SettingsPage` to real session/activity endpoints | Pending (after backend tasks accepted) |
