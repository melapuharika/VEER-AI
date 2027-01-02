import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Circle,
  FileText,
  MonitorSmartphone,
  MessageSquare,
  Settings,
  ShieldCheck,
  User,
} from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Alert,
  Avatar,
  Badge,
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
  EmptyState,
  ErrorState,
  PageHeader,
  Skeleton,
} from '../components/ui';
import { useAuth } from '../hooks/useAuth';
import { ApiError } from '../services/apiClient';
import { authService } from '../services/authService';
import type { ConsentRecord, ConsentType } from '../types/auth';
import type { ActivityEvent } from '../types/phase3';
import { CONSENT_CATALOG, CONSENT_LABELS } from '../utils/constants';
import { formatUtcDateTime } from '../utils/date';

export function DashboardPage() {
  const { user } = useAuth();
  const [consents, setConsents] = useState<ConsentRecord[]>([]);
  const [consentsLoading, setConsentsLoading] = useState(true);
  const [consentsError, setConsentsError] = useState<string | null>(null);

  const [activeSessionsCount, setActiveSessionsCount] = useState<number | null>(null);
  const [activity, setActivity] = useState<ActivityEvent[]>([]);
  const [activityLoading, setActivityLoading] = useState(true);
  const [activityError, setActivityError] = useState<string | null>(null);

  const loadConsents = useCallback(async (signal?: AbortSignal) => {
    setConsentsLoading(true);
    setConsentsError(null);
    try {
      const rows = await authService.listConsents(signal);
      setConsents(rows);
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') return;
      setConsentsError(
        error instanceof ApiError ? error.message : 'Unable to load consent records right now.',
      );
    } finally {
      setConsentsLoading(false);
    }
  }, []);

  const loadActivity = useCallback(async (signal?: AbortSignal) => {
    setActivityLoading(true);
    setActivityError(null);
    try {
      const [sessionsRes, activityRes] = await Promise.all([
        authService.listSessions({ page: 1, pageSize: 1 }, signal),
        authService.listActivity({ page: 1, pageSize: 5 }, signal),
      ]);
      setActiveSessionsCount(sessionsRes.total);
      setActivity(activityRes.items);
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') return;
      setActivityError(
        error instanceof ApiError ? error.message : 'Unable to load recent security activity.',
      );
    } finally {
      setActivityLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadConsents(controller.signal);
    void loadActivity(controller.signal);
    return () => controller.abort();
  }, [loadConsents, loadActivity]);

  const latestByType = useMemo(() => {
    const map = new Map<ConsentType, ConsentRecord>();
    for (const row of consents) {
      if (!map.has(row.consent_type)) {
        map.set(row.consent_type, row);
      }
    }
    return map;
  }, [consents]);

  const profileCompletion = useMemo(() => {
    const fields = [
      { key: 'display_name', filled: Boolean(user?.profile?.display_name?.trim()) },
      { key: 'preferred_language', filled: Boolean(user?.profile?.preferred_language?.trim()) },
      { key: 'timezone', filled: Boolean(user?.profile?.timezone?.trim()) },
    ];
    const completed = fields.filter((f) => f.filled).length;
    return {
      completed,
      total: fields.length,
      percent: Math.round((completed / fields.length) * 100),
    };
  }, [user]);

  const requiredConsentsGranted = useMemo(() => {
    const requiredTypes = CONSENT_CATALOG.filter((c) => c.required).map((c) => c.type);
    const granted = requiredTypes.filter((t) => latestByType.get(t)?.granted === true).length;
    return { granted, total: requiredTypes.length };
  }, [latestByType]);

  if (!user) return null;

  const displayName = user.profile?.display_name ?? user.email;

  return (
    <div className="space-y-8 animate-fade-in">
      <PageHeader
        title={`Welcome, ${displayName}`}
        description="Live overview of your authenticated VEER AI account, active sessions, consent records, and recent security activity."
        breadcrumbs={[{ label: 'Workspace' }, { label: 'Dashboard' }]}
        badge={<Badge variant="blue">Phase 3 Integrated</Badge>}
        actions={
          <Link
            to="/settings"
            className="inline-flex min-h-10 items-center gap-2 rounded-[var(--radius-md)] border border-[var(--color-border-strong)] bg-white px-4 py-2 text-sm font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-bg-subtle)] no-underline"
          >
            <Settings className="h-4 w-4" aria-hidden="true" />
            Account settings
          </Link>
        }
      />

      <Alert variant="info" title="Live Account & Security Data">
        All metrics below are loaded from real backend APIs. Clinical documents and live AI
        inference remain deferred to Phases 4+.
      </Alert>

      <section aria-labelledby="summary-heading" className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
        <h2 id="summary-heading" className="sr-only">
          Account Summary
        </h2>

        <Card className="space-y-2">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold uppercase tracking-wide text-[var(--color-text-muted)]">
              Account Status
            </span>
            <Badge variant={user.is_active ? 'success' : 'danger'}>
              {user.is_active ? 'Active' : 'Inactive'}
            </Badge>
          </div>
          <p className="text-xl font-bold text-[var(--color-navy-900)] capitalize">{user.role}</p>
          <p className="truncate text-xs text-[var(--color-text-secondary)]">{user.email}</p>
        </Card>

        <Card className="space-y-2">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold uppercase tracking-wide text-[var(--color-text-muted)]">
              Profile Completion
            </span>
            <User className="h-4 w-4 text-[var(--color-brand-primary)]" aria-hidden="true" />
          </div>
          <p className="text-xl font-bold text-[var(--color-navy-900)]">
            {profileCompletion.percent}%
          </p>
          <div
            role="progressbar"
            aria-valuenow={profileCompletion.percent}
            aria-valuemin={0}
            aria-valuemax={100}
            aria-label="Profile field completion"
            className="h-2 w-full overflow-hidden rounded-full bg-[var(--color-bg-subtle)]"
          >
            <div
              className="h-full rounded-full bg-[var(--color-brand-primary)] transition-[width]"
              style={{ width: `${profileCompletion.percent}%` }}
            />
          </div>
          <p className="text-xs text-[var(--color-text-secondary)]">
            {profileCompletion.completed} of {profileCompletion.total} preference fields set
          </p>
        </Card>

        <Card className="space-y-2">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold uppercase tracking-wide text-[var(--color-text-muted)]">
              Required Consents
            </span>
            <ShieldCheck className="h-4 w-4 text-[var(--color-brand-primary)]" aria-hidden="true" />
          </div>
          {consentsLoading ? (
            <Skeleton className="h-7 w-20" label="Loading consent count" />
          ) : consentsError ? (
            <p className="text-sm font-semibold text-[var(--color-danger-text)]">Unavailable</p>
          ) : (
            <p className="text-xl font-bold text-[var(--color-navy-900)]">
              {requiredConsentsGranted.granted} / {requiredConsentsGranted.total}
            </p>
          )}
          <p className="text-xs text-[var(--color-text-secondary)]">
            {consentsError
              ? 'Could not retrieve consent records'
              : `${consents.length} total audit entries recorded`}
          </p>
        </Card>

        <Card className="space-y-2">
          <div className="flex items-center justify-between gap-2">
            <span className="text-xs font-semibold uppercase tracking-wide text-[var(--color-text-muted)]">
              Active Sessions
            </span>
            <MonitorSmartphone className="h-4 w-4 text-[var(--color-navy-700)]" aria-hidden="true" />
          </div>
          {activityLoading ? (
            <Skeleton className="h-7 w-16" label="Loading active sessions count" />
          ) : (
            <p className="text-xl font-bold text-[var(--color-navy-900)]">
              {activeSessionsCount ?? '—'}
            </p>
          )}
          <p className="text-xs text-[var(--color-text-secondary)]">
            Email verified: {user.is_verified ? 'Yes' : 'Not yet'}
          </p>
        </Card>
      </section>

      <section aria-labelledby="workspace-entries-heading" className="space-y-4">
        <h2
          id="workspace-entries-heading"
          className="text-lg font-semibold tracking-tight text-[var(--color-navy-900)]"
        >
          Workspace Modules
        </h2>
        <div className="grid gap-5 md:grid-cols-2">
          <Card className="flex flex-col justify-between gap-4">
            <div className="space-y-3">
              <div className="flex items-start justify-between gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-[var(--radius-lg)] bg-[var(--color-navy-100)] text-[var(--color-navy-900)]">
                  <FileText className="h-5 w-5" aria-hidden="true" />
                </div>
                <Badge variant="neutral">Phase 4 Roadmap</Badge>
              </div>
              <div>
                <h3 className="text-base font-semibold text-[var(--color-navy-900)]">
                  Document Workspace
                </h3>
                <p className="mt-1 text-sm leading-relaxed text-[var(--color-text-secondary)]">
                  Review planned medical document ingestion and privacy safeguards. Uploads and OCR
                  begin in Phase 4.
                </p>
              </div>
            </div>
            <Link
              to="/documents"
              className="inline-flex w-fit items-center gap-1.5 text-sm font-semibold text-[var(--color-brand-primary)] hover:underline"
            >
              Open document workspace
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </Card>

          <Card className="flex flex-col justify-between gap-4">
            <div className="space-y-3">
              <div className="flex items-start justify-between gap-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-[var(--radius-lg)] bg-[var(--color-blue-50)] text-[var(--color-blue-700)]">
                  <MessageSquare className="h-5 w-5" aria-hidden="true" />
                </div>
                <Badge variant="blue">Interface Preview</Badge>
              </div>
              <div>
                <h3 className="text-base font-semibold text-[var(--color-navy-900)]">
                  Responsible AI Assistant
                </h3>
                <p className="mt-1 text-sm leading-relaxed text-[var(--color-text-secondary)]">
                  Explore the provider-independent assistant interface prepared for future backend
                  AI integration.
                </p>
              </div>
            </div>
            <Link
              to="/assistant"
              className="inline-flex w-fit items-center gap-1.5 text-sm font-semibold text-[var(--color-brand-primary)] hover:underline"
            >
              Open assistant interface
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </Card>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="min-w-0 space-y-5 lg:col-span-5">
          <CardHeader>
            <CardTitle>Onboarding Checklist</CardTitle>
            <CardDescription>Derived strictly from your current account state.</CardDescription>
          </CardHeader>

          <div className="flex items-center gap-3 rounded-[var(--radius-lg)] border border-[var(--color-border)] bg-[var(--color-bg-muted)] p-3.5">
            <Avatar name={displayName} email={user.email} size="md" />
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-[var(--color-navy-900)]">
                {displayName}
              </p>
              <p className="truncate text-xs text-[var(--color-text-secondary)]">
                {user.profile?.preferred_language ?? 'en'} · {user.profile?.timezone ?? 'UTC'}
              </p>
            </div>
          </div>

          <ul className="space-y-3 list-none p-0 m-0 text-sm">
            {[
              { done: true, label: 'Account created and authenticated', to: '/profile' },
              {
                done: profileCompletion.completed === profileCompletion.total,
                label: 'Profile preferences configured',
                to: '/profile',
              },
              {
                done: user.is_verified,
                label: 'Email address verified',
                to: '/settings',
              },
              {
                done: requiredConsentsGranted.granted === requiredConsentsGranted.total,
                label: 'Required policy acknowledgements active',
                to: '/privacy-consents',
              },
            ].map((item) => (
              <li key={item.label} className="flex items-center justify-between gap-2">
                <span className="flex items-center gap-2 text-[var(--color-text-primary)]">
                  {item.done ? (
                    <CheckCircle2
                      className="h-4 w-4 shrink-0 text-[var(--color-success-solid)]"
                      aria-hidden="true"
                    />
                  ) : (
                    <Circle
                      className="h-4 w-4 shrink-0 text-[var(--color-text-muted)]"
                      aria-hidden="true"
                    />
                  )}
                  <span className={item.done ? undefined : 'text-[var(--color-text-secondary)]'}>
                    {item.label}
                  </span>
                </span>
                <Link
                  to={item.to}
                  className="shrink-0 text-xs font-medium text-[var(--color-brand-primary)] hover:underline"
                >
                  Review
                </Link>
              </li>
            ))}
          </ul>
        </Card>

        <Card className="min-w-0 space-y-5 lg:col-span-7">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <CardHeader className="min-w-0">
              <CardTitle>Privacy &amp; Consent Summary</CardTitle>
              <CardDescription className="break-words">
                Live records retrieved from{' '}
                <code className="break-all">GET /api/v1/users/me/consents</code>.
              </CardDescription>
            </CardHeader>
            <Link
              to="/privacy-consents"
              className="shrink-0 text-xs font-semibold text-[var(--color-brand-primary)] hover:underline"
            >
              Manage all
            </Link>
          </div>

          {consentsLoading && (
            <div className="space-y-2.5">
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
            </div>
          )}

          {consentsError && (
            <ErrorState
              title="Could not load consents"
              description={consentsError}
              onRetry={() => void loadConsents()}
            />
          )}

          {!consentsLoading && !consentsError && consents.length === 0 && (
            <EmptyState
              icon={<ShieldCheck className="h-5 w-5" />}
              title="No consent records yet"
              description="Visit Privacy & Consents to review policy notices for your account."
            />
          )}

          {!consentsLoading && !consentsError && consents.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full border-collapse text-left text-sm">
                <thead>
                  <tr className="border-b border-[var(--color-border)] text-xs font-semibold uppercase tracking-wide text-[var(--color-text-muted)]">
                    <th className="py-2 pr-3">Policy</th>
                    <th className="py-2 pr-3">Status</th>
                    <th className="py-2">Recorded (UTC)</th>
                  </tr>
                </thead>
                <tbody>
                  {consents.slice(0, 5).map((record) => (
                    <tr
                      key={record.id}
                      className="border-b border-[var(--color-border)] last:border-0"
                    >
                      <td className="py-2.5 pr-3 font-medium text-[var(--color-text-primary)]">
                        {CONSENT_LABELS[record.consent_type]}
                      </td>
                      <td className="py-2.5 pr-3">
                        <Badge variant={record.granted ? 'success' : 'danger'}>
                          {record.granted ? 'Accepted' : 'Withdrawn'}
                        </Badge>
                      </td>
                      <td className="py-2.5 font-mono text-xs text-[var(--color-text-muted)]">
                        {formatUtcDateTime(record.recorded_at)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      </div>

      {/* REAL SECURITY ACTIVITY FEED */}
      <Card className="min-w-0 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <CardHeader className="min-w-0">
            <CardTitle>Recent Security Activity</CardTitle>
            <CardDescription className="break-words">
              Live events from <code className="break-all">GET /api/v1/users/me/activity</code>.
            </CardDescription>
          </CardHeader>
          <Link
            to="/settings"
            className="shrink-0 text-xs font-semibold text-[var(--color-brand-primary)] hover:underline"
          >
            Security settings
          </Link>
        </div>

        {activityLoading && (
          <div className="space-y-2.5">
            <Skeleton className="h-9 w-full" />
            <Skeleton className="h-9 w-full" />
          </div>
        )}

        {activityError && (
          <ErrorState
            title="Could not load activity"
            description={activityError}
            onRetry={() => void loadActivity()}
          />
        )}

        {!activityLoading && !activityError && activity.length === 0 && (
          <EmptyState
            icon={<Activity className="h-5 w-5" />}
            title="No security events yet"
            description="Sign-ins, preference changes, and consent decisions will appear here."
          />
        )}

        {!activityLoading && !activityError && activity.length > 0 && (
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-sm">
              <thead>
                <tr className="border-b border-[var(--color-border)] text-xs font-semibold uppercase tracking-wide text-[var(--color-text-muted)]">
                  <th className="py-2 pr-3">Event</th>
                  <th className="py-2 pr-3">Outcome</th>
                  <th className="py-2">Occurred (UTC)</th>
                </tr>
              </thead>
              <tbody>
                {activity.map((event) => (
                  <tr
                    key={event.id}
                    className="border-b border-[var(--color-border)] last:border-0"
                  >
                    <td className="py-2.5 pr-3 font-mono text-xs text-[var(--color-text-primary)]">
                      {event.event_type}
                    </td>
                    <td className="py-2.5 pr-3">
                      <Badge
                        variant={
                          event.outcome === 'success'
                            ? 'success'
                            : event.outcome === 'denied'
                              ? 'warning'
                              : 'danger'
                        }
                      >
                        {event.outcome}
                      </Badge>
                    </td>
                    <td className="py-2.5 font-mono text-xs text-[var(--color-text-muted)]">
                      {formatUtcDateTime(event.occurred_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
