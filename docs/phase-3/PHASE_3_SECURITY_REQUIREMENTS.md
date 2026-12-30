# VEER AI — Phase 3 Security Requirements

1. **Strict Ownership Isolation:** Every session revocation and activity query MUST filter by `user_id == current_user.id` derived solely from the validated server session. Cross-user `DELETE /auth/sessions/{other_id}` returns `404 Not Found` (no `403` oracle revealing existence).
2. **CSRF on All Mutating Endpoints:** `DELETE /auth/sessions/{session_id}` and `POST /auth/sessions/revoke-others` enforce `require_csrf_for_session` (Origin + HMAC-signed double-submit + session-bound digest).
3. **Zero Sensitive Token Exposure:** `SessionSummaryResponse` MUST never include `session_token_hash`, `csrf_token_hash`, raw tokens, or `ip_address_hash`. `ActivityEventResponse` omits `ip_address_hash` and exposes only allowlisted `metadata_json`.
4. **Pagination Bounds (DoS Defense):** `page >= 1`, `1 <= page_size <= 100` enforced by FastAPI `Query` validation.
5. **Audit Trail Coverage:** Session revocations emit `auth.session.revoked` and `auth.sessions.revoked_others` events with sanitized metadata (`revoked_count`, `revoked_current`).
6. **Future Credential Flows (Tasks 3.3+):** Password resets and email verifications must store HMAC-digested single-use tokens, expire within short TTLs, revoke all existing sessions on password reset, and return uniform non-enumerating responses.
