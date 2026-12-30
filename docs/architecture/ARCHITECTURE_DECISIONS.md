# Architecture Decision Records (ADRs) — Phase 1

## ADR-001: Modular Monolith Over Microservices
- **Status:** Accepted
- **Context:** Phase 1 establishes the core platform foundation for a healthcare information product before feature teams or high independent scaling bottlenecks exist.
- **Decision:** Build a modular monolith (`frontend/` + `backend/`) with strict internal layer boundaries.
- **Consequences:** Lower operational complexity, simpler local setup, atomic database transactions across registration/profile/consent/session/audit creation, and clean future extraction boundaries if needed.

## ADR-002: PostgreSQL 16 + SQLAlchemy 2.x + Alembic
- **Status:** Accepted
- **Context:** Healthcare-adjacent data demands strong relational integrity, ACID transactions, explicit constraints, timezone-aware timestamps, and reproducible migrations.
- **Decision:** Use PostgreSQL 16 as primary database via `psycopg` v3, SQLAlchemy 2.x ORM with explicit `MetaData` naming conventions, custom `UTCDateTime` decorator, and Alembic migrations.
- **Consequences:** Full schema reproducibility in CI/Docker. Tests default to isolated SQLite (with `PRAGMA foreign_keys=ON`) only when `TEST_DATABASE_URL` / PostgreSQL is unavailable locally; CI runs the full migration and test suite against `postgres:16-alpine`.

## ADR-003: Opaque Server-Managed Sessions Over Stateless JWTs
- **Status:** Accepted
- **Context:** Security-sensitive healthcare platforms benefit from immediate session revocation, idle timeout control, and elimination of token-storage exposure in `localStorage`.
- **Decision:** Issue 256-bit cryptographically random opaque session tokens in `HttpOnly`, `SameSite=Lax` cookies (`Secure` enforced in production). Store only keyed HMAC-SHA256 digests (`session_token_hash`) in `user_sessions`.
- **Consequences:** Instant server-side revocation on logout and login rotation, defense against offline database leaks lacking `SESSION_SECRET_KEY`, and zero auth tokens readable by frontend JavaScript.

## ADR-004: Argon2id Password Hashing
- **Status:** Accepted
- **Context:** Passwords require memory-hard hashing resistant to GPU/ASIC brute-force attacks.
- **Decision:** Use `argon2-cffi` configured with `Type.ID` (`time_cost=3`, `memory_cost=65536` KiB, `parallelism=4` defaults; tunable via env vars) plus constant-time dummy verification for unknown accounts.
- **Consequences:** Strong resistance to credential cracking and timing-based user enumeration.

## ADR-005: Signed Double-Submit + Session-Bound CSRF Protection
- **Status:** Accepted
- **Context:** Cookie-authenticated APIs must defend against CSRF on all state-changing endpoints, including login/register CSRF.
- **Decision:** Validate `Origin`/`Referer` against explicit `ALLOWED_ORIGINS`, verify HMAC-signed `veer_csrf` cookie equals `X-CSRF-Token` header via `hmac.compare_digest`, and for authenticated mutating endpoints verify the token's keyed digest matches `user_sessions.csrf_token_hash`.
- **Consequences:** Strong CSRF protection even against subdomain cookie-tossing and session mismatch attacks.

## ADR-006: Defer Redis Until Multi-Instance Deployment
- **Status:** Accepted
- **Context:** Adding Redis in Phase 1 without a multi-instance requirement increases container count and operational surface area.
- **Decision:** Define a `RateLimiter` protocol with an `InMemorySlidingWindowRateLimiter` implementation for single-instance Phase 1, and document Redis as the drop-in backend for horizontal scaling.
- **Consequences:** Leaner Phase 1 Compose stack with zero architectural lock-in.

## ADR-007: Fail-Closed AI Provider Boundary
- **Status:** Accepted
- **Context:** Nebius Token Factory + NVIDIA open-source model integration belongs to a dedicated future phase; Phase 1 must prepare interfaces without faking inference or incurring paid API calls.
- **Decision:** Ship `AIProvider` protocol and `DisabledAIProvider` returning `503 ai_provider_not_configured`. Keep all provider secrets backend-only.
- **Consequences:** Honest runtime behavior and clear provenance design for future AI integration.
