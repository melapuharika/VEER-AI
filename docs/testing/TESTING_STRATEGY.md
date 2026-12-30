# Testing Strategy — VEER AI Phase 1

## 1. Test Pyramid

1. **Unit Tests (`backend/tests/unit/`, `frontend/tests/validation.test.ts`):** Fast deterministic validation of config invariants, Argon2id hashing, password policy, AI fail-closed boundary, and frontend input validation.
2. **Integration Tests (`backend/tests/integration/`):** FastAPI `TestClient` + Alembic migrations covering health/readiness, DB failure 503 handling, `upgrade -> downgrade -> upgrade`, full auth/session/rotation/expiration/revocation lifecycle, profile updates, consent history, unique/FK/CHECK constraints, cascade vs `SET NULL`, transaction rollback, and UTC timestamp round-tripping.
3. **Security Tests (`backend/tests/security/`):** Explicit verification of unauthenticated rejection, cross-user isolation, IDOR payload rejection, raw session token non-storage, CSRF (missing, origin, signature, session-binding), cookie flags, security headers, HSTS, CORS allow/deny, RBAC enforcement, rate limiting (`429` + `Retry-After`), log/audit secret exclusion, and masked internal errors.
4. **Frontend Component Tests (`frontend/tests/authFlows.test.tsx`):** Vitest + React Testing Library verifying rendering, disclaimers, health indicator, route guards, form validation, API error surfaces, dashboard consent display, 404, and `ErrorBoundary`.
5. **Browser Smoke Tests (`frontend/tests/e2e/smoke.spec.ts`):** Playwright Chromium smoke checks across desktop (`1280x800`) and mobile (`390x844`) viewports against the compiled Vite production bundle (`npm run preview`), verifying zero `pageerror`s, navigation, and zero horizontal overflow. (API routes are mocked in this static-bundle smoke test; full-stack live E2E belongs in CI/Docker with PostgreSQL.)
6. **Static Analysis & Security Checks:** Ruff lint + format check, Mypy strict mode, ESLint (`strict`, no `any`), TypeScript strict `tsc -b --noEmit`, `pip-audit`, and `npm audit`.

## 2. Database Testing Parity

- **CI (`ubuntu-latest`):** Runs Alembic migrations (`upgrade head`, `downgrade base`, `upgrade head`) and the full pytest suite directly against `postgres:16-alpine` via `DATABASE_URL=postgresql+psycopg://...`.
- **Local hosts without PostgreSQL:** Automatically falls back to an isolated per-test SQLite file with `PRAGMA foreign_keys=ON` and `UTCDateTime` round-tripping. **Important:** SQLite test results do NOT substitute for live PostgreSQL verification; any feature touching PostgreSQL-specific SQL or migration DDL must be verified against PostgreSQL before production acceptance.
