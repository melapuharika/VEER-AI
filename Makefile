.PHONY: help db-up db-down migrate backend-dev backend-test backend-lint backend-typecheck frontend-install frontend-dev frontend-test frontend-lint frontend-typecheck frontend-build docker-up docker-down verify

help:
	@echo "VEER AI Phase 1 Developer Targets"
	@echo "  db-up              Start PostgreSQL container (loopback only)"
	@echo "  db-down            Stop Docker Compose services"
	@echo "  migrate            Run Alembic migrations to head"
	@echo "  backend-dev        Start FastAPI backend with reload"
	@echo "  backend-test       Run pytest test suite"
	@echo "  backend-lint       Run ruff lint and format check"
	@echo "  backend-typecheck  Run mypy type checks"
	@echo "  frontend-install   Install frontend npm dependencies"
	@echo "  frontend-dev       Start Vite dev server"
	@echo "  frontend-test      Run Vitest unit/component tests"
	@echo "  frontend-lint      Run ESLint"
	@echo "  frontend-typecheck Run TypeScript type checks"
	@echo "  frontend-build     Run Vite production build"
	@echo "  docker-up          Build and start full Docker Compose stack"
	@echo "  docker-down        Stop full Docker Compose stack"
	@echo "  verify             Run backend and frontend quality gates"

db-up:
	docker compose up -d postgres

db-down:
	docker compose down

migrate:
	cd backend && uv run alembic upgrade head

backend-dev:
	cd backend && uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

backend-test:
	cd backend && uv run pytest

backend-lint:
	cd backend && uv run ruff check . && uv run ruff format --check .

backend-typecheck:
	cd backend && uv run mypy app

frontend-install:
	cd frontend && npm ci

frontend-dev:
	cd frontend && npm run dev

frontend-test:
	cd frontend && npm test

frontend-lint:
	cd frontend && npm run lint

frontend-typecheck:
	cd frontend && npm run typecheck

frontend-build:
	cd frontend && npm run build

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down

verify: backend-lint backend-typecheck backend-test frontend-lint frontend-typecheck frontend-test frontend-build
