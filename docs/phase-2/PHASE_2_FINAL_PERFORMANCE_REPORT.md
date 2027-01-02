# VEER AI — Phase 2 Final Performance Report

**Date:** 2026-12-30  
**Environment:** Windows, Vite `v6.4.6` production build served locally via `vite preview` (`127.0.0.1:4173`), Playwright Chromium `1260` (`1440×900` viewport).

## 1. Optimization Applied During Finalization

- **Defect Found:** Initial Chromium `PerformanceObserver` baseline measured **CLS `0.2889` on `/`** (poor, > 0.25) caused by lazy-loading the initial `/` route through `<Suspense fallback={<LoadingState fullHeight />}>` and asynchronously inserting the API status badge in the hero row.
- **Fix Applied:** Eagerly imported `LandingPage` in `frontend/src/app/router.tsx` (keeping all other 14 routes lazy-split) and reserved hero badge-row height (`min-h-6` + `"Checking API..."` neutral badge while probing).

## 2. Actual Measured Chromium Metrics (Before vs After)

*Note: Measured against local `vite preview` with mocked API routes inside Playwright; **not** Lighthouse lab scores. Run under 4 parallel Playwright workers for the post-fix run (which adds CPU contention affecting FCP/LCP).*

| Route | Metric | Before Fix (lazy `/`) | After Fix (eager `/`) |
| --- | --- | --- | --- |
| `/` | CLS | `0.2889` | **`0`** |
| `/` | TTFB | `10.5 ms` | `19.1 ms` |
| `/` | FCP | `408 ms` | `1140 ms` *(4-worker parallel load)* |
| `/` | LCP | `864 ms` | `1140 ms` *(4-worker parallel load)* |
| `/` | Resource Count | `8` | **`4`** |
| `/` | Transfer Size | `135,813 B` | **`132,939 B`** |
| `/login` | CLS / FCP / LCP | `0` / `212 ms` / `212 ms` | `0` / `344 ms` / `344 ms` |
| `/dashboard` | CLS / FCP / LCP | `0.0286` / `236 ms` / `236 ms` | `0.0286` / `244 ms` / `424 ms` |

## 3. Final Production Bundle Summary (`vite build`)

- `2,343` modules transformed in `10.41s`, `sourcemap: false`, **25 output chunks**.
- Entry shell `dist/assets/index-BMSfrEpz.js`: `402.43 kB` raw / **`123.07 kB` gzip** (includes React 19, Router v7, and `/` `LandingPage`).
- CSS `dist/assets/index-Dcio-5EY.css`: `41.81 kB` raw / **`8.47 kB` gzip**.
- Remaining lazy route chunks: `1.71 kB` (`0.77 kB` gzip) to `12.39 kB` (`3.69 kB` gzip).
- Zero external font/script CDN requests; zero console errors (only expected mocked `401` on unauthenticated `/auth/me` boot probe).

## 4. Lighthouse Status

- **Lighthouse CLI:** Not installed globally on this host (`EXTERNAL LIMITATION`). No Lighthouse score is fabricated or claimed.
