# VEER AI — Phase 3 Backend Architecture

## 1. Layering (Extending Phase 1 Modular Monolith)

Phase 3 preserves the exact horizontal layering established in Phase 1:

- `app/api/v1/{system,auth,users}/router.py` — thin HTTP controllers, status codes, dependency wiring.
- `app/schemas/` — strict Pydantic v2 models (`extra="forbid"`), shared pagination envelopes (`PaginatedResponse[T]`).
- `app/services/` — transactional business rules (`AuthService`, `UserService`, `AuditService`, future `PreferenceService`).
- `app/repositories/` — parameterized SQLAlchemy 2.x queries (`UserRepository`, `SessionRepository`, `ConsentRepository`, `AuditRepository`).
- `app/models/` — declarative ORM models with explicit constraints and UTC timestamps.
- `app/security/` — Argon2id hashing, keyed HMAC session/CSRF tokens, `require_csrf_for_session`, RBAC helpers.

## 2. Task 3.1 Request Flows

- **Session Management (`AuthService` + `SessionRepository`):**
  - Lists sessions filtered strictly by `user_id == current_user.id` and ordered by `last_seen_at DESC`.
  - Computes `is_current` in the service layer by comparing `record.id == current_session.id`.
  - Single-session revocation enforces `WHERE id = :session_id AND user_id = :user_id` — returning `404` when absent or owned by another user to avoid ID enumeration.
  - Revoke-others issues a single atomic `UPDATE` excluding `current_session.id`.
- **Activity Feed (`AuditService` + `AuditRepository`):**
  - Queries `audit_events` filtered strictly by `user_id == current_user.id` with optional `event_type` and `outcome` filters, bounded pagination (`page >= 1`, `1 <= page_size <= 100`), returning total count + items.
  - Projects only non-sensitive columns (`id`, `event_type`, `outcome`, `request_id`, `metadata`, `occurred_at`). Excludes `ip_address_hash` and `user_agent`? (`user_agent` safe truncated string may be shown or omitted — Task 3.1 omits `ip_address_hash` completely and includes sanitized `metadata`!).
