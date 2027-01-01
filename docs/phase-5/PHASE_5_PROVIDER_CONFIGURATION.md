# VEER AI — Phase 5 Provider Configuration (Nebius Token Factory + NVIDIA Nemotron)

**Verification Date:** `2027-01-01`
**Live Account / Key Status:** **`UNCONFIGURED`** (`AI_PROVIDER_ENABLED=false` default; no credits purchased or billing activated)

---

## 1. Verified Official Documentation References (`2027-01-01`)

Consulted via web search against official Nebius Token Factory documentation (`docs.tokenfactory.nebius.com` / `nebius.com`):
- **API Base URL (OpenAI-compatible):** `https://api.tokenfactory.nebius.com/v1/`
- **Chat Completions Endpoint:** `POST https://api.tokenfactory.nebius.com/v1/chat/completions`
- **Authentication:** HTTP header `Authorization: Bearer <NEBIUS_API_KEY>` (backend-only)
- **Request Fields Used:** `model`, `messages` (`system` + `user`), `max_tokens`, `temperature`, `stream: false`
- **Response Fields Parsed:** `model`, `choices[0].message.content`, `choices[0].finish_reason`, `usage.{prompt_tokens, completion_tokens, total_tokens}`
- **Error / Rate-Limit Behavior:**
  - `401 Unauthorized` — missing/invalid API key (NOT retried)
  - `429 Too Many Requests` — RPM/TPM limit, exhausted prepaid balance, or spend limit; Nebius elastic rate limits scale dynamically up 20% (to 4× base) at ≥80% utilization over 15-minute windows or down below 50% (retried with jitter respecting `Retry-After`)
  - `5xx` — transient upstream capacity/server error (retried with exponential backoff + jitter)
- **Billing & Credits:** Onboarding requires a valid billing account / payment method even when evaluating trial/promotional credits; public serverless endpoints bill pay-per-token; dedicated endpoints bill per GPU minute.
- **Privacy / Retention / HIPAA:** Nebius acts as Data Processor under DPA, does not train on API content, offers org-level **Zero Data Retention (ZDR)**, and supports **HIPAA** *only* with a signed **BAA** and HIPAA Implementation Guidelines.

---

## 2. NVIDIA Nemotron Model Candidates (Verify Exact ID via `/v1/models` Before Live Use)

| Model Name | Candidate Model ID | Context Window | Reported Input / Output Price (per 1M tokens) | Notes |
| --- | --- | --- | --- | --- |
| Nemotron-3-Super-120b | `nvidia/nemotron-3-super-120b-a12b` | `262K` | `$0.30` / `$0.90` | Balanced reasoning & document explanation candidate |
| Nemotron-3-Nano-30B | `nvidia/NVIDIA-Nemotron-3-Nano-30B-A3B` | `262K` | `$0.06` / `$0.24` | Fast, low-cost MoE candidate |
| Nemotron-3.5-Lightning | `nvidia/Nemotron-3.5-Lightning` | `1,024K` | `$0.06` / `$0.24` | Reasoning & long-context candidate |
| Nemotron-3.5-Super-VL | `nvidia/Nemotron-3.5-Super-VL` | `1,024K` | `$0.30` / `$0.90` (`$0.06` cached) | Multimodal vision/docs candidate (text chat used in v1) |
| Nemotron-3-Ultra-550b | `nvidia/Nemotron-3-Ultra-550b-a55b` | `1,024K` | `$1.00` / `$3.00` | High-capacity reasoning endpoint |

> **Catalog Casing Warning:** Secondary docs show minor casing variations across model aliases (`nemotron-3-super-120b-a12b` vs `Nemotron-3-Super-120b-a12b`). **Never guess a live model ID** — verify the exact ID string returned by `GET https://api.tokenfactory.nebius.com/v1/models` using your authenticated `NEBIUS_API_KEY` before setting `NEBIUS_MODEL_ID`. Prices above are third-party/public snapshots from `2027-01-01` and must be confirmed in the Nebius console before incurring usage.

---

## 3. Backend Environment Variables (`.env` — Never Commit)

| Variable | Default | Required When Enabled | Purpose |
| --- | --- | --- | --- |
| `AI_PROVIDER_ENABLED` | `false` | Yes (`true`) | Enables live backend AI calls (fails closed `503` when `false`) |
| `AI_PROVIDER_NAME` | `disabled` | Yes (`nebius`) | Must be `nebius` when enabled |
| `NEBIUS_API_KEY` | unset | Yes | Secret Bearer token (`repr=False`, never in `VITE_*`) |
| `NEBIUS_BASE_URL` | unset | Yes | `https://api.tokenfactory.nebius.com/v1` (HTTPS strictly enforced) |
| `NEBIUS_MODEL_ID` | unset | Yes | Exact catalog-verified `nvidia/...` model ID |
| `AI_CONNECT_TIMEOUT_SECONDS` | `5` | No | TCP/TLS connect timeout (`1–30s`) |
| `AI_TIMEOUT_SECONDS` | `30` | No | Read/write timeout (`2–120s`) |
| `AI_MAX_RETRIES` | `2` | No | Bounded retries on transient failures (`0–4`) |
| `AI_RETRY_BASE_DELAY_SECONDS` | `0.5` | No | Exponential backoff base delay (`0.05–5.0s`) |
| `AI_MAX_INPUT_CHARS` | `12000` | No | Max user prompt chars (`200–32000`) |
| `AI_MAX_OUTPUT_TOKENS` | `1024` | No | Max generated completion tokens (`64–4096`) |
| `AI_MAX_CONTEXT_DOCUMENTS` | `5` | No | Max attached clean documents per request (`1–10`) |
| `AI_MAX_DOC_CONTEXT_CHARS` | `6000` | No | Total OCR excerpt char budget across attached docs |
| `RATE_LIMIT_AI_CHAT_PER_MINUTE` | `10` | No | Per-client sliding-window limit on `POST /api/v1/ai/chat` |

## 4. API Endpoints & Contracts

- `GET /api/v1/ai/status` — Auth required. Returns `AIStatusResponse` (`available`, `configured`, `provider`, `model_id`, `phase`, `streaming_supported=false`, `reason`, `supported_modes`, `supported_languages`, limits, `required_consents`, `missing_consents`, and **admin-only** bounded `metrics` with `total_cancelled`, `avg/p50/p95_latency_ms`, `latency_window_size`, `process_started_at`, `error_counts_by_code`). Zero secrets/URLs exposed.
- `POST /api/v1/ai/chat` — Auth + CSRF + rate limit + consent required (`ai_disclaimer`; plus `health_data_notice` for doc context / `health_history_summary`). Accepts `AIChatRequest { prompt, mode, language, document_ids }` (`extra="forbid"`, hard ceilings `32_000` chars / `10` docs enforced against `Settings`). Returns `AIChatResponse` with `content`, `is_ai_generated: true`, `provider`, `model_id`, localized `disclaimer`, separated `source_excerpts[]`, `emergency_escalation`, `emergency_notice`, `safety_flags[]`, `limitations[]`, `usage`, `latency_ms`, `finish_reason`, `request_id`.
- `GET /api/v1/ready` — Reports `checks.ai_provider` as `"disabled_phase_1"` (default), `"configured_nebius"`, or `"misconfigured"`.

## 5. Safe Local Model-Catalog Verification Command (Run Only After Setting Key Locally)

```powershell
# Run in your own shell — never paste NEBIUS_API_KEY into chat or Git
$env:NEBIUS_API_KEY = Read-Host "Nebius API key" -MaskInput
Invoke-RestMethod -Uri "https://api.tokenfactory.nebius.com/v1/models" -Headers @{ Authorization = "Bearer $env:NEBIUS_API_KEY" } |
  Select-Object -ExpandProperty data | Where-Object { $_.id -match 'nemotron' } | Select-Object id
Remove-Item Env:\NEBIUS_API_KEY
```
