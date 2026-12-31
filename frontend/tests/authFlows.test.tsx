import type { ReactElement } from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ErrorBoundary } from '../src/components/ErrorBoundary';
import { GuestRoute, ProtectedRoute } from '../src/components/RouteGuards';
import { ToastProvider } from '../src/components/ui/Toast';
import { AuthLayout } from '../src/layouts/AuthLayout';
import { PublicLayout } from '../src/layouts/PublicLayout';
import { WorkspaceLayout } from '../src/layouts/WorkspaceLayout';
import { DashboardPage } from '../src/pages/DashboardPage';
import { LandingPage } from '../src/pages/LandingPage';
import { LoginPage } from '../src/pages/LoginPage';
import { NotFoundPage } from '../src/pages/NotFoundPage';
import { RegisterPage } from '../src/pages/RegisterPage';
import { AuthProvider } from '../src/store/authContext';

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

function renderWithRoutes(initialEntry = '/') {
  return render(
    <ToastProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={[initialEntry]}>
          <Routes>
            <Route
              path="/"
              element={
                <PublicLayout fullBleed>
                  <LandingPage />
                </PublicLayout>
              }
            />
            <Route
              path="/login"
              element={
                <AuthLayout>
                  <GuestRoute>
                    <LoginPage />
                  </GuestRoute>
                </AuthLayout>
              }
            />
            <Route
              path="/register"
              element={
                <AuthLayout>
                  <GuestRoute>
                    <RegisterPage />
                  </GuestRoute>
                </AuthLayout>
              }
            />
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
              path="*"
              element={
                <PublicLayout>
                  <NotFoundPage />
                </PublicLayout>
              }
            />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    </ToastProvider>,
  );
}

describe('VEER AI auth and routing regression tests', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders the landing page with non-diagnostic disclaimer and live health status', async () => {
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/auth/me')) {
        return jsonResponse(
          { error: { code: 'unauthorized', message: 'Authentication required.', request_id: null } },
          401,
        );
      }
      if (url.endsWith('/health')) {
        return jsonResponse({
          status: 'ok',
          service: 'VEER AI',
          version: '0.1.0',
          environment: 'test',
          timestamp: new Date().toISOString(),
        });
      }
      return jsonResponse({}, 404);
    });

    renderWithRoutes('/');

    expect(
      screen.getByRole('heading', {
        name: /transforming healthcare information into intelligent insights/i,
      }),
    ).toBeInTheDocument();
    expect(screen.getByLabelText(/medical information disclaimer/i)).toBeInTheDocument();
    expect(await screen.findByText(/API v0.1.0 online/i)).toBeInTheDocument();
  });

  it('redirects unauthenticated users from /dashboard to /login', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      jsonResponse(
        { error: { code: 'unauthorized', message: 'Authentication required.', request_id: null } },
        401,
      ),
    );

    renderWithRoutes('/dashboard');

    expect(await screen.findByRole('heading', { name: /sign in to veer ai/i })).toBeInTheDocument();
  });

  it('validates login form and displays API errors clearly', async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/auth/me')) {
        return jsonResponse(
          { error: { code: 'unauthorized', message: 'Auth required', request_id: null } },
          401,
        );
      }
      if (url.endsWith('/auth/csrf')) {
        return jsonResponse({ csrf_token: 'nonce123456789012.sig' });
      }
      if (url.endsWith('/auth/login')) {
        return jsonResponse(
          {
            error: {
              code: 'invalid_credentials',
              message: 'Invalid email or password.',
              request_id: 'r1',
            },
          },
          401,
        );
      }
      return jsonResponse({}, 404);
    });

    renderWithRoutes('/login');
    await screen.findByRole('heading', { name: /sign in to veer ai/i });

    await user.click(screen.getByRole('button', { name: /^sign in$/i }));
    expect(screen.getByText(/email address is required/i)).toBeInTheDocument();
    expect(screen.getByText(/password is required/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/email address/i), 'patient@example.com');
    await user.type(
      screen.getByLabelText(/^password/i, { selector: 'input' }),
      'WrongPassword!123',
    );
    await user.click(screen.getByRole('button', { name: /^sign in$/i }));

    expect(await screen.findByText(/invalid email or password/i)).toBeInTheDocument();
  });

  it('handles CSRF failure error guidance on login', async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/auth/me')) {
        return jsonResponse(
          { error: { code: 'unauthorized', message: 'Auth required', request_id: null } },
          401,
        );
      }
      if (url.endsWith('/auth/csrf')) {
        return jsonResponse({ csrf_token: 'nonce123456789012.sig' });
      }
      if (url.endsWith('/auth/login')) {
        return jsonResponse(
          {
            error: {
              code: 'csrf_failed',
              message: 'CSRF token mismatch.',
              request_id: 'r2',
            },
          },
          403,
        );
      }
      return jsonResponse({}, 404);
    });

    renderWithRoutes('/login');
    await screen.findByRole('heading', { name: /sign in to veer ai/i });

    await user.type(screen.getByLabelText(/email address/i), 'patient@example.com');
    await user.type(
      screen.getByLabelText(/^password/i, { selector: 'input' }),
      'ValidPass!2026',
    );
    await user.click(screen.getByRole('button', { name: /^sign in$/i }));

    expect(await screen.findByText(/refresh the page and try again/i)).toBeInTheDocument();
  });

  it('validates registration form password match and required acknowledgements', async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      jsonResponse(
        { error: { code: 'unauthorized', message: 'Auth required', request_id: null } },
        401,
      ),
    );

    renderWithRoutes('/register');
    await screen.findByRole('heading', { name: /create your veer ai account/i });

    await user.type(screen.getByLabelText(/display name/i), 'Harika');
    await user.type(screen.getByLabelText(/email address/i), 'harika@example.com');
    await user.type(
      screen.getByLabelText(/^password/i, { selector: 'input' }),
      'StrongPass!2026',
    );
    await user.type(screen.getByLabelText(/confirm password/i), 'MismatchPass!2026');
    await user.click(screen.getByRole('button', { name: /create account/i }));

    expect(screen.getByText(/passwords do not match/i)).toBeInTheDocument();
    expect(screen.getByText(/you must accept the terms/i)).toBeInTheDocument();
  });

  it('renders authenticated dashboard and loads live consents, sessions, and activity', async () => {
    const mockUser = {
      id: '11111111-1111-1111-1111-111111111111',
      email: 'verified@example.com',
      is_active: true,
      is_verified: false,
      role: 'user',
      last_login_at: '2026-12-30T10:00:00Z',
      created_at: '2026-12-30T09:00:00Z',
      profile: {
        display_name: 'Verified Member',
        preferred_language: 'en',
        timezone: 'UTC',
        updated_at: '2026-12-30T09:00:00Z',
      },
    };

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/auth/me')) return jsonResponse(mockUser);
      if (url.endsWith('/users/me/consents')) {
        return jsonResponse([
          {
            id: '22222222-2222-2222-2222-222222222222',
            consent_type: 'ai_disclaimer',
            policy_version: '1.0.0',
            granted: true,
            source: 'web',
            recorded_at: '2026-12-30T09:00:00Z',
          },
        ]);
      }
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
          total: 2,
          page: 1,
          page_size: 1,
          total_pages: 2,
        });
      }
      if (url.includes('/users/me/activity')) {
        return jsonResponse({
          items: [
            {
              id: 'a1',
              event_type: 'auth.login',
              outcome: 'success',
              request_id: 'req-1',
              metadata: {},
              occurred_at: '2026-12-30T10:00:00Z',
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

    renderWithRoutes('/dashboard');

    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /welcome, verified member/i })).toBeInTheDocument();
    });
    expect(await screen.findByText(/Non-Diagnostic AI Disclaimer/i)).toBeInTheDocument();
    expect(await screen.findByText('auth.login')).toBeInTheDocument();
    expect(screen.getByText('2')).toBeInTheDocument();
  });

  it('renders 404 page for unknown routes', async () => {
    vi.spyOn(globalThis, 'fetch').mockResolvedValue(
      jsonResponse(
        { error: { code: 'unauthorized', message: 'Auth required', request_id: null } },
        401,
      ),
    );

    renderWithRoutes('/non-existent-route');
    expect(await screen.findByRole('heading', { name: /page not found/i })).toBeInTheDocument();
  });

  it('captures render errors cleanly with ErrorBoundary', () => {
    const spy = vi.spyOn(console, 'error').mockImplementation(() => undefined);
    function Boom(): ReactElement {
      throw new Error('boom');
    }

    render(
      <ErrorBoundary>
        <Boom />
      </ErrorBoundary>,
    );

    expect(screen.getByRole('heading', { name: /something went wrong/i })).toBeInTheDocument();
    spy.mockRestore();
  });
});
