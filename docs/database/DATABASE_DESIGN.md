# Database Design — VEER AI Phase 1

## 1. Engine & Conventions

- **Primary Database:** PostgreSQL 16 (`postgresql+psycopg://` driver via `psycopg` v3).
- **ORM:** SQLAlchemy 2.x declarative models (`backend/app/models/`).
- **Migrations:** Alembic (`backend/migrations/versions/0001_initial_foundation.py`).
- **Primary Keys:** UUIDv4 (`sa.Uuid(as_uuid=True)` — native `UUID` in PostgreSQL).
- **Timestamps:** Timezone-aware UTC (`TIMESTAMPTZ` in PostgreSQL, wrapped with `UTCDateTime` TypeDecorator so `tzinfo=UTC` is preserved across all dialects). Database default timezone is enforced to `UTC` in `infrastructure/scripts/postgres-init.sql`.
- **Data Minimization:** Phase 1 deliberately stores **no medical records, diagnoses, lab values, or PHI**.

## 2. Entity-Relationship Diagram

```mermaid
erDiagram
    USERS ||--o| USER_PROFILES : "has profile (1:1 CASCADE)"
    USERS ||--o{ USER_SESSIONS : "owns sessions (1:N CASCADE)"
    USERS ||--o{ CONSENT_RECORDS : "records consents (1:N CASCADE)"
    USERS ||--o{ AUDIT_EVENTS : "referenced by (1:N SET NULL)"

    USERS {
        uuid id PK
        varchar_254 email UK
        varchar_255 password_hash
        boolean is_active
        boolean is_verified
        varchar_32 role
        timestamptz last_login_at
        timestamptz created_at
        timestamptz updated_at
    }

    USER_PROFILES {
        uuid id PK
        uuid user_id FK, UK
        varchar_120 display_name
        varchar_16 preferred_language
        varchar_64 timezone
        timestamptz created_at
        timestamptz updated_at
    }

    USER_SESSIONS {
        uuid id PK
        uuid user_id FK
        varchar_64 session_token_hash UK
        varchar_64 csrf_token_hash
        varchar_64 ip_address_hash
        varchar_512 user_agent
        timestamptz expires_at
        timestamptz idle_expires_at
        timestamptz last_seen_at
        timestamptz revoked_at
        varchar_64 revocation_reason
        timestamptz created_at
        timestamptz updated_at
    }

    CONSENT_RECORDS {
        uuid id PK
        uuid user_id FK
        varchar_64 consent_type
        varchar_32 policy_version
        boolean granted
        varchar_32 source
        timestamptz recorded_at
        timestamptz created_at
        timestamptz updated_at
    }

    AUDIT_EVENTS {
        uuid id PK
        uuid user_id FK
        varchar_64 event_type
        varchar_16 outcome
        varchar_64 request_id
        varchar_64 ip_address_hash
        varchar_512 user_agent
        jsonb metadata_json
        timestamptz occurred_at
        timestamptz created_at
        timestamptz updated_at
    }
```

## 3. Integrity Constraints & Indexes

| Table | Constraints | Indexes |
| --- | --- | --- |
| `users` | `PK (id)`, `UNIQUE (email)`, `CHECK (role IN ('user', 'admin'))`, `CHECK (length(email) >= 3)` | unique index via `uq_users_email` |
| `user_profiles` | `PK (id)`, `UNIQUE (user_id)`, `FK (user_id) -> users.id ON DELETE CASCADE` | unique index on `user_id` |
| `user_sessions` | `PK (id)`, `UNIQUE (session_token_hash)`, `FK (user_id) -> users.id ON DELETE CASCADE` | `user_id`, `(user_id, revoked_at, expires_at)`, `expires_at` |
| `consent_records` | `PK (id)`, `FK (user_id) -> users.id ON DELETE CASCADE`, `CHECK (consent_type IN (...))` | `user_id`, `(user_id, consent_type, recorded_at)` |
| `audit_events` | `PK (id)`, `FK (user_id) -> users.id ON DELETE SET NULL`, `CHECK (outcome IN ('success', 'failure', 'denied'))` | `user_id`, `event_type`, `request_id`, `occurred_at`, `(user_id, occurred_at)`, `(event_type, occurred_at)` |

## 4. Migration Safety

- Migrations load `DATABASE_URL` dynamically in `backend/migrations/env.py`; credentials are never committed in `alembic.ini`.
- Initial revision `0001_initial_foundation` implements reversible `upgrade()` and `downgrade()`.
- CI verifies `alembic upgrade head`, `alembic downgrade base`, and `alembic upgrade head` against a fresh `postgres:16-alpine` service container.
- Note for SQLite test runs: `render_as_batch=True` is enabled automatically only for SQLite dialects, and `PRAGMA foreign_keys=ON` is executed on every connection.
