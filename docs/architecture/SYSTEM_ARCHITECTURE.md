# VEER AI — System Architecture (Phase 1)

## 1. Architectural Style

VEER AI Phase 1 is structured as a **modular monolith** inside a single monorepo:

- `frontend/`: React 19 + TypeScript (strict) + Vite + Tailwind CSS v4 single-page application shell.
- `backend/`: Python + FastAPI + SQLAlchemy 2.x + Alembic + PostgreSQL backend service organized into explicit horizontal layers (`api/v1`, `schemas`, `services`, `repositories`, `models`, `security`, `middleware`, `core`, `database`).
- `infrastructure/`: Dockerfiles (multi-stage, non-root runtime), Nginx reverse-proxy configuration with SPA security headers, and PostgreSQL UTC initialization script.
- `.github/workflows/ci.yml`: Automated GitHub Actions quality and security gate.

Microservices and message brokers (including Redis) are intentionally deferred until concrete scaling or multi-instance requirements justify the operational overhead.

## 2. Logical Request Flow

```mermaid
flowchart LR
    Browser["Browser (React + TS SPA)"]
    Nginx["Nginx / Vite Dev Proxy"]
    MW["Middleware: RequestID -> TrustedHost -> CORS -> SecurityHeaders -> AccessLog"]
    Router["FastAPI /api/v1 Routers"]
    Sec["Security Dependencies (Session, CSRF, RBAC, RateLimit)"]
    Svc["Domain Services (Auth, User, Audit, AIProvider Boundary)"]
    Repo["SQLAlchemy 2.x Repositories"]
    PG[("PostgreSQL 16 (Alembic Managed)")]
    AI["Future AI Adapter (Disabled in Phase 1)"]

    Browser -- "HTTPS/HTTP + HttpOnly Session Cookie + X-CSRF-Token" --> Nginx
    Nginx -- "/api/v1/*" --> MW
    MW --> Router
    Router --> Sec
    Sec --> Svc
    Svc --> Repo
    Repo --> PG
    Svc -. "Phase 1: DisabledAIProvider (503)" .-> AI
```

## 3. Module Responsibilities

| Layer | Directory | Responsibility |
| --- | --- | --- |
| API Transport | `backend/app/api/v1/` | Versioned FastAPI routes (`system`, `auth`, `users`), HTTP status codes, cookie attachment, dependency wiring |
| Schemas | `backend/app/schemas/` | Strict Pydantic v2 contracts (`extra="forbid"`), email normalization, password policy triggers, error envelopes |
| Security | `backend/app/security/` | Argon2id hashing/verification, opaque token generation, keyed HMAC digests, CSRF verification, auth/authz dependencies |
| Middleware | `backend/app/middleware/` | Correlation ID (`X-Request-ID`), defensive headers, structured redacted access logging |
| Services | `backend/app/services/` | Transactional domain logic (`AuthService`, `UserService`, `AuditService`) and fail-closed `AIProvider` protocol |
| Repositories | `backend/app/repositories/` | Parameterized SQLAlchemy 2.x queries; no business logic |
| Models | `backend/app/models/` | Declarative ORM tables (`User`, `UserProfile`, `UserSession`, `ConsentRecord`, `AuditEvent`) |
| Database | `backend/app/database/` | Engine builder, per-request session lifecycle, `UTCDateTime` decorator, DB health check |
| Core | `backend/app/core/` | Typed settings + production invariants, structured logging, exception hierarchy, error handlers, rate limiter |

## 4. API Surface (v1)

| Method | Path | Auth | CSRF | Purpose |
| --- | --- | --- | --- | --- |
| `GET` | `/api/v1/health` | Public | No | Fast liveness check (no DB dependency) |
| `GET` | `/api/v1/ready` | Public | No | Readiness probe verifying database connectivity (`SELECT 1`) and AI status |
| `GET` | `/api/v1/auth/csrf` | Public / Session | No | Issues/returns HMAC-signed CSRF token paired with cookie |
| `POST` | `/api/v1/auth/register` | Public | Double-submit + Origin | Registers user, profile, initial consents, and starts session |
| `POST` | `/api/v1/auth/login` | Public | Double-submit + Origin | Verifies credentials, rotates existing session, sets new cookies |
| `POST` | `/api/v1/auth/logout` | Session | Session-bound + Origin | Revokes active session in DB and clears cookies |
| `GET` | `/api/v1/auth/me` | Session | No | Returns authenticated user and profile |
| `GET` | `/api/v1/users/me` | Session | No | Returns authenticated user and profile |
| `PATCH` | `/api/v1/users/me` | Session | Session-bound + Origin | Updates authenticated user's non-medical preferences |
| `GET` | `/api/v1/users/me/consents` | Session | No | Lists authenticated user's append-only consent history |
| `POST` | `/api/v1/users/me/consents` | Session | Session-bound + Origin | Records a new consent grant or withdrawal |

## 5. Product Boundaries

- Phase 1 handles **identity, sessions, non-medical preferences, consent records, and security audit trails only**.
- Clinical documents, health history timelines, and AI-powered explanations are intentionally outside Phase 1.
- The `AIProvider` interface (`backend/app/services/ai_provider.py`) ships solely with `DisabledAIProvider`, which fails closed with HTTP `503` and never fabricates clinical or AI output.
