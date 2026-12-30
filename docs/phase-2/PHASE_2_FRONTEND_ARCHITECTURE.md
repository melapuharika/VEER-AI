# VEER AI — Phase 2 Frontend Architecture

## 1. Folder Organization (`frontend/src/`)

- `app/` — `App.tsx`, `providers.tsx` (`ErrorBoundary → ToastProvider → AuthProvider`), `router.tsx` (lazy route-level splitting).
- `layouts/` — `PublicLayout.tsx`, `AuthLayout.tsx`, `WorkspaceLayout.tsx`, `AppLayout.tsx` (compatibility alias).
- `pages/` — 15 route modules (`Landing`, `About`, `Security`, `PrivacyPolicy`, `Terms`, `Contact`, `Login`, `Register`, `Dashboard`, `Profile`, `PrivacyConsents`, `Settings`, `Documents`, `Assistant`, `NotFound`).
- `components/ui/` — 30+ reusable design-system primitives + barrel `index.ts`.
- `components/brand/` — `BrandLogo.tsx`.
- `components/` — `DisclaimerBanner`, `ErrorBoundary`, `Footer`, `Navbar`, `RouteGuards`.
- `services/` — `apiClient.ts` (CSRF + credentials + 401 session-expiry hook), `authService.ts`, `systemService.ts`, `aiClient.ts` (fail-closed `disabledAssistantAdapter`).
- `store/` — `authContext.tsx` & `authContextDef.ts` (React Context auth state in memory only).
- `hooks/` — `useAuth.ts`.
- `types/` — `api.ts`, `auth.ts`, `ai.ts`.
- `utils/` — `cn.ts`, `constants.ts`, `date.ts`, `safeRedirect.ts`, `validation.ts`.
- `styles/` — `tokens.css`, `global.css`.

## 2. State Management & Storage Discipline

- Authentication state lives strictly in React Context memory; backed by server-verified `HttpOnly` session cookies.
- **No** auth tokens, session identifiers, or personal health data are written to `localStorage` or `sessionStorage`.
- Non-sensitive UI-only preferences stored locally: `veer_ui_sidebar_collapsed` and `veer_ui_reading_density`.

## 3. Session Expiry & Redirect Flow

When a protected API call (excluding initial `/auth/me` boot probe, `/auth/login`, `/auth/register`) returns HTTP `401`, `apiClient` invokes `AuthProvider`'s `unauthorizedHandler`, clears in-memory auth and CSRF state, sets `sessionExpired=true`, and `ProtectedRoute` redirects to `/login?reason=session_expired`. Post-login redirects are strictly validated through `sanitizeRedirectPath()`.

## 4. AI Adapter Boundary

`src/services/aiClient.ts` defines a provider-independent `AssistantAdapter` interface shipping exclusively with `disabledAssistantAdapter`. It reports `available: false` truthfully and rejects `sendMessage` with `AssistantUnavailableError` without faking replies or calling third-party APIs directly from the browser.
