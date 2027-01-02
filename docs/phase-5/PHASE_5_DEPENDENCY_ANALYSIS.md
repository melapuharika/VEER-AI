# VEER AI — Phase 5 Dependency & Infrastructure Analysis

## Required External Setup (Before Live Phase 5 Testing)

| Dependency | Purpose | Current Local Status |
| --- | --- | --- |
| Nebius Token Factory API Key (`NEBIUS_API_KEY`) | Authenticated backend inference calls | Not configured |
| Verified NVIDIA Open-Source Model ID (`NEBIUS_MODEL_ID`) | Exact catalog model ID (avoid guessing) | Pending catalog lookup |
| `httpx` (already in dev; add to runtime deps only if needed or reuse stdlib/`httpx`) | Async TLS client for OpenAI-compatible Nebius endpoint | In dev group only (`backend/pyproject.toml`) |
| Live Phase 4 staging services (`PostgreSQL 16`, `ClamAV`, `Tesseract`, `S3/MinIO`) | Verified end-to-end document→OCR→AI pipeline | Not installed on local Windows host |

## Zero Mandatory Paid Additions

- Keep `AI_PROVIDER_ENABLED=false` default so CI, local devs, and unconfigured deployments continue starting cleanly and failing closed with `503`.
