# VEER AI — Phase 2 Performance Report

## 1. Actual Production Build Output (`vite v6.4.6`, `tsc -b && vite build`)

- **Total modules transformed:** `2,343`
- **Build time:** `10.34s`
- **Source maps:** disabled (`sourcemap: false`)
- **Code splitting:** **28 output chunks** (every page route split via `React.lazy()`).

Key chunk measurements (raw / gzip):

| Asset | Raw | Gzip |
| --- | --- | --- |
| `dist/index.html` | `0.76 kB` | `0.40 kB` |
| `dist/assets/index-*.css` | `41.78 kB` | `8.46 kB` |
| `dist/assets/index-*.js` (entry shell + React 19 + Router) | `383.17 kB` | `118.66 kB` |
| `LandingPage-*.js` | `18.93 kB` | `5.15 kB` |
| `DashboardPage-*.js` | `12.42 kB` | `3.71 kB` |
| `SettingsPage-*.js` | `9.13 kB` | `3.32 kB` |
| `PrivacyConsentsPage-*.js` | `7.83 kB` | `2.92 kB` |
| `ProfilePage-*.js` | `6.07 kB` | `2.41 kB` |
| `SecurityPage-*.js` | `5.90 kB` | `2.43 kB` |
| `AssistantPage-*.js` | `5.59 kB` | `2.46 kB` |
| `RegisterPage-*.js` | `5.24 kB` | `2.11 kB` |
| `DocumentsPage-*.js` | `4.29 kB` | `1.86 kB` |
| `AboutPage-*.js` | `4.27 kB` | `1.66 kB` |
| `PrivacyPolicyPage-*.js` | `2.98 kB` | `1.25 kB` |
| `LoginPage-*.js` | `2.65 kB` | `1.37 kB` |
| `ContactPage-*.js` | `2.20 kB` | `1.07 kB` |
| `TermsPage-*.js` | `2.12 kB` | `0.95 kB` |
| `NotFoundPage-*.js` | `1.71 kB` | `0.77 kB` |

## 2. Optimizations Implemented

- Route-level lazy loading (`React.lazy` + `Suspense`) keeps per-route JS tiny (`0.77–5.15 kB` gzip).
- Zero external web font requests eliminates font-swap CLS and network latency.
- AbortController cancellation on all `useEffect` fetches prevents stale state updates and wasted work.
- CSS `prefers-reduced-motion: reduce` respects user motion preferences.
- `lucide-react` tree-shakes individual icons cleanly into route chunks (`0.16–0.55 kB`).

## 3. Unmeasured Metrics (Honesty Statement)

- **Lighthouse scores and live Core Web Vitals (LCP/INP/CLS)** were **not executed** in this environment and are therefore not claimed.
