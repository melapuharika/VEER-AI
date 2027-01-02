# VEER AI

**VEER AI** is an AI-powered healthcare information and medical document intelligence platform designed to help users organize medical information, understand source documents clearly, and prepare informed questions for licensed healthcare professionals.

> **Safety Boundary:** VEER AI is **not** an autonomous diagnostic system, does **not** replace licensed medical professionals, does **not** prescribe medication, and does **not** fabricate medical information.
>
> **Current Phase:** **Phase 4 — Document Intelligence Foundation (`feat/phase-4-document-intelligence`, CONDITIONALLY ACCEPTED pending live external runtimes).** Adds consent-gated document uploads, magic-byte validation, fail-closed quarantine & malware scanning (`ClamAV` TCP/CLI adapters), opt-in `Tesseract` OCR adapter, optional S3-compatible encrypted storage adapter (`AWS S3`/`MinIO`), bounded atomic-lease worker, Alembic migrations `0005`–`0006`, and real `DocumentsPage` integration. Live Nebius + NVIDIA AI inference remains deferred to Phase 5+.

## Technology Stack

- **Frontend:** React 19, TypeScript (strict), Vite 6, Tailwind CSS v4, React Router v7, `lucide-react`, `@axe-core/playwright`
- **Backend:** Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, Argon2id (`argon2-cffi`), `structlog`
- **Database:** PostgreSQL 16 (`psycopg` v3 driver)
- **Infrastructure:** Docker, Docker Compose, unprivileged Nginx reverse proxy, GitHub Actions CI
- **Testing & Quality:** Pytest, Vitest, React Testing Library, Playwright, Ruff, Mypy (strict), ESLint, `pip-audit`, `npm audit`

## Architecture Summary

VEER AI starts as a clean modular monolith:

```text
VEER AI/
├── frontend/                  # React + TypeScript SPA shell
├── backend/                   # FastAPI modular backend + Alembic + tests
├── infrastructure/            # Dockerfiles, Nginx config, PostgreSQL init SQL
├── docs/                      # Architecture, DB, security, testing, hackathon, audits
├── scripts/                   # Windows PowerShell helper scripts
├── .github/workflows/ci.yml   # Automated CI quality & security workflow
├── docker-compose.yml         # Loopback-only local stack (Postgres + API + Web)
├── .env.example               # Safe environment configuration template
└── Makefile                   # Cross-platform command reference
```

Key documentation:
- [System Architecture](docs/architecture/SYSTEM_ARCHITECTURE.md)
- [Architecture Decisions (ADRs)](docs/architecture/ARCHITECTURE_DECISIONS.md)
- [Database Design](docs/database/DATABASE_DESIGN.md)
- [Security Controls](docs/security/SECURITY.md)
- [Threat Model](docs/security/THREAT_MODEL.md)
- [Testing Strategy](docs/testing/TESTING_STRATEGY.md)
- [Hackathon Compliance Readiness](docs/hackathon/HACKATHON_COMPLIANCE.md)
- [Planned Nebius + NVIDIA Architecture](docs/hackathon/NEBIUS_NVIDIA_ARCHITECTURE.md)
- [Phase 3 Final Acceptance Matrix](docs/phase-3/PHASE_3_FINAL_ACCEPTANCE_MATRIX.md)
- [Phase 3 API Inventory](docs/phase-3/PHASE_3_API_INVENTORY.md)
- [Phase 3 Independent Audit](docs/phase-3/PHASE_3_FINAL_INDEPENDENT_AUDIT.md)
- [Phase 4 Final Acceptance Matrix](docs/phase-4/PHASE_4_FINAL_ACCEPTANCE_MATRIX.md)
- [Phase 4 API Inventory](docs/phase-4/PHASE_4_API_INVENTORY.md)
- [Phase 4 Independent Audit](docs/phase-4/PHASE_4_INDEPENDENT_AUDIT.md)

## Prerequisites

- **Git** 2.40+
- **Python** 3.12+ and **uv** (`https://docs.astral.sh/uv/`)
- **Node.js** 22+ and **npm** 10+
- **Docker Desktop** (for running PostgreSQL 16 and the full containerized stack locally)

## Quick Start (Windows PowerShell)

### 1. Configure Environment

```powershell
Copy-Item .env.example .env
```

For production environments, generate distinct strong secrets for `SESSION_SECRET_KEY` and `CSRF_SECRET_KEY`:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Never commit `.env` files or secrets to Git.

### 2. Install Dependencies

```powershell
Set-Location backend
uv sync --group dev

Set-Location ..\frontend
npm ci
Set-Location ..
```

### 3. Start PostgreSQL & Run Migrations (requires Docker Desktop)

```powershell
docker compose up -d postgres
Set-Location backend
uv run alembic upgrade head
Set-Location ..
```

PostgreSQL is bound to `127.0.0.1:5432` only so it is never exposed publicly by default.

### 4. Run Backend & Frontend Locally

Terminal 1 (Backend on `http://127.0.0.1:8000`):

```powershell
Set-Location backend
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Terminal 2 (Frontend on `http://127.0.0.1:5173`, proxying `/api` to backend):

```powershell
Set-Location frontend
npm run dev
```

Or launch the full containerized stack on `http://127.0.0.1:8080`:

```powershell
docker compose up --build -d
```

To shut down:

```powershell
docker compose down
```

### 5. Run Verification & Tests

```powershell
.\scripts\verify.ps1
```

Or individually:

```powershell
# Backend
Set-Location backend
uv run ruff check .
uv run ruff format --check .
uv run mypy app
uv run pytest

# Frontend
Set-Location ..\frontend
npm run lint
npm run typecheck
npm test
npm run build
npm run test:e2e
```

To run backend tests against PostgreSQL instead of the isolated SQLite fallback:

```powershell
$env:TEST_DATABASE_URL = "postgresql+psycopg://veer_app:YOUR_PASSWORD@127.0.0.1:5432/veer_ai"
Set-Location backend
uv run pytest
```

## Security Notes

- Passwords are hashed with **Argon2id**; plaintext passwords are never stored or logged.
- Sessions use **HttpOnly** opaque random cookies; only keyed HMAC-SHA256 digests are persisted.
- All state-changing endpoints enforce **Origin + signed double-submit CSRF** (and session-bound CSRF once authenticated).
- Production startup (`ENVIRONMENT=production`) fails fast if secrets, cookie flags, CORS origins, host allowlists, or database settings are insecure.
- API docs (`/docs`, `/redoc`, `/openapi.json`) are disabled automatically in production.

## Troubleshooting

- **`python` invokes Windows Store alias:** Use `uv run ...` or the full Python executable path.
- **Database readiness returns `503`:** Ensure PostgreSQL is running (`docker compose ps`) and `DATABASE_URL` matches `.env`.
- **CSRF `403` in manual API calls:** First fetch `GET /api/v1/auth/csrf` and send both the `veer_csrf` cookie and matching `X-CSRF-Token` header with an allowed `Origin`.
- **Docker commands not found:** Install Docker Desktop with WSL 2 backend, or install PostgreSQL 16 locally and set `DATABASE_URL` in `.env`.

## License

MIT — see [LICENSE](LICENSE).
