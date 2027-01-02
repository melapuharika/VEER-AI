import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ProtectedRoute } from '../src/components/RouteGuards';
import { ToastProvider } from '../src/components/ui/Toast';
import { AuthLayout } from '../src/layouts/AuthLayout';
import { PublicLayout } from '../src/layouts/PublicLayout';
import { WorkspaceLayout } from '../src/layouts/WorkspaceLayout';
import { AboutPage } from '../src/pages/AboutPage';
import { AssistantPage } from '../src/pages/AssistantPage';
import { ContactPage } from '../src/pages/ContactPage';
import { DocumentsPage } from '../src/pages/DocumentsPage';
import { LoginPage } from '../src/pages/LoginPage';
import { PrivacyConsentsPage } from '../src/pages/PrivacyConsentsPage';
import { PrivacyPolicyPage } from '../src/pages/PrivacyPolicyPage';
import { ProfilePage } from '../src/pages/ProfilePage';
import { SecurityPage } from '../src/pages/SecurityPage';
import { SettingsPage } from '../src/pages/SettingsPage';
import { TermsPage } from '../src/pages/TermsPage';
import { AuthProvider } from '../src/store/authContext';
import { sanitizeRedirectPath } from '../src/utils/safeRedirect';

const MOCK_USER = {
  id: '11111111-1111-1111-1111-111111111111',
  email: 'member@example.com',
  is_active: true,
  is_verified: false,
  role: 'user',
  last_login_at: '2026-12-30T10:00:00Z',
  created_at: '2026-12-30T09:00:00Z',
  profile: {
    display_name: 'Member User',
    preferred_language: 'en',
    timezone: 'UTC',
    updated_at: '2026-12-30T09:00:00Z',
  },
};

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

function renderApp(initialEntry: string) {
  return render(
    <ToastProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={[initialEntry]}>
          <Routes>
            <Route path="/about" element={<PublicLayout><AboutPage /></PublicLayout>} />
            <Route path="/security" element={<PublicLayout><SecurityPage /></PublicLayout>} />
            <Route path="/privacy" element={<PublicLayout><PrivacyPolicyPage /></PublicLayout>} />
            <Route path="/terms" element={<PublicLayout><TermsPage /></PublicLayout>} />
            <Route path="/contact" element={<PublicLayout><ContactPage /></PublicLayout>} />
            <Route path="/login" element={<AuthLayout><LoginPage /></AuthLayout>} />
            <Route
              path="/profile"
              element={
                <ProtectedRoute>
                  <WorkspaceLayout><ProfilePage /></WorkspaceLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/privacy-consents"
              element={
                <ProtectedRoute>
                  <WorkspaceLayout><PrivacyConsentsPage /></WorkspaceLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/settings"
              element={
                <ProtectedRoute>
                  <WorkspaceLayout><SettingsPage /></WorkspaceLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/documents"
              element={
                <ProtectedRoute>
                  <WorkspaceLayout><DocumentsPage /></WorkspaceLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/assistant"
              element={
                <ProtectedRoute>
                  <WorkspaceLayout><AssistantPage /></WorkspaceLayout>
                </ProtectedRoute>
              }
            />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    </ToastProvider>,
  );
}

describe('Phase 2 pages, security, and integrations', () => {
  afterEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  it('prevents open redirects via sanitizeRedirectPath', () => {
    expect(sanitizeRedirectPath('/profile')).toBe('/profile');
    expect(sanitizeRedirectPath('/privacy-consents?tab=history')).toBe(
      '/privacy-consents?tab=history',
    );
    expect(sanitizeRedirectPath('https://evil.example')).toBe('/dashboard');
    expect(sanitizeRedirectPath('//evil.example/profile')).toBe('/dashboard');
    expect(sanitizeRedirectPath('/unknown-path')).toBe('/dashboard');
    expect(sanitizeRedirectPath(undefined)).toBe('/dashboard');
  });

  it('renders public informational pages accurately without fake certifications', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/ready')) {
        return jsonResponse({
          status: 'ready',
          service: 'VEER AI',
          version: '0.1.0',
          checks: { database: 'ok', ai_provider: 'disabled_phase_1' },
          timestamp: new Date().toISOString(),
        });
      }
      return jsonResponse({ error: { code: 'unauthorized', message: 'Unauth', request_id: null } }, 401);
    });

    renderApp('/security');
    expect(await screen.findByText(/Backend Ready/i)).toBeInTheDocument();
    expect(screen.getByText(/HIPAA, SOC 2, ISO 27001/i)).toBeInTheDocument();
  });

  it('renders About, Privacy, Terms, and Contact pages', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      jsonResponse({ error: { code: 'unauthorized', message: 'Unauth', request_id: null } }, 401),
    );

    const { unmount: u1 } = renderApp('/about');
    expect(await screen.findByRole('heading', { name: /about veer ai/i })).toBeInTheDocument();
    u1();

    const { unmount: u2 } = renderApp('/privacy');
    expect(await screen.findByRole('heading', { name: /privacy policy/i })).toBeInTheDocument();
    u2();

    const { unmount: u3 } = renderApp('/terms');
    expect(await screen.findByRole('heading', { name: /terms of service/i })).toBeInTheDocument();
    u3();

    renderApp('/contact');
    expect(await screen.findByRole('heading', { name: /contact/i })).toBeInTheDocument();
  });

  it('saves profile updates via PATCH /api/v1/users/me', async () => {
    const user = userEvent.setup();
    const fetchSpy = vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/auth/me')) return jsonResponse(MOCK_USER);
      if (url.endsWith('/auth/csrf')) return jsonResponse({ csrf_token: 'tok.sig' });
      if (url.endsWith('/users/me') && init?.method === 'PATCH') {
        return jsonResponse({
          ...MOCK_USER,
          profile: {
            ...MOCK_USER.profile,
            display_name: 'Updated Member',
            preferred_language: 'en-IN',
            timezone: 'Asia/Kolkata',
          },
        });
      }
      return jsonResponse({}, 404);
    });

    renderApp('/profile');
    const nameInput = await screen.findByLabelText(/display name/i);
    await user.clear(nameInput);
    await user.type(nameInput, 'Updated Member');
    await user.click(screen.getByRole('button', { name: /save preferences/i }));

    expect(await screen.findByText(/profile saved/i)).toBeInTheDocument();
    expect(fetchSpy).toHaveBeenCalledWith(
      '/api/v1/users/me',
      expect.objectContaining({ method: 'PATCH' }),
    );
  });

  it('loads consents, toggles optional consent, and requires confirmation to withdraw required consent', async () => {
    const user = userEvent.setup();
    const consentRows = [
      {
        id: 'c1',
        consent_type: 'terms_of_service',
        policy_version: '1.0.0',
        granted: true,
        source: 'web',
        recorded_at: '2026-12-30T09:00:00Z',
      },
    ];
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/auth/me')) return jsonResponse(MOCK_USER);
      if (url.endsWith('/auth/csrf')) return jsonResponse({ csrf_token: 'tok.sig' });
      if (url.includes('/users/me/consents/history')) {
        return jsonResponse({
          items: consentRows,
          total: consentRows.length,
          page: 1,
          page_size: 8,
          total_pages: 1,
        });
      }
      if (url.endsWith('/users/me/consents') && (!init || init.method === 'GET')) {
        return jsonResponse(consentRows);
      }
      if (url.endsWith('/users/me/consents') && init?.method === 'POST') {
        const body = JSON.parse(String(init.body)) as {
          consent_type: string;
          policy_version: string;
          granted: boolean;
        };
        return jsonResponse(
          {
            id: 'c2',
            consent_type: body.consent_type,
            policy_version: body.policy_version,
            granted: body.granted,
            source: 'web',
            recorded_at: '2026-12-30T11:00:00Z',
          },
          201,
        );
      }
      return jsonResponse({}, 404);
    });

    renderApp('/privacy-consents');
    expect(await screen.findByRole('heading', { name: /privacy & consents/i })).toBeInTheDocument();

    const optionalSwitch = await screen.findByRole('switch', {
      name: /optional notice not accepted/i,
    });
    expect(optionalSwitch).toHaveAttribute('aria-checked', 'false');
    await user.click(optionalSwitch);
    expect(await screen.findByText(/consent recorded/i)).toBeInTheDocument();

    const withdrawButtons = screen.getAllByRole('button', { name: /record withdrawal/i });
    const firstWithdraw = withdrawButtons[0];
    expect(firstWithdraw).toBeDefined();
    if (firstWithdraw) await user.click(firstWithdraw);
    expect(screen.getByRole('alertdialog')).toBeInTheDocument();
  });

  it('redirects to login on session expiry (401 from protected endpoint)', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/auth/me')) return jsonResponse(MOCK_USER);
      if (url.includes('/users/me/consents')) {
        return jsonResponse(
          { error: { code: 'unauthorized', message: 'Expired', request_id: null } },
          401,
        );
      }
      return jsonResponse({}, 404);
    });

    renderApp('/privacy-consents');

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /sign in to veer ai/i })).toBeInTheDocument();
    });
    expect(screen.getByRole('alert')).toHaveTextContent(/session expired/i);
  });

  it('gates Documents uploads behind consent with honest pipeline capabilities', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/auth/me')) return jsonResponse(MOCK_USER);
      if (url.endsWith('/documents/capabilities')) {
        return jsonResponse({
          storage_backend: 'local',
          storage_encrypted: false,
          malware_scanner_provider: 'disabled',
          malware_scan_required: true,
          ocr_provider: 'disabled',
          ocr_languages: ['eng'],
          max_upload_bytes: 10485760,
          allowed_mime_types: ['application/pdf', 'image/png', 'image/jpeg'],
        });
      }
      if (url.endsWith('/users/me/consents')) return jsonResponse([]);
      if (url.includes('/documents?')) {
        return jsonResponse({ items: [], total: 0, page: 1, page_size: 10, total_pages: 1 });
      }
      return jsonResponse({}, 404);
    });

    renderApp('/documents');
    expect(await screen.findByText(/no documents uploaded yet/i)).toBeInTheDocument();
    expect(
      screen.getByText(/future health data notice required before upload/i),
    ).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /upload to quarantine/i })).toBeDisabled();
  });

  it('keeps AI Assistant fail-closed without fabricating model replies', async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) =>
      String(input).endsWith('/auth/me') ? jsonResponse(MOCK_USER) : jsonResponse({}, 404),
    );

    renderApp('/assistant');
    expect(await screen.findByText(/ai assistant is not yet available/i)).toBeInTheDocument();

    await user.type(
      screen.getByLabelText(/prepare a question/i),
      'What questions should I ask?',
    );
    await user.click(screen.getByRole('button', { name: /send message/i }));

    expect(await screen.findByText(/assistant unavailable/i)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /clear/i }));
    expect(screen.getByLabelText(/prepare a question/i)).toHaveValue('');
  });

  it('renders Settings tabs and sign-out confirmation dialog', async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/auth/me')) return jsonResponse(MOCK_USER);
      if (url.includes('/auth/sessions')) {
        return jsonResponse({
          items: [
            {
              id: 's1',
              is_current: true,
              user_agent: 'Vitest Browser',
              created_at: '2026-12-30T09:00:00Z',
              last_seen_at: '2026-12-30T10:00:00Z',
              expires_at: '2026-12-31T09:00:00Z',
              idle_expires_at: '2026-12-30T12:00:00Z',
              revoked_at: null,
              revocation_reason: null,
            },
          ],
          total: 1,
          page: 1,
          page_size: 20,
          total_pages: 1,
        });
      }
      if (url.endsWith('/users/me/preferences')) {
        return jsonResponse({
          date_format: 'YYYY-MM-DD',
          theme: 'system',
          reading_density: 'comfortable',
          email_security_alerts: true,
          email_product_updates: false,
          reduce_motion: false,
          compact_sidebar: false,
          dashboard_show_activity: true,
          dashboard_show_consent_summary: true,
          updated_at: '2026-12-30T09:00:00Z',
        });
      }
      return jsonResponse({}, 404);
    });

    renderApp('/settings');
    expect(await screen.findByRole('heading', { name: /^settings$/i })).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: /workspace preferences/i }));
    expect(await screen.findByText(/reading density/i)).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: /security & sessions/i }));
    await user.click(screen.getByRole('button', { name: /^sign out$/i }));
    expect(screen.getByRole('alertdialog')).toBeInTheDocument();
  });
});
