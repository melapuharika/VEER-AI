import { useCallback, useEffect, useState, type FormEvent } from 'react';
import { Alert } from '../components/Alert';
import { Button } from '../components/Button';
import { Card } from '../components/Card';
import { Input } from '../components/Input';
import { Spinner } from '../components/Spinner';
import { useAuth } from '../hooks/useAuth';
import { ApiError } from '../services/apiClient';
import { authService } from '../services/authService';
import type { ConsentRecord } from '../types/auth';

const CONSENT_LABELS: Record<ConsentRecord['consent_type'], string> = {
  terms_of_service: 'Terms of Service',
  privacy_policy: 'Privacy Policy',
  health_data_notice: 'Health Data Notice',
  ai_disclaimer: 'Non-Diagnostic AI Disclaimer',
};

export function DashboardPage() {
  const { user, updateProfile } = useAuth();

  const [displayName, setDisplayName] = useState(user?.profile?.display_name ?? '');
  const [preferredLanguage, setPreferredLanguage] = useState(
    user?.profile?.preferred_language ?? 'en',
  );
  const [timezone, setTimezone] = useState(user?.profile?.timezone ?? 'UTC');
  const [profileSaving, setProfileSaving] = useState(false);
  const [profileMessage, setProfileMessage] = useState<string | null>(null);
  const [profileError, setProfileError] = useState<string | null>(null);

  const [consents, setConsents] = useState<ConsentRecord[]>([]);
  const [consentsLoading, setConsentsLoading] = useState(true);
  const [consentsError, setConsentsError] = useState<string | null>(null);

  useEffect(() => {
    setDisplayName(user?.profile?.display_name ?? '');
    setPreferredLanguage(user?.profile?.preferred_language ?? 'en');
    setTimezone(user?.profile?.timezone ?? 'UTC');
  }, [user?.profile?.display_name, user?.profile?.preferred_language, user?.profile?.timezone]);

  const loadConsents = useCallback(async (signal?: AbortSignal) => {
    setConsentsLoading(true);
    setConsentsError(null);
    try {
      const rows = await authService.listConsents(signal);
      setConsents(rows);
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') return;
      setConsentsError(
        error instanceof ApiError ? error.message : 'Unable to load consent records.',
      );
    } finally {
      setConsentsLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadConsents(controller.signal);
    return () => controller.abort();
  }, [loadConsents]);

  const handleSaveProfile = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setProfileMessage(null);
    setProfileError(null);

    if (!displayName.trim()) {
      setProfileError('Display name cannot be blank.');
      return;
    }

    setProfileSaving(true);
    try {
      await updateProfile({
        display_name: displayName.trim(),
        preferred_language: preferredLanguage.trim(),
        timezone: timezone.trim(),
      });
      setProfileMessage('Profile preferences updated.');
    } catch (error) {
      setProfileError(
        error instanceof ApiError ? error.message : 'Unable to update profile preferences.',
      );
    } finally {
      setProfileSaving(false);
    }
  };

  if (!user) return null;

  return (
    <div className="space-y-8">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-[var(--color-brand-primary)]">
            Authenticated Account Foundation
          </p>
          <h1 className="text-3xl font-bold tracking-tight text-[var(--color-text-primary)]">
            Welcome, {user.profile?.display_name ?? user.email}
          </h1>
          <p className="text-sm text-[var(--color-text-secondary)]">
            Signed in as {user.email} · Role: {user.role}
          </p>
        </div>
      </div>

      <Alert variant="info" title="Phase 1 Scope">
        Medical document uploads, historical health timelines, and Nebius + NVIDIA AI explanations
        are intentionally deferred to later phases. This workspace verifies authentication,
        session lifecycle, profile updates, and consent audit records.
      </Alert>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="space-y-5">
          <div>
            <h2 className="text-lg font-semibold text-[var(--color-text-primary)]">
              Account Preferences
            </h2>
            <p className="text-sm text-[var(--color-text-secondary)]">
              Non-medical preferences linked to your account.
            </p>
          </div>

          {profileMessage && <Alert variant="success">{profileMessage}</Alert>}
          {profileError && <Alert variant="error">{profileError}</Alert>}

          <form onSubmit={handleSaveProfile} className="space-y-4">
            <Input
              label="Display name"
              value={displayName}
              onChange={(e) => setDisplayName(e.target.value)}
              required
            />
            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Preferred language"
                hint="Example: en or en-US"
                value={preferredLanguage}
                onChange={(e) => setPreferredLanguage(e.target.value)}
                required
              />
              <Input
                label="Timezone"
                hint="Example: UTC or Asia/Kolkata"
                value={timezone}
                onChange={(e) => setTimezone(e.target.value)}
                required
              />
            </div>
            <Button type="submit" loading={profileSaving}>
              Save preferences
            </Button>
          </form>
        </Card>

        <Card className="space-y-5">
          <div>
            <h2 className="text-lg font-semibold text-[var(--color-text-primary)]">
              Consent History
            </h2>
            <p className="text-sm text-[var(--color-text-secondary)]">
              Append-only record of policy acknowledgements for your account.
            </p>
          </div>

          {consentsLoading && (
            <div className="flex items-center gap-2 text-sm text-[var(--color-text-secondary)]">
              <Spinner size="sm" label="Loading consents" />
              <span>Loading consent records...</span>
            </div>
          )}

          {consentsError && <Alert variant="error">{consentsError}</Alert>}

          {!consentsLoading && !consentsError && consents.length === 0 && (
            <p className="text-sm text-[var(--color-text-muted)]">No consent records found.</p>
          )}

          {!consentsLoading && !consentsError && consents.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-sm">
                <thead>
                  <tr className="border-b border-[var(--color-border)] text-xs font-semibold uppercase text-[var(--color-text-muted)]">
                    <th className="py-2 pr-3">Policy</th>
                    <th className="py-2 pr-3">Version</th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2">Recorded (UTC)</th>
                  </tr>
                </thead>
                <tbody>
                  {consents.map((record) => (
                    <tr key={record.id} className="border-b border-[var(--color-border)] last:border-0">
                      <td className="py-2.5 pr-3 font-medium text-[var(--color-text-primary)]">
                        {CONSENT_LABELS[record.consent_type]}
                      </td>
                      <td className="py-2.5 pr-3 text-[var(--color-text-secondary)]">
                        {record.policy_version}
                      </td>
                      <td className="py-2.5 pr-3">
                        <span
                          className={
                            record.granted
                              ? 'rounded-full bg-[var(--color-status-success-bg)] px-2 py-0.5 text-xs font-medium text-[var(--color-status-success-text)]'
                              : 'rounded-full bg-[var(--color-status-danger-bg)] px-2 py-0.5 text-xs font-medium text-[var(--color-status-danger-text)]'
                          }
                        >
                          {record.granted ? 'Accepted' : 'Withdrawn'}
                        </span>
                      </td>
                      <td className="py-2.5 font-mono text-xs text-[var(--color-text-muted)]">
                        {new Date(record.recorded_at).toISOString().slice(0, 19).replace('T', ' ')}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
