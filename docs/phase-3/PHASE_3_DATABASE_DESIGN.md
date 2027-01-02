# VEER AI — Phase 3 Database Design

## 1. Existing Phase 1 Tables Reused by Task 3.1 (No Migration Required)

- `user_sessions`: already contains `id`, `user_id` (FK CASCADE), `session_token_hash`, `csrf_token_hash`, `user_agent`, `expires_at`, `idle_expires_at`, `last_seen_at`, `revoked_at`, `revocation_reason`, and composite index `ix_user_sessions_user_active (user_id, revoked_at, expires_at)`.
- `audit_events`: already contains `id`, `user_id` (FK SET NULL), `event_type`, `outcome`, `request_id`, `metadata_json`, `occurred_at`, and composite indexes `ix_audit_events_user_occurred (user_id, occurred_at)` and `ix_audit_events_type_occurred (event_type, occurred_at)`.

## 2. Planned Schema Expansion (`0002_*` in Subsequent Phase 3 Tasks)

- **`user_preferences` (Task 3.2):** 1:1 with `users` (`id` UUID PK, `user_id` UUID FK UNIQUE CASCADE, `reading_density` CHECK `comfortable`/`compact`, `reduce_motion` boolean nullable, `email_security_alerts` boolean, timestamps).
- **`verification_tokens` (Task 3.3):** Single-use hashed tokens (`id` UUID PK, `user_id` FK CASCADE, `token_hash` UNIQUE 64-char HMAC digest, `purpose` CHECK `email_verify`/`password_reset`, `expires_at`, `consumed_at`, timestamps). Never stores plaintext tokens.

**Data Minimization:** Phase 3 continues storing **zero medical records, clinical documents, or PHI**.
