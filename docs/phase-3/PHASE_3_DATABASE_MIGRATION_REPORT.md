# VEER AI — Phase 3 Database Migration Report

**Branch:** `feat/phase-3-backend`  
**Date:** 2026-12-31  
**Database Engine Verified Locally:** SQLite (isolated temp databases, Python 3.15.2 / SQLAlchemy 2.x / Alembic)  
**PostgreSQL 16 Verification:** **Pending (external limitation)** — PostgreSQL 16, Docker Desktop, and WSL distros are not installed on this Windows host. CI workflow `.github/workflows/ci.yml` executes `alembic upgrade head`, `downgrade base`, and `upgrade head` against `postgres:16-alpine` on GitHub Actions upon authorized push.

## 1. Sequential Migration Chain

| Revision | Down Revision | Commit | Purpose |
| --- | --- | --- | --- |
| `0001_initial_foundation` | `None` | `4f2a0ab` | `users`, `user_profiles`, `user_sessions`, `consent_records`, `audit_events` |
| `0002_user_preferences` | `0001_initial_foundation` | `8968115` | `user_preferences` (1:1 unique FK to `users`, CHECK constraints on `date_format`, `theme`, `reading_density`) |
| `0003_verification_tokens` | `0002_user_preferences` | `775f307` | `verification_tokens` (unique 64-char `token_hash`, CHECK `purpose IN ('email_verify','password_reset')`, expiration & consumption indexes) |
| `0004_account_lifecycle_and_exports` | `0003_verification_tokens` | `948e6ff` | `batch_alter_table("users")` adding `deactivated_at`, `deactivation_reason`; `data_exports` table with bounded JSON payload storage & TTL expiry fields |

## 2. Verification Evidence

| Check | Command | Result |
| --- | --- | --- |
| Fresh `0001 → 0004` upgrade, `downgrade base`, `upgrade head` (live HTTP contract) | `uv run --no-sync python live_p3_contract.py` | **PASS** (exit 0; `LIVE_P3_CONTRACT_PASS=11/11`) |
| Legacy user row preserved across `0001 → 0002 → 0001 → 0002` | `uv run --no-sync pytest tests/integration/test_preferences.py` | **PASS** (included in 70/70 pytest run) |
| Full constraint, FK, uniqueness, UTC timestamp & migration suite | `uv run --no-sync pytest --cov=app --cov-report=term-missing` | **PASS** (`70 passed, 1 warning`, `94%` total coverage) |

## 3. Data Integrity & Portability Controls

- All timestamps are timezone-aware UTC.
- SQLite compatibility uses `batch_alter_table` for altering `users` in `0004_account_lifecycle_and_exports.py`.
- No plaintext passwords, raw verification tokens, or raw session tokens are stored in any table.
- Zero clinical documents, lab values, or PHI tables were introduced in Phase 3 (deferred to Phase 4).

## 4. Known Limitation

- Real **PostgreSQL 16** execution of `0001 → 0004` has not been executed locally on this host; it remains verified via SQLite migration round-trips locally and configured in `.github/workflows/ci.yml` for remote PostgreSQL 16 verification.
