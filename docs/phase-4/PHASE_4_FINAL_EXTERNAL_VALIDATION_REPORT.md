# VEER AI — Phase 4 Final External Validation Report

**Branch:** `feat/phase-4-document-intelligence`  
**Verified Remote Baseline:** `origin/feat/phase-4-document-intelligence` @ `0fc711609b36bd8a0f569b48b443a601a4063127`  
**Date:** 2026-12-31  
**Decision:** **`CONDITIONALLY ACCEPTED` (External Validation Gate Blocked — Phase 5 Intentionally Held)**

> **Honesty Rule:** No external runtime below was substituted with SQLite or mocks and marked validated. Phase 5 (`feat/phase-5-ai-integration`) has **not** been started because §10 of the execution directive forbids starting Phase 5 while mandatory Phase 4 external validation remains incomplete.

## 1. Environment & Dependency Probe Results

| Service / Dependency | Probe Result on Windows Host | Status |
| --- | --- | --- |
| **PostgreSQL 16** (`psql`, `pg_isready`, `postgres`) | Not found; `TEST_DATABASE_URL` unset | **BLOCKED (not installed)** |
| **WSL 2 / Docker Desktop** (`docker`, `wsl --list --verbose`) | `docker` missing; `The Windows Subsystem for Linux is not installed` (`WSL_EXIT=1`) | **BLOCKED (not installed)** |
| **Tesseract OCR & Poppler** (`tesseract`, `pdftoppm`) | Not found on `PATH` or standard `Program Files` paths | **BLOCKED (not installed)** |
| **ClamAV** (`clamd`, `clamscan`, `clamdscan`) | Not found; TCP `127.0.0.1:3310` unreachable (`scan_unavailable`) | **BLOCKED (not installed)** |
| **MinIO / S3-compatible storage** (`minio`, `S3_*`) | Not found; `DOCUMENT_STORAGE_BACKEND` not set to `s3` | **BLOCKED (not configured)** |
| **Redis** (`redis-server`, `redis-cli`, `REDIS_URL`) | Not found; `REDIS_URL` unset (optional fallback active) | **BLOCKED (optional, not installed)** |
| **Nebius AI credentials** (`NEBIUS_API_KEY`, `NEBIUS_MODEL_ID`, `.env`) | `NEBIUS_KEY_SET=False`, `NEBIUS_MODEL_SET=False`, `ENV_FILE_EXISTS=False` | **Not configured (Phase 5)** |
| **Package managers available** | `winget` (`WindowsApps\winget.exe`), `choco` (`C:\ProgramData\chocolatey\bin\choco.exe`) | Available (requires user/admin install approval) |

## 2. Real Fixes & Validation Tooling Added During Stage A

1. **`docker-compose.yml` read-only rootfs fix (`MEDIUM`):** `backend` runs with `read_only: true`, which would prevent default `LocalQuarantinedStorage("./.veer_quarantine")` from creating directories on container startup. Added `DOCUMENT_STORAGE_ROOT: ${DOCUMENT_STORAGE_ROOT:-/tmp/veer_quarantine}` plus explicit `DOCUMENT_STORAGE_BACKEND`, `MALWARE_SCANNER_PROVIDER`, and `OCR_PROVIDER_NAME` passthrough env vars.
2. **`docker-compose.phase4.yml` (additive):** Optional loopback-only (`127.0.0.1`) compose override defining `clamav/clamav:1.4` (`:3310`), `minio/minio:RELEASE.2025-02-18T16-25-55Z` (`:9000/:9001`), and `redis:7-alpine` (`:6379`).
3. **`scripts/validate_phase4_external.py`:** Executable zero-fabrication validator testing real PostgreSQL 16 (connectivity + `0001..0006` upgrade/downgrade/upgrade), Tesseract (`eng` + `tel` detection) + `pdftoppm`, ClamAV daemon (`zINSTREAM` clean + split-literal harmless EICAR test fixture), S3/MinIO private `put`/`get`/`delete`/`health_check`, and Redis atomic Lua sliding window.
4. **Telugu (`eng+tel`) OCR config test:** Added explicit multi-language ISO-639-2 validation check in `backend/tests/unit/test_ocr_provider.py`.

## 3. Executed Validation Commands & Actual Output

```text
Set-Location backend
uv run --no-sync ruff check tests/unit/test_ocr_provider.py      -> All checks passed!
uv run --no-sync ruff format --check tests/unit/test_ocr_provider.py -> 1 file already formatted
uv run --no-sync pytest tests/unit/test_ocr_provider.py          -> 4 passed, 1 warning in 0.13s
uv run --no-sync python ..\scripts\validate_phase4_external.py   -> VALIDATOR_EXIT=1
  [BLOCKED] PostgreSQL 16: Set TEST_DATABASE_URL=postgresql+psycopg://...
  [BLOCKED] OCR: tesseract binary not found on PATH
  [warning] malware_scan_unavailable provider=clamd
  [BLOCKED/FAIL] ClamAV clean scan returned scan_unavailable: Malware scanner daemon is unreachable.
  [BLOCKED] S3/MinIO: Set DOCUMENT_STORAGE_BACKEND=s3 and S3_* env vars
  [BLOCKED] Redis (optional): Set REDIS_URL=redis://127.0.0.1:6379/0
  SUMMARY={'postgres_16': False, 'tesseract_poppler': False, 'clamav': False, 's3_minio': False, 'redis_optional': False}
```

Previously executed baseline checks on `0fc7116` (all unchanged application code):
- Backend: `ruff check`, `ruff format --check` (101 files), `mypy app` (75 files), `pytest --cov=app` (`85 passed`, `92%` coverage), `pip-audit` (0 CVEs), `live_p4_contract.py` (`9/9` on SQLite).
- Frontend: `eslint`, `tsc -b --noEmit`, `vitest` (`30/30`), `vite build`, `npm audit` (0 CVEs), Playwright + `axe-core` (`8/8`, 0 WCAG 2.2 AA violations).

## 4. Safe User Setup Steps to Unblock Validation

### Option A — Recommended (Docker Desktop + WSL 2)
Run in an **elevated PowerShell** prompt (requires reboot after WSL 2 install):
```powershell
wsl --install
winget install --id Docker.DockerDesktop -e
```
After reboot and launching Docker Desktop:
```powershell
docker compose -f docker-compose.yml -f docker-compose.phase4.yml up -d postgres clamav minio redis
```
Wait ~90s for ClamAV signature initialization, create a private bucket `veer-ai-private-documents` in MinIO (`http://127.0.0.1:9001`), install OCR binaries (`choco install tesseract poppler -y` — add `tel.traineddata` if validating Telugu), install optional Python SDKs (`cd backend; uv pip install boto3 redis`), set env vars in `.env` (never commit `.env`), and run:
```powershell
cd backend
uv run --no-sync python ..\scripts\validate_phase4_external.py
```

### Option B — Native Windows Installs (No Docker)
Install via elevated PowerShell (`winget`/`choco`):
- PostgreSQL 16: `winget install --id PostgreSQL.PostgreSQL.16 -e`
- Tesseract + Poppler: `choco install tesseract poppler -y`
- ClamAV: `choco install clamav -y`
- MinIO & Redis (optional): download official binaries / Memurai or run in Docker/CI.

### For Phase 5 (Nebius + NVIDIA)
Do **not** paste API keys into chat or Git. After Phase 4 external validation completes (or if you explicitly authorize starting Phase 5 with mock-provider contract tests first), store `NEBIUS_API_KEY`, `NEBIUS_BASE_URL`, and a verified catalog `NEBIUS_MODEL_ID` strictly in local `.env` or secret manager.

## 5. Independent Verdict

- **Phase 4 External Validation Status:** **`CONDITIONALLY ACCEPTED` (mandatory live external runtimes pending)** — **cannot** be promoted to `ACCEPTED` until PostgreSQL 16, Tesseract/Poppler, ClamAV, and S3/MinIO execute live and pass.
- **Phase 5 Status:** **Not started** (held cleanly at Stage G gate pending your choice below).
