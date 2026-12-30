# VEER AI — Phase 2 Route Inventory

All routes are lazy-loaded via `React.lazy()` and wrapped in `<Suspense fallback={<LoadingState fullHeight />}>`.

| Path | Page Component | Layout | Guard | Live API Calls | Notes |
| --- | --- | --- | --- | --- | --- |
| `/` | `LandingPage` | `PublicLayout (fullBleed)` | Public | `GET /api/v1/health` | Complete public landing, FAQ accordion, illustrative preview |
| `/about` | `AboutPage` | `PublicLayout` | Public | None | Mission, intended users, phased roadmap |
| `/security` | `SecurityPage` | `PublicLayout` | Public | `GET /api/v1/ready` | Accurate security controls; no fake certifications |
| `/privacy` | `PrivacyPolicyPage` | `PublicLayout` | Public | None | Transparent v1.0.0 data minimization policy |
| `/terms` | `TermsPage` | `PublicLayout` | Public | None | Non-diagnostic Terms of Service v1.0.0 |
| `/contact` | `ContactPage` | `PublicLayout` | Public | None | Honest placeholder notice + GitHub repo link |
| `/login` | `LoginPage` | `AuthLayout` | `GuestRoute` | `GET /auth/csrf`, `POST /auth/login` | Session-expiry banner & safe redirect validation |
| `/register` | `RegisterPage` | `AuthLayout` | `GuestRoute` | `GET /auth/csrf`, `POST /auth/register` | Live password policy checklist + explicit consents |
| `/dashboard` | `DashboardPage` | `WorkspaceLayout` | `ProtectedRoute` | `GET /api/v1/users/me/consents` | Real derived completion, consent table, honest empty activity state |
| `/profile` | `ProfilePage` | `WorkspaceLayout` | `ProtectedRoute` | `PATCH /api/v1/users/me` | Dirty tracking, `beforeunload` warning, discard confirmation |
| `/privacy-consents` | `PrivacyConsentsPage` | `WorkspaceLayout` | `ProtectedRoute` | `GET/POST /api/v1/users/me/consents` | Required vs optional toggle, withdrawal confirmation, paginated ledger |
| `/settings` | `SettingsPage` | `WorkspaceLayout` | `ProtectedRoute` | `POST /api/v1/auth/logout` | Tabbed Security/Preferences/Privacy; honest unavailable backend items |
| `/documents` | `DocumentsPage` | `WorkspaceLayout` | `ProtectedRoute` | None | Roadmap entry page; zero fake documents; upload disabled |
| `/assistant` | `AssistantPage` | `WorkspaceLayout` | `ProtectedRoute` | `disabledAssistantAdapter` | Fail-closed UI preview; zero fabricated AI replies |
| `*` | `NotFoundPage` | `PublicLayout` | Public | None | Clean 404 with Home & conditional Dashboard links |
