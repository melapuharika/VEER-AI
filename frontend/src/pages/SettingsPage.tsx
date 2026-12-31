import {
  KeyRound,
  Lock,
  LogOut,
  MailCheck,
  MonitorSmartphone,
  Palette,
  ShieldCheck,
} from 'lucide-react';
import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  Alert,
  Badge,
  Button,
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
  ConfirmationDialog,
  ErrorState,
  PageHeader,
  PasswordInput,
  RadioGroup,
  Select,
  Skeleton,
  Switch,
  Tabs,
  useToast,
} from '../components/ui';
import { useAuth } from '../hooks/useAuth';
import { ApiError } from '../services/apiClient';
import { authService } from '../services/authService';
import type {
  DateFormat,
  ReadingDensity,
  SessionSummary,
  ThemeChoice,
  UserPreferences,
} from '../types/phase3';
import { formatUtcDateTime } from '../utils/date';
import { validatePasswordForRegistration } from '../utils/validation';

export function SettingsPage() {
  const { user, clearSessionLocally } = useAuth();
  const { showToast } = useToast();
  const location = useLocation();

  const [activeTab, setActiveTab] = useState('security');

  // Sessions
  const [sessions, setSessions] = useState<SessionSummary[]>([]);
  const [sessionsLoading, setSessionsLoading] = useState(true);
  const [sessionsError, setSessionsError] = useState<string | null>(null);
  const [revokeTarget, setRevokeTarget] = useState<SessionSummary | null>(null);
  const [confirmRevokeOthers, setConfirmRevokeOthers] = useState(false);
  const [sessionBusy, setSessionBusy] = useState(false);

  // Password change
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [confirmNewPassword, setConfirmNewPassword] = useState('');
  const [pwError, setPwError] = useState<string | null>(null);
  const [pwSaving, setPwSaving] = useState(false);

  // Email verification
  const [verifyBusy, setVerifyBusy] = useState(false);
  const [verifyNote, setVerifyNote] = useState<string | null>(null);

  // Persistent preferences
  const [prefs, setPrefs] = useState<UserPreferences | null>(null);
  const [prefsLoading, setPrefsLoading] = useState(true);
  const [prefsError, setPrefsError] = useState<string | null>(null);
  const [prefsSaving, setPrefsSaving] = useState(false);

  // Sign out
  const [confirmSignOut, setConfirmSignOut] = useState(false);
  const [signingOut, setSigningOut] = useState(false);

  const loadSessions = useCallback(async (signal?: AbortSignal) => {
    setSessionsLoading(true);
    setSessionsError(null);
    try {
      const res = await authService.listSessions({ page: 1, pageSize: 20 }, signal);
      setSessions(res.items);
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return;
      setSessionsError(err instanceof ApiError ? err.message : 'Unable to load active sessions.');
    } finally {
      setSessionsLoading(false);
    }
  }, []);

  const loadPreferences = useCallback(async (signal?: AbortSignal) => {
    setPrefsLoading(true);
    setPrefsError(null);
    try {
      const data = await authService.getPreferences(signal);
      setPrefs(data);
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return;
      setPrefsError(err instanceof ApiError ? err.message : 'Unable to load preferences.');
    } finally {
      setPrefsLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadSessions(controller.signal);
    void loadPreferences(controller.signal);
    return () => controller.abort();
  }, [loadSessions, loadPreferences]);

  const handleUpdatePref = async (patch: Partial<Omit<UserPreferences, 'updated_at'>>) => {
    setPrefsSaving(true);
    try {
      const updated = await authService.updatePreferences(patch);
      setPrefs(updated);
      showToast({
        title: 'Preference saved',
        description: 'Your preference was persisted to your account.',
        variant: 'success',
      });
    } catch (err) {
      showToast({
        title: 'Failed to save preference',
        description: err instanceof ApiError ? err.message : 'Please try again.',
        variant: 'error',
      });
    } finally {
      setPrefsSaving(false);
    }
  };

  const handlePasswordChange = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setPwError(null);

    if (!currentPassword) {
      setPwError('Current password is required.');
      return;
    }
    const policyErr = validatePasswordForRegistration(newPassword, user?.email ?? '');
    if (policyErr) {
      setPwError(policyErr);
      return;
    }
    if (newPassword !== confirmNewPassword) {
      setPwError('New passwords do not match.');
      return;
    }

    setPwSaving(true);
    try {
      const res = await authService.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      });
      setCurrentPassword('');
      setNewPassword('');
      setConfirmNewPassword('');
      showToast({
        title: 'Password updated',
        description: res.message,
        variant: 'success',
      });
      void loadSessions();
    } catch (err) {
      setPwError(err instanceof ApiError ? err.message : 'Unable to update password.');
    } finally {
      setPwSaving(false);
    }
  };

  const handleRequestVerification = async () => {
    setVerifyBusy(true);
    setVerifyNote(null);
    try {
      const res = await authService.requestEmailVerification();
      setVerifyNote(res.message);
      showToast({
        title: res.delivered ? 'Verification dispatched' : 'Email provider not configured',
        description: res.message,
        variant: res.delivered ? 'success' : 'warning',
      });
    } catch (err) {
      showToast({
        title: 'Verification request failed',
        description: err instanceof ApiError ? err.message : 'Please try again.',
        variant: 'error',
      });
    } finally {
      setVerifyBusy(false);
    }
  };

  const handleConfirmRevokeSingle = async () => {
    if (!revokeTarget) return;
    setSessionBusy(true);
    try {
      await authService.revokeSession(revokeTarget.id);
      const revokedSelf = revokeTarget.is_current;
      setRevokeTarget(null);
      if (revokedSelf) {
        clearSessionLocally(location.pathname);
        return;
      }
      showToast({ title: 'Session revoked', variant: 'success' });
      void loadSessions();
    } catch (err) {
      showToast({
        title: 'Unable to revoke session',
        description: err instanceof ApiError ? err.message : 'Please try again.',
        variant: 'error',
      });
    } finally {
      setSessionBusy(false);
    }
  };

  const handleConfirmRevokeOthers = async () => {
    setSessionBusy(true);
    try {
      const res = await authService.revokeOtherSessions();
      setConfirmRevokeOthers(false);
      showToast({ title: 'Other sessions revoked', description: res.message, variant: 'success' });
      void loadSessions();
    } catch (err) {
      showToast({
        title: 'Unable to revoke sessions',
        description: err instanceof ApiError ? err.message : 'Please try again.',
        variant: 'error',
      });
    } finally {
      setSessionBusy(false);
    }
  };

  const handleSignOut = async () => {
    setSigningOut(true);
    try {
      await authService.logout();
      setConfirmSignOut(false);
      clearSessionLocally(location.pathname);
    } finally {
      setSigningOut(false);
    }
  };

  if (!user) return null;

  const otherSessionsCount = sessions.filter((s) => !s.is_current).length;

  return (
    <div className="space-y-8 animate-fade-in">
      <PageHeader
        title="Settings"
        description="Manage active sessions, password security, email verification status, and persistent workspace preferences."
        breadcrumbs={[{ label: 'Workspace', to: '/dashboard' }, { label: 'Settings' }]}
      />

      <Tabs
        label="Settings sections"
        activeId={activeTab}
        onChange={setActiveTab}
        items={[
          {
            id: 'security',
            label: 'Security & Sessions',
            icon: <Lock className="h-4 w-4" />,
            content: (
              <div className="space-y-6">
                {/* Active Sessions */}
                <Card className="space-y-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <CardHeader className="min-w-0">
                      <CardTitle className="flex items-center gap-2">
                        <MonitorSmartphone className="h-5 w-5 shrink-0" aria-hidden="true" />
                        Active Sessions
                      </CardTitle>
                      <CardDescription className="break-words">
                        Manage server-side sessions backed by{' '}
                        <code className="break-all">GET /api/v1/auth/sessions</code>.
                      </CardDescription>
                    </CardHeader>
                    <div className="flex flex-wrap gap-2">
                      {otherSessionsCount > 0 && (
                        <Button
                          variant="outline"
                          size="sm"
                          onClick={() => setConfirmRevokeOthers(true)}
                        >
                          Revoke other sessions ({otherSessionsCount})
                        </Button>
                      )}
                      <Button
                        variant="danger"
                        size="sm"
                        leftIcon={<LogOut className="h-4 w-4" aria-hidden="true" />}
                        onClick={() => setConfirmSignOut(true)}
                      >
                        Sign out
                      </Button>
                    </div>
                  </div>

                  {sessionsLoading && <Skeleton className="h-24 w-full" label="Loading sessions" />}
                  {sessionsError && (
                    <ErrorState description={sessionsError} onRetry={() => void loadSessions()} />
                  )}
                  {!sessionsLoading && !sessionsError && (
                    <ul className="divide-y divide-[var(--color-border)] list-none p-0 m-0">
                      {sessions.map((sess) => (
                        <li
                          key={sess.id}
                          className="flex flex-col justify-between gap-3 py-3 sm:flex-row sm:items-center"
                        >
                          <div className="min-w-0 space-y-0.5">
                            <div className="flex flex-wrap items-center gap-2">
                              <span className="truncate text-sm font-medium text-[var(--color-navy-900)]">
                                {sess.user_agent ?? 'Browser session'}
                              </span>
                              {sess.is_current && <Badge variant="success">Current</Badge>}
                            </div>
                            <p className="font-mono text-xs text-[var(--color-text-muted)]">
                              Last seen: {formatUtcDateTime(sess.last_seen_at)} · Expires:{' '}
                              {formatUtcDateTime(sess.expires_at)}
                            </p>
                          </div>
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => setRevokeTarget(sess)}
                          >
                            Revoke
                          </Button>
                        </li>
                      ))}
                    </ul>
                  )}
                </Card>

                {/* Change Password */}
                <Card className="space-y-4">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2">
                      <KeyRound className="h-5 w-5" aria-hidden="true" />
                      Change Password
                    </CardTitle>
                    <CardDescription>
                      Updating your password re-hashes with Argon2id and revokes all other active
                      sessions.
                    </CardDescription>
                  </CardHeader>

                  {pwError && <Alert variant="error">{pwError}</Alert>}

                  <form onSubmit={handlePasswordChange} noValidate className="grid gap-4 sm:grid-cols-2">
                    <div className="sm:col-span-2">
                      <PasswordInput
                        label="Current password"
                        autoComplete="current-password"
                        value={currentPassword}
                        onChange={(e) => setCurrentPassword(e.target.value)}
                        required
                      />
                    </div>
                    <PasswordInput
                      label="New password"
                      autoComplete="new-password"
                      value={newPassword}
                      onChange={(e) => setNewPassword(e.target.value)}
                      required
                    />
                    <PasswordInput
                      label="Confirm new password"
                      autoComplete="new-password"
                      value={confirmNewPassword}
                      onChange={(e) => setConfirmNewPassword(e.target.value)}
                      required
                    />
                    <div className="flex justify-end sm:col-span-2">
                      <Button type="submit" variant="navy" loading={pwSaving}>
                        Update password
                      </Button>
                    </div>
                  </form>
                </Card>

                {/* Email Verification */}
                <Card className="space-y-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <CardHeader>
                      <CardTitle className="flex items-center gap-2">
                        <MailCheck className="h-5 w-5" aria-hidden="true" />
                        Email Verification
                      </CardTitle>
                      <CardDescription>
                        Account email: <strong>{user.email}</strong>
                      </CardDescription>
                    </CardHeader>
                    <Badge variant={user.is_verified ? 'success' : 'warning'}>
                      {user.is_verified ? 'Verified' : 'Unverified'}
                    </Badge>
                  </div>

                  {verifyNote && <Alert variant="info">{verifyNote}</Alert>}

                  {!user.is_verified && (
                    <Button
                      variant="outline"
                      size="sm"
                      loading={verifyBusy}
                      onClick={() => void handleRequestVerification()}
                    >
                      Request verification token
                    </Button>
                  )}
                </Card>
              </div>
            ),
          },
          {
            id: 'preferences',
            label: 'Workspace Preferences',
            icon: <Palette className="h-4 w-4" />,
            content: (
              <Card className="min-w-0 space-y-6">
                <CardHeader className="min-w-0">
                  <CardTitle>Persistent Preferences</CardTitle>
                  <CardDescription className="break-words">
                    Saved directly in the backend database via{' '}
                    <code className="break-all">PATCH /api/v1/users/me/preferences</code>.
                  </CardDescription>
                </CardHeader>

                {prefsLoading && <Skeleton className="h-40 w-full" label="Loading preferences" />}
                {prefsError && (
                  <ErrorState description={prefsError} onRetry={() => void loadPreferences()} />
                )}

                {!prefsLoading && !prefsError && prefs && (
                  <div className="space-y-6">
                    <div className="grid gap-4 sm:grid-cols-2">
                      <Select
                        label="Theme preference"
                        value={prefs.theme}
                        disabled={prefsSaving}
                        onChange={(e) =>
                          void handleUpdatePref({ theme: e.target.value as ThemeChoice })
                        }
                        options={[
                          { value: 'system', label: 'System default' },
                          { value: 'light', label: 'Light' },
                          { value: 'dark', label: 'Dark (saved preference)' },
                        ]}
                      />
                      <Select
                        label="Date format"
                        value={prefs.date_format}
                        disabled={prefsSaving}
                        onChange={(e) =>
                          void handleUpdatePref({ date_format: e.target.value as DateFormat })
                        }
                        options={[
                          { value: 'YYYY-MM-DD', label: 'YYYY-MM-DD (ISO 8601)' },
                          { value: 'DD/MM/YYYY', label: 'DD/MM/YYYY' },
                          { value: 'MM/DD/YYYY', label: 'MM/DD/YYYY' },
                        ]}
                      />
                    </div>

                    <RadioGroup
                      name="reading-density"
                      legend="Reading density"
                      value={prefs.reading_density}
                      onChange={(value) =>
                        void handleUpdatePref({ reading_density: value as ReadingDensity })
                      }
                      options={[
                        {
                          value: 'comfortable',
                          label: 'Comfortable (Recommended)',
                          description: 'Generous spacing for calmer review of notices and forms.',
                        },
                        {
                          value: 'compact',
                          label: 'Compact',
                          description: 'Tighter spacing preference persisted across sessions.',
                        },
                      ]}
                    />

                    <div className="space-y-4 border-t border-[var(--color-border)] pt-5">
                      <Switch
                        checked={prefs.email_security_alerts}
                        disabled={prefsSaving}
                        label="Security alert emails"
                        description="Preference flag for future transactional security notices."
                        onChange={(val) => void handleUpdatePref({ email_security_alerts: val })}
                      />
                      <Switch
                        checked={prefs.email_product_updates}
                        disabled={prefsSaving}
                        label="Product update emails (optional)"
                        description="Off by default — opt in only if you want release announcements."
                        onChange={(val) => void handleUpdatePref({ email_product_updates: val })}
                      />
                      <Switch
                        checked={prefs.reduce_motion}
                        disabled={prefsSaving}
                        label="Reduce interface motion"
                        description="Persisted preference honoring calmer UI transitions."
                        onChange={(val) => void handleUpdatePref({ reduce_motion: val })}
                      />
                    </div>
                  </div>
                )}
              </Card>
            ),
          },
          {
            id: 'privacy',
            label: 'Privacy & Legal',
            icon: <ShieldCheck className="h-4 w-4" />,
            content: (
              <Card className="space-y-4">
                <CardHeader>
                  <CardTitle>Privacy Controls &amp; Documentation</CardTitle>
                  <CardDescription>
                    Consent history, personal data exports, and account deactivation live in Privacy
                    &amp; Consents.
                  </CardDescription>
                </CardHeader>
                <div className="flex flex-wrap gap-3">
                  <Link
                    to="/privacy-consents"
                    className="inline-flex min-h-10 items-center rounded-[var(--radius-md)] bg-[var(--color-brand-primary)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-primary-hover)] no-underline"
                  >
                    Manage Privacy, Export &amp; Account
                  </Link>
                  <Link
                    to="/privacy"
                    className="inline-flex min-h-10 items-center rounded-[var(--radius-md)] border border-[var(--color-border-strong)] bg-white px-4 py-2 text-sm font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-bg-subtle)] no-underline"
                  >
                    Privacy Policy
                  </Link>
                  <Link
                    to="/terms"
                    className="inline-flex min-h-10 items-center rounded-[var(--radius-md)] border border-[var(--color-border-strong)] bg-white px-4 py-2 text-sm font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-bg-subtle)] no-underline"
                  >
                    Terms of Service
                  </Link>
                </div>
              </Card>
            ),
          },
        ]}
      />

      <ConfirmationDialog
        open={Boolean(revokeTarget)}
        onClose={() => setRevokeTarget(null)}
        onConfirm={() => void handleConfirmRevokeSingle()}
        title={revokeTarget?.is_current ? 'Revoke current session?' : 'Revoke this session?'}
        description={
          revokeTarget?.is_current
            ? 'You will be signed out of this browser immediately.'
            : 'That device will need to sign in again to access VEER AI.'
        }
        confirmLabel="Revoke session"
        variant="danger"
        loading={sessionBusy}
      />

      <ConfirmationDialog
        open={confirmRevokeOthers}
        onClose={() => setConfirmRevokeOthers(false)}
        onConfirm={() => void handleConfirmRevokeOthers()}
        title="Revoke all other sessions?"
        description="Every other active browser session will be invalidated immediately while keeping this session active."
        confirmLabel="Revoke others"
        variant="danger"
        loading={sessionBusy}
      />

      <ConfirmationDialog
        open={confirmSignOut}
        onClose={() => setConfirmSignOut(false)}
        onConfirm={() => void handleSignOut()}
        title="Sign out of VEER AI?"
        description="Your current server-side session will be revoked immediately."
        confirmLabel="Sign out"
        cancelLabel="Cancel"
        variant="danger"
        loading={signingOut}
      />
    </div>
  );
}
