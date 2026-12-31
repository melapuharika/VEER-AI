# VEER AI — Phase 3 Performance Report

**Date:** 2026-12-31  
**Build Tool:** Vite 6.4.6 (`tsc -b && vite build`)  
**Browser Runtime:** Playwright Chromium (`chromium-1260`) serving `vite preview` on `127.0.0.1:4173`

## 1. Production Bundle Output (Actual Build)

| Chunk | Size | Gzip |
| --- | --- | --- |
| `dist/index.html` | `0.76 kB` | `0.40 kB` |
| `dist/assets/index-BnlQkeHM.css` | `43.24 kB` | `8.68 kB` |
| `dist/assets/index-DYxJ89Hg.js` (eager shell + `/` Landing) | `405.01 kB` | `123.72 kB` |
| `dist/assets/SettingsPage-DEy6oRVq.js` (lazy) | `15.40 kB` | `5.08 kB` |
| `dist/assets/DashboardPage-Cr1XDQnZ.js` (lazy) | `14.26 kB` | `3.85 kB` |
| `dist/assets/PrivacyConsentsPage-DjcrHpnK.js` (lazy) | `13.16 kB` | `4.61 kB` |
| `dist/assets/ProfilePage-BXIgXWLN.js` (lazy) | `6.07 kB` | `2.41 kB` |
| `dist/assets/SecurityPage-Bt0xaCbp.js` (lazy) | `5.86 kB` | `2.41 kB` |
| `dist/assets/AssistantPage-PfWxjhYB.js` (lazy) | `5.58 kB` | `2.46 kB` |
| `dist/assets/RegisterPage-qMEeh-ca.js` (lazy) | `5.24 kB` | `2.11 kB` |
| `dist/assets/DocumentsPage-BTdH21CU.js` (lazy) | `4.26 kB` | `1.85 kB` |
| `dist/assets/AboutPage-DdCt6XvY.js` (lazy) | `4.23 kB` | `1.64 kB` |
| `dist/assets/PrivacyPolicyPage-rwT_khbO.js` (lazy) | `2.99 kB` | `1.25 kB` |
| `dist/assets/LoginPage-Bm30jwmo.js` (lazy) | `2.65 kB` | `1.37 kB` |
| `dist/assets/ContactPage-D4Eusnmv.js` (lazy) | `2.21 kB` | `1.07 kB` |
| `dist/assets/TermsPage-DfIF8p0A.js` (lazy) | `2.12 kB` | `0.95 kB` |
| `dist/assets/NotFoundPage-B4UTicmb.js` (lazy) | `1.71 kB` | `0.77 kB` |

Route-level code splitting keeps all 14 non-landing routes lazy-loaded; Phase 3 integration added only ~`0.33 kB` gzip to the main entry chunk (`123.39 kB` → `123.72 kB`).

## 2. Chromium Navigation & Web Vitals Baseline (Local Preview, Mocked API)

| Route | TTFB | DCL | Load | FCP | LCP | CLS | Requests | Transfer Bytes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `/` | `10.4 ms` | `795.9 ms` | `796.8 ms` | `1588 ms` | `1588 ms` | `0` | `4` | `133,798` |
| `/login` | `8.6 ms` | `264.7 ms` | `264.7 ms` | `360 ms` | `360 ms` | `0` | `6` | `137,100` |
| `/dashboard` | `5.6 ms` | `134 ms` | `134.2 ms` | `168 ms` | `288 ms` | `0.0224` | `13` | `144,700` |

## 3. Backend Query & Resource Guardrails

- Paginated endpoints (`sessions`, `activity`, `consents/history`) enforce `page_size <= 100`.
- Session idle sliding updates skip DB writes when `< 60 s` elapsed since `last_seen_at`, reducing write amplification.
- Data export payload is capped at `MAX_EXPORT_BYTES = 2_000_000`, with expired payloads scrubbed to `NULL`.
- In-memory rate limiter bounds dictionary growth (`max_keys = 10_000`) and prunes stale buckets periodically.
- Deterministic `id.desc()` tie-breakers pair with existing composite indexes (`ix_user_sessions_user_active`, `ix_audit_events_user_occurred`).

## 4. Limitations

- **Lighthouse CLI** is not installed on this host, so no Lighthouse scores or INP field metrics are reported or fabricated. Measurements above come directly from Chromium `PerformanceObserver` / `PerformanceNavigationTiming` in Playwright (`phase2-final.spec.ts`).
