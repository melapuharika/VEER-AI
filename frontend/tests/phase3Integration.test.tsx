import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ProtectedRoute } from '../src/components/RouteGuards';
import { ToastProvider } from '../src/components/ui/Toast';
import { WorkspaceLayout } from '../src/layouts/WorkspaceLayout';
import { DashboardPage } from '../src/pages/DashboardPage';
import { PrivacyConsentsPage } from '../src/pages/PrivacyConsentsPage';
import { SettingsPage } from '../src/pages/SettingsPage';
import { AuthProvider } from '../src/store/authContext';

const MOCK_USER = {
  id: '11111111-1111-1111-1111-111111111111',
  email: 'member@example.com',
  is_active: true,
  is_verified: false,
  role: 'user',
  last_login_at: '2026-12-30T10:00:00Z',
  created_at: '2026-12-30T09:00:00Z',
  profile: {
    display_name: 'Phase Three Member',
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

function renderWorkspace(initialEntry: string) {
  return render(
    <ToastProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={[initialEntry]}>
          <Routes>
            <Route path="/" element={<h1>Public Landing</h1>} />
            <Route path="/login" element={<h1>Login Screen</h1>} />
            <Route
              path="/dashboard"
              element={
                <ProtectedRoute>
                  <WorkspaceLayout>
                    <DashboardPage />
                  </WorkspaceLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/settings"
              element={
                <ProtectedRoute>
                  <WorkspaceLayout>
                    <SettingsPage />
                  </WorkspaceLayout>
                </ProtectedRoute>
              }
            />
            <Route
              path="/privacy-consents"
              element={
                <ProtectedRoute>
                  <WorkspaceLayout>
                    <PrivacyConsentsPage />
                  </WorkspaceLayout>
                </ProtectedRoute>
              }
            />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    </ToastProvider>,
  );
}

describe('Phase 3 frontend backend API integrations', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('loads real active session count and recent security activity on Dashboard', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/auth/me')) return jsonResponse(MOCK_USER);
      if (url.endsWith('/users/me/consents')) return jsonResponse([]);
      if (url.includes('/auth/sessions')) {
        return jsonResponse({
          items: [
            {
              id: 's1',
              is_current: true,
              user_agent: 'Desktop Chrome',
              created_at: '2026-12-30T09:00:00Z',
              last_seen_at: '2026-12-30T10:00:00Z',
              expires_at: '2026-12-31T09:00:00Z',
              idle_expires_at: '2026-12-30T12:00:00Z',
              revoked_at: null,
              revocation_reason: null,
            },
          ],
          total: 3,
          page: 1,
          page_size: 1,
          total_pages: 3,
        });
      }
      if (url.includes('/users/me/activity')) {
        return jsonResponse({
          items: [
            {
              id: 'ev1',
              event_type: 'user.preferences.updated',
              outcome: 'success',
              request_id: 'req-p3',
              metadata: {},
              occurred_at: '2026-12-30T10:05:00Z',
            },
          ],
          total: 1,
          page: 1,
          page_size: 5,
          total_pages: 1,
        });
      }
      return jsonResponse({}, 404);
    });

    renderWorkspace('/dashboard');
    expect(await screen.findByText('user.preferences.updated')).toBeInTheDocument();
    expect(screen.getByText('3')).toBeInTheDocument();
    expect(screen.getByText(/email address verified/i)).toBeInTheDocument();
  });

  it('manages sessions, revokes others, changes password, requests verification, and persists preferences', async () => {
    const user = userEvent.setup();
    let prefs = {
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
    };
    const calls: string[] = [];

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      const method = init?.method ?? 'GET';
      calls.push(`${method} ${url}`);
      if (url.endsWith('/auth/me')) return jsonResponse(MOCK_USER);
      if (url.endsWith('/auth/csrf')) return jsonResponse({ csrf_token: 'csrf.sig' });
      if (url.includes('/auth/sessions/revoke-others') && method === 'POST') {
        return jsonResponse({ revoked_count: 1, message: 'Revoked 1 other active session(s).' });
      }
      if (url.includes('/auth/sessions/s2') && method === 'DELETE') {
        return jsonResponse({ message: 'Session revoked successfully.' });
      }
      if (url.includes('/auth/sessions') && method === 'GET') {
        return jsonResponse({
          items: [
            {
              id: 's1',
              is_current: true,
              user_agent: 'Desktop Chrome',
              created_at: '2026-12-30T09:00:00Z',
              last_seen_at: '2026-12-30T10:00:00Z',
              expires_at: '2026-12-31T09:00:00Z',
              idle_expires_at: '2026-12-30T12:00:00Z',
              revoked_at: null,
              revocation_reason: null,
            },
            {
              id: 's2',
              is_current: false,
              user_agent: 'Phone Safari',
              created_at: '2026-12-29T09:00:00Z',
              last_seen_at: '2026-12-29T10:00:00Z',
              expires_at: '2026-12-31T09:00:00Z',
              idle_expires_at: '2026-12-30T12:00:00Z',
              revoked_at: null,
              revocation_reason: null,
            },
          ],
          total: 2,
          page: 1,
          page_size: 20,
          total_pages: 1,
        });
      }
      if (url.endsWith('/auth/change-password') && method === 'POST') {
        return jsonResponse({
          revoked_count: 1,
          message: 'Password updated. Other active sessions were revoked.',
        });
      }
      if (url.endsWith('/auth/email/verification/request') && method === 'POST') {
        return jsonResponse({
          already_verified: false,
          delivered: false,
          provider: 'disabled',
          message:
            'Verification token generated, but email delivery is not configured on this server.',
        });
      }
      if (url.endsWith('/users/me/preferences') && method === 'GET') {
        return jsonResponse(prefs);
      }
      if (url.endsWith('/users/me/preferences') && method === 'PATCH') {
        const patch = JSON.parse(String(init?.body)) as Record<string, unknown>;
        prefs = { ...prefs, ...patch };
        return jsonResponse(prefs);
      }
      return jsonResponse({}, 404);
    });

    renderWorkspace('/settings');
    expect(await screen.findByText('Phone Safari')).toBeInTheDocument();

    // Revoke other sessions
    await user.click(screen.getByRole('button', { name: /revoke other sessions \(1\)/i }));
    await user.click(screen.getByRole('button', { name: /revoke others/i }));
    expect(await screen.findByText(/other sessions revoked/i)).toBeInTheDocument();

    // Revoke individual session
    const revokeBtns = screen.getAllByRole('button', { name: /^revoke$/i });
    const otherRevokeBtn = revokeBtns[1];
    expect(otherRevokeBtn).toBeDefined();
    if (otherRevokeBtn) await user.click(otherRevokeBtn);
    await user.click(screen.getByRole('button', { name: /revoke session/i }));
    expect(await screen.findByText(/session revoked/i)).toBeInTheDocument();

    // Change password
    await user.type(screen.getByLabelText(/current password/i), 'OldStrong!2026#');
    await user.type(screen.getByLabelText(/^new password/i, { selector: 'input' }), 'NewStr0ng!2027#');
    await user.type(screen.getByLabelText(/confirm new password/i), 'NewStr0ng!2027#');
    await user.click(screen.getByRole('button', { name: /update password/i }));
    expect(
      await screen.findByText(/password updated\. other active sessions were revoked\./i),
    ).toBeInTheDocument();

    // Request email verification (truthfully reports disabled provider)
    await user.click(screen.getByRole('button', { name: /request verification token/i }));
    const notices = await screen.findAllByText(
      /email delivery is not configured on this server/i,
    );
    expect(notices.length).toBeGreaterThanOrEqual(1);

    // Persistent preferences update
    await user.click(screen.getByRole('tab', { name: /workspace preferences/i }));
    const productUpdatesSwitch = await screen.findByRole('switch', {
      name: /product update emails/i,
    });
    await user.click(productUpdatesSwitch);
    expect(await screen.findByText(/preference saved/i)).toBeInTheDocument();
    expect(calls.some((c) => c.startsWith('PATCH ') && c.endsWith('/users/me/preferences'))).toBe(
      true,
    );
  });

  it('filters consent history, creates/deletes data export, and deactivates account without calling logout', async () => {
    const user = userEvent.setup();
    const calls: string[] = [];
    let deactivateBody: unknown = null;

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      const method = init?.method ?? 'GET';
      calls.push(`${method} ${url}`);
      if (url.endsWith('/auth/me')) return jsonResponse(MOCK_USER);
      if (url.endsWith('/auth/csrf')) return jsonResponse({ csrf_token: 'csrf.sig' });
      if (url.includes('/users/me/consents/history')) {
        return jsonResponse({
          items: [
            {
              id: 'ch1',
              consent_type: 'privacy_policy',
              policy_version: '1.0.0',
              granted: true,
              source: 'web',
              recorded_at: '2026-12-30T09:00:00Z',
            },
          ],
          total: 1,
          page: 1,
          page_size: 8,
          total_pages: 1,
        });
      }
      if (url.endsWith('/users/me/consents')) return jsonResponse([]);
      if (url.endsWith('/users/me/export') && method === 'POST') {
        return jsonResponse(
          {
            id: 'exp-123',
            status: 'ready',
            format: 'json',
            byte_size: 420,
            expires_at: '2026-12-31T09:00:00Z',
            downloaded_count: 0,
            created_at: '2026-12-30T09:00:00Z',
          },
          201,
        );
      }
      if (url.endsWith('/users/me/export/exp-123') && method === 'DELETE') {
        return jsonResponse({ message: 'Data export deleted.' });
      }
      if (url.endsWith('/users/me/deactivate') && method === 'POST') {
        deactivateBody = JSON.parse(String(init?.body));
        return jsonResponse({ message: 'Account deactivated and all active sessions revoked.' });
      }
      return jsonResponse({}, 404);
    });

    renderWorkspace('/privacy-consents');
    expect(await screen.findByText(/append-only consent audit history/i)).toBeInTheDocument();

    // Filter policy updates query string
    await user.selectOptions(screen.getByLabelText(/filter policy/i), 'privacy_policy');
    await waitFor(() => {
      expect(calls.some((c) => c.includes('consent_type=privacy_policy'))).toBe(true);
    });

    // Generate & delete export
    await user.click(screen.getByRole('button', { name: /generate json export/i }));
    expect(await screen.findByRole('button', { name: /download \(420 bytes\)/i })).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /delete export/i }));
    expect(await screen.findByText(/export deleted/i)).toBeInTheDocument();

    // Deactivate account requires password + confirmation checkbox and clears session locally
    await user.click(screen.getByRole('button', { name: /deactivate my account/i }));
    await user.type(screen.getByLabelText(/current password/i), 'ValidPass!2026#');
    await user.click(
      screen.getByRole('checkbox', { name: /i understand this will deactivate my account/i }),
    );
    await user.click(screen.getByRole('button', { name: /^deactivate account$/i }));

    expect(await screen.findByRole('heading', { name: /public landing/i })).toBeInTheDocument();
    expect(deactivateBody).toEqual({
      current_password: 'ValidPass!2026#',
      confirm: true,
      reason: 'user_requested',
    });
    expect(calls.some((c) => c.endsWith('/auth/logout'))).toBe(false);
  });
});