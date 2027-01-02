# VEER AI — Phase 3 API Design

## 1. Task 3.1 Implemented Endpoints (`/api/v1`)

| Method | Path | Auth | CSRF | Query / Body | Response |
| --- | --- | --- | --- | --- | --- |
| `GET` | `/api/v1/auth/sessions` | Session | No | `include_revoked=false`, `page=1`, `page_size=20` (max 100) | `200 SessionListResponse` (`items`, `total`, `page`, `page_size`, `total_pages`) |
| `DELETE` | `/api/v1/auth/sessions/{session_id}` | Session | Session-bound + Origin | Path UUID `session_id` | `200 MessageResponse` (`404` if missing or owned by another user) |
| `POST` | `/api/v1/auth/sessions/revoke-others` | Session | Session-bound + Origin | Empty body | `200 RevokeSessionsResponse` (`revoked_count`, `message`) |
| `GET` | `/api/v1/users/me/activity` | Session | No | `event_type?`, `outcome?`, `page=1`, `page_size=20` (max 100) | `200 ActivityListResponse` (`items`, `total`, `page`, `page_size`, `total_pages`) |

## 2. Backward Compatibility

All Phase 1 endpoints (`/health`, `/ready`, `/auth/csrf`, `/auth/register`, `/auth/login`, `/auth/logout`, `/auth/me`, `GET/PATCH /users/me`, `GET/POST /users/me/consents`) remain unchanged in path, schema, and status code.

## 3. Planned Future Phase 3 Endpoints (Not Implemented Yet)

- `GET/PATCH /api/v1/users/me/preferences` (Task 3.2)
- `POST /api/v1/auth/change-password` (Task 3.3)
- `POST /api/v1/auth/password-reset/request` & `/confirm` (Task 3.3)
- `POST /api/v1/auth/verify-email/request` & `/confirm` (Task 3.3)
- `GET /api/v1/users/me/consents/history` paginated view (Task 3.4)
- `POST /api/v1/users/me/deactivate` (Task 3.5)
