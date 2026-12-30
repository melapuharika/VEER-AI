import { Lock, LogOut, Palette, ShieldCheck } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  Alert,
  Badge,
  Button,
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
  ConfirmationDialog,
  PageHeader,
  RadioGroup,
  Switch,
  Tabs,
  useToast,
} from '../components/ui';
import { useAuth } from '../hooks/useAuth';
import { formatUtcDateTime } from '../utils/date';

const DENSITY_PREF_KEY = 'veer_ui_reading_density';

function readDensity(): string {
  try {
    return window.localStorage.getItem(DENSITY_PREF_KEY) ?? 'comfortable';
  } catch {
    return 'comfortable';
  }
}

export function SettingsPage() {
  const { user, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState('security');
  const [density, setDensity] = useState(readDensity);
  const [highFocusRing, setHighFocusRing] = useState(true);
  const [confirmSignOut, setConfirmSignOut] = useState(false);
  const [signingOut, setSigningOut] = useState(false);

  const handleDensityChange = (value: string) => {
    setDensity(value);
    try {
      window.localStorage.setItem(DENSITY_PREF_KEY, value);
    } catch {
      // Ignore storage restrictions.
    }
    showToast({
      title: 'Display preference saved locally',
      description: `Reading density set to ${value} in this browser only.`,
      variant: 'info',
    });
  };

  const handleSignOut = async () => {
    setSigningOut(true);
    try {
      await logout();
      setConfirmSignOut(false);
      navigate('/', { replace: true });
    } finally {
      setSigningOut(false);
    }
  };

  if (!user) return null;

  return (
    <div className="space-y-8 animate-fade-in">
      <PageHeader
        title="Settings"
        description="Manage session security, local interface preferences, and privacy links."
        breadcrumbs={[
          { label: 'Workspace', to: '/dashboard' },
          { label: 'Settings' },
        ]}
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
                <Card className="space-y-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <CardHeader>
                      <CardTitle>Current Browser Session</CardTitle>
                      <CardDescription>
                        Protected by an HttpOnly opaque cookie and session-bound CSRF token.
                      </CardDescription>
                    </CardHeader>
                    <Badge variant="success" dot>
                      Authenticated
                    </Badge>
                  </div>

                  <dl className="grid gap-4 text-sm sm:grid-cols-2">
                    <div className="rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-bg-muted)] p-3.5">
                      <dt className="text-xs text-[var(--color-text-muted)]">Signed-In Account</dt>
                      <dd className="mt-1 font-medium text-[var(--color-navy-900)]">{user.email}</dd>
                    </div>
                    <div className="rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-bg-muted)] p-3.5">
                      <dt className="text-xs text-[var(--color-text-muted)]">Last Sign-In (UTC)</dt>
                      <dd className="mt-1 font-mono text-xs font-medium text-[var(--color-navy-900)]">
                        {formatUtcDateTime(user.last_login_at)}
                      </dd>
                    </div>
                  </dl>

                  <div className="flex flex-wrap items-center justify-end gap-2.5 border-t border-[var(--color-border)] pt-4">
                    <Button
                      variant="danger"
                      leftIcon={<LogOut className="h-4 w-4" aria-hidden="true" />}
                      onClick={() => setConfirmSignOut(true)}
                    >
                      Sign out current session
                    </Button>
                  </div>
                </Card>

                <Card className="space-y-3">
                  <CardHeader>
                    <CardTitle>Additional Security Controls (Future Backend Scope)</CardTitle>
                    <CardDescription>
                      Listed transparently so no unsupported controls are simulated.
                    </CardDescription>
                  </CardHeader>
                  <ul className="space-y-2 list-disc pl-5 text-sm text-[var(--color-text-secondary)]">
                    <li>Password reset &amp; change flow — requires backend email/credential endpoints.</li>
                    <li>Multi-factor authentication (TOTP / passkeys) — planned beyond Phase 2.</li>
                    <li>Active device list &amp; sign-out-all-devices — requires session listing API.</li>
                  </ul>
                </Card>
              </div>
            ),
          },
          {
            id: 'preferences',
            label: 'Workspace Preferences',
            icon: <Palette className="h-4 w-4" />,
            content: (
              <Card className="space-y-6">
                <CardHeader>
                  <CardTitle>Local Interface Preferences</CardTitle>
                  <CardDescription>
                    Stored only as non-sensitive UI preferences in this browser. No account or
                    session data is placed in <code>localStorage</code>.
                  </CardDescription>
                </CardHeader>

                <RadioGroup
                  name="reading-density"
                  legend="Reading density"
                  value={density}
                  onChange={handleDensityChange}
                  options={[
                    {
                      value: 'comfortable',
                      label: 'Comfortable (Recommended)',
                      description: 'Generous spacing for calmer review of notices and forms.',
                    },
                    {
                      value: 'compact',
                      label: 'Compact',
                      description: 'Tighter visual pacing preference marker for future tables.',
                    },
                  ]}
                />

                <div className="border-t border-[var(--color-border)] pt-5">
                  <Switch
                    checked={highFocusRing}
                    onChange={setHighFocusRing}
                    label="Enhanced keyboard focus visibility"
                    description="VEER AI keeps WCAG-compliant focus rings enabled across all interactive controls."
                    disabled
                  />
                </div>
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
                    Review how Phase 1/2 handles data and manage your recorded consents.
                  </CardDescription>
                </CardHeader>
                <Alert variant="info">
                  Server-side consent history is managed on the dedicated Privacy &amp; Consents
                  page.
                </Alert>
                <div className="flex flex-wrap gap-3">
                  <Link
                    to="/privacy-consents"
                    className="inline-flex min-h-10 items-center rounded-[var(--radius-md)] bg-[var(--color-brand-primary)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-primary-hover)] no-underline"
                  >
                    Manage Privacy &amp; Consents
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
