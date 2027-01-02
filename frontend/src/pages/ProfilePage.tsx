import { RotateCcw, Save } from 'lucide-react';
import { useEffect, useState, type FormEvent } from 'react';
import { Link } from 'react-router-dom';
import {
  Alert,
  Avatar,
  Badge,
  Button,
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
  ConfirmationDialog,
  Input,
  PageHeader,
  Select,
  useToast,
} from '../components/ui';
import { useAuth } from '../hooks/useAuth';
import { ApiError } from '../services/apiClient';
import { LANGUAGE_OPTIONS, TIMEZONE_OPTIONS } from '../utils/constants';
import { formatUtcDateTime } from '../utils/date';

export function ProfilePage() {
  const { user, updateProfile } = useAuth();
  const { showToast } = useToast();

  const initialName = user?.profile?.display_name ?? '';
  const initialLang = user?.profile?.preferred_language ?? 'en';
  const initialTz = user?.profile?.timezone ?? 'UTC';

  const [displayName, setDisplayName] = useState(initialName);
  const [preferredLanguage, setPreferredLanguage] = useState(initialLang);
  const [timezone, setTimezone] = useState(initialTz);
  const [nameError, setNameError] = useState<string | null>(null);
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [confirmDiscard, setConfirmDiscard] = useState(false);

  useEffect(() => {
    setDisplayName(initialName);
    setPreferredLanguage(initialLang);
    setTimezone(initialTz);
  }, [initialName, initialLang, initialTz]);

  const isDirty =
    displayName !== initialName ||
    preferredLanguage !== initialLang ||
    timezone !== initialTz;

  useEffect(() => {
    if (!isDirty) return;
    const onBeforeUnload = (event: BeforeUnloadEvent) => {
      event.preventDefault();
    };
    window.addEventListener('beforeunload', onBeforeUnload);
    return () => window.removeEventListener('beforeunload', onBeforeUnload);
  }, [isDirty]);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);

    const trimmedName = displayName.trim();
    if (!trimmedName) {
      setNameError('Display name is required.');
      return;
    }
    if (trimmedName.length > 120) {
      setNameError('Display name must be at most 120 characters.');
      return;
    }
    setNameError(null);

    setSaving(true);
    try {
      await updateProfile({
        display_name: trimmedName,
        preferred_language: preferredLanguage,
        timezone,
      });
      showToast({
        title: 'Profile saved',
        description: 'Your account preferences were updated.',
        variant: 'success',
      });
    } catch (error) {
      setFormError(
        error instanceof ApiError
          ? error.message
          : 'Unable to save profile changes. Please try again.',
      );
    } finally {
      setSaving(false);
    }
  };

  const handleDiscard = () => {
    setDisplayName(initialName);
    setPreferredLanguage(initialLang);
    setTimezone(initialTz);
    setNameError(null);
    setFormError(null);
    setConfirmDiscard(false);
  };

  if (!user) return null;

  return (
    <div className="space-y-8 animate-fade-in">
      <PageHeader
        title="Profile"
        description="Manage your non-medical account identity and localization preferences."
        breadcrumbs={[
          { label: 'Workspace', to: '/dashboard' },
          { label: 'Profile' },
        ]}
        badge={isDirty ? <Badge variant="warning">Unsaved changes</Badge> : undefined}
      />

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="space-y-5 lg:col-span-4">
          <div className="flex items-center gap-4">
            <Avatar name={displayName || user.email} email={user.email} size="lg" />
            <div className="min-w-0">
              <p className="truncate text-base font-semibold text-[var(--color-navy-900)]">
                {user.profile?.display_name ?? user.email}
              </p>
              <p className="truncate text-xs text-[var(--color-text-secondary)]">{user.email}</p>
              <div className="mt-2 flex flex-wrap gap-1.5">
                <Badge variant="navy" className="capitalize">
                  {user.role}
                </Badge>
                <Badge variant={user.is_verified ? 'success' : 'neutral'}>
                  {user.is_verified ? 'Verified' : 'Unverified'}
                </Badge>
              </div>
            </div>
          </div>

          <dl className="space-y-3 border-t border-[var(--color-border)] pt-4 text-xs">
            <div className="flex items-center justify-between gap-2">
              <dt className="text-[var(--color-text-muted)]">Account Created</dt>
              <dd className="font-mono text-[var(--color-text-primary)]">
                {formatUtcDateTime(user.created_at)}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2">
              <dt className="text-[var(--color-text-muted)]">Last Sign-In</dt>
              <dd className="font-mono text-[var(--color-text-primary)]">
                {formatUtcDateTime(user.last_login_at)}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2">
              <dt className="text-[var(--color-text-muted)]">Profile Updated</dt>
              <dd className="font-mono text-[var(--color-text-primary)]">
                {formatUtcDateTime(user.profile?.updated_at)}
              </dd>
            </div>
          </dl>

          <p className="text-xs leading-relaxed text-[var(--color-text-muted)]">
            Review consent records in{' '}
            <Link
              to="/privacy-consents"
              className="font-medium text-[var(--color-brand-primary)] hover:underline"
            >
              Privacy &amp; Consents
            </Link>
            .
          </p>
        </Card>

        <Card className="space-y-6 lg:col-span-8">
          <CardHeader>
            <CardTitle>Personal Preferences</CardTitle>
            <CardDescription>
              Saved directly via <code>PATCH /api/v1/users/me</code>. Do not enter medical notes in
              your display name.
            </CardDescription>
          </CardHeader>

          {formError && (
            <Alert variant="error" title="Could not update profile">
              {formError}
            </Alert>
          )}

          <form onSubmit={handleSubmit} noValidate className="space-y-4">
            <Input
              label="Display name"
              value={displayName}
              onChange={(e) => {
                setDisplayName(e.target.value);
                if (nameError) setNameError(null);
              }}
              error={nameError}
              hint="Visible inside your VEER AI workspace (1–120 characters)."
              required
            />

            <div className="grid gap-4 sm:grid-cols-2">
              <Select
                label="Preferred language"
                value={preferredLanguage}
                onChange={(e) => setPreferredLanguage(e.target.value)}
                options={LANGUAGE_OPTIONS}
              />
              <Select
                label="Timezone"
                value={timezone}
                onChange={(e) => setTimezone(e.target.value)}
                options={TIMEZONE_OPTIONS}
              />
            </div>

            <div className="flex flex-wrap items-center justify-end gap-2.5 border-t border-[var(--color-border)] pt-4">
              <Button
                variant="outline"
                disabled={!isDirty || saving}
                leftIcon={<RotateCcw className="h-4 w-4" aria-hidden="true" />}
                onClick={() => setConfirmDiscard(true)}
              >
                Discard changes
              </Button>
              <Button
                type="submit"
                variant="primary"
                disabled={!isDirty}
                loading={saving}
                leftIcon={<Save className="h-4 w-4" aria-hidden="true" />}
              >
                Save preferences
              </Button>
            </div>
          </form>
        </Card>
      </div>

      <Card className="space-y-2">
        <CardHeader>
          <CardTitle>Email, Password &amp; Account Deletion</CardTitle>
          <CardDescription>Planned capabilities requiring future backend APIs.</CardDescription>
        </CardHeader>
        <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
          Self-service email updates, password changes, data export archives, and permanent account
          deletion endpoints are not yet implemented in the Phase 1 backend contract. These actions
          are intentionally unavailable rather than simulated.
        </p>
      </Card>

      <ConfirmationDialog
        open={confirmDiscard}
        onClose={() => setConfirmDiscard(false)}
        onConfirm={handleDiscard}
        title="Discard unsaved changes?"
        description="Your edits to display name, language, or timezone will revert to the last saved values."
        confirmLabel="Discard changes"
        cancelLabel="Keep editing"
        variant="danger"
      />
    </div>
  );
}
