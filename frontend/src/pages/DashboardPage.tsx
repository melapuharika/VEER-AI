import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Circle,
  FileText,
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
import { CONSENT_CATALOG, CONSENT_LABELS } from '../utils/constants';
import { formatUtcDateTime } from '../utils/date';

export function DashboardPage() {
  const { user } = useAuth();
  const [consents, setConsents] = useState<ConsentRecord[]>([]);
  const [consentsLoading, setConsentsLoading] = useState(true);
  const [consentsError, setConsentsError] = useState<string | null>(null);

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

  useEffect(() => {
    const controller = new AbortController();
    void loadConsents(controller.signal);
    return () => controller.abort();
  }, [loadConsents]);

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
        description="Overview of your authenticated VEER AI account foundation, consent records, and upcoming workspace capabilities."
        breadcrumbs={[{ label: 'Workspace' }, { label: 'Dashboard' }]}
        badge={<Badge variant="blue">Phase 2 Foundation</Badge>}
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

      <Alert variant="info" title="Honest Phase 2 Scope">
        This dashboard displays real account and consent data from the backend API. Clinical
        documents, health timelines, activity feeds, and live AI inference are not active yet and
        are intentionally never simulated.
      </Alert>

      {/* REAL DERIVED SUMMARY CARDS */}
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
              Last Sign-In
            </span>
            <Activity className="h-4 w-4 text-[var(--color-navy-700)]" aria-hidden="true" />
          </div>
          <p className="font-mono text-sm font-semibold text-[var(--color-navy-900)]">
            {formatUtcDateTime(user.last_login_at)}
          </p>
          <p className="text-xs text-[var(--color-text-secondary)]">
            Email verified: {user.is_verified ? 'Yes' : 'Not yet (deferred)'}
          </p>
        </Card>
      </section>

      {/* WORKSPACE ENTRY POINTS */}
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
                <Badge variant="neutral">Phase 4+ Roadmap</Badge>
              </div>
              <div>
                <h3 className="text-base font-semibold text-[var(--color-navy-900)]">
                  Document Workspace
                </h3>
                <p className="mt-1 text-sm leading-relaxed text-[var(--color-text-secondary)]">
                  Review the planned medical document organization workflow and privacy safeguards.
                  Uploads and OCR processing are not yet enabled.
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
                  Explore the provider-independent conversation interface prepared for future
                  backend AI integration. No live AI model is connected in Phase 2.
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

      {/* ACCOUNT SNAPSHOT & PRIVACY OVERVIEW */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="space-y-5 lg:col-span-5">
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
                done: requiredConsentsGranted.granted === requiredConsentsGranted.total,
                label: 'Required policy acknowledgements active',
                to: '/privacy-consents',
              },
              {
                done: latestByType.get('health_data_notice')?.granted === true,
                label: 'Optional future health data notice reviewed',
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

        <Card className="space-y-5 lg:col-span-7">
          <div className="flex items-start justify-between gap-3">
            <CardHeader>
              <CardTitle>Privacy &amp; Consent Summary</CardTitle>
              <CardDescription>
                Live records retrieved from <code>GET /api/v1/users/me/consents</code>.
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

      {/* RECENT ACTIVITY (EXPLICITLY UNAVAILABLE — NO FAKE DATA) */}
      <Card>
        <CardHeader className="mb-4">
          <CardTitle>Recent Activity</CardTitle>
          <CardDescription>Security and workspace event timeline.</CardDescription>
        </CardHeader>
        <EmptyState
          icon={<Activity className="h-5 w-5" />}
          title="Activity feed endpoint not yet exposed"
          description="While security audit events are recorded server-side in PostgreSQL, a user-facing activity history API is not part of the Phase 1 backend contract. No sample events are fabricated here."
        />
      </Card>
    </div>
  );
}
