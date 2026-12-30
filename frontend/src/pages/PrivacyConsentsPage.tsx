import { ShieldCheck } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Alert,
  Badge,
  Button,
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
  ConfirmationDialog,
  EmptyState,
  ErrorState,
  PageHeader,
  Pagination,
  Skeleton,
  Switch,
  useToast,
} from '../components/ui';
import { ApiError } from '../services/apiClient';
import { authService } from '../services/authService';
import type { ConsentRecord, ConsentType } from '../types/auth';
import {
  CONSENT_CATALOG,
  CONSENT_LABELS,
  CURRENT_POLICY_VERSION,
} from '../utils/constants';
import { formatUtcDateTime } from '../utils/date';

const PAGE_SIZE = 8;

interface PendingWithdrawal {
  consentType: ConsentType;
  title: string;
}

export function PrivacyConsentsPage() {
  const { showToast } = useToast();
  const [records, setRecords] = useState<ConsentRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyType, setBusyType] = useState<ConsentType | null>(null);
  const [pendingWithdrawal, setPendingWithdrawal] = useState<PendingWithdrawal | null>(null);
  const [page, setPage] = useState(1);

  const loadConsents = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const data = await authService.listConsents(signal);
      setRecords(data);
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return;
      setError(err instanceof ApiError ? err.message : 'Unable to load consent records.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadConsents(controller.signal);
    return () => controller.abort();
  }, [loadConsents]);

  const latestByType = useMemo(() => {
    const map = new Map<ConsentType, ConsentRecord>();
    for (const row of records) {
      if (!map.has(row.consent_type)) {
        map.set(row.consent_type, row);
      }
    }
    return map;
  }, [records]);

  const submitConsentChange = async (consentType: ConsentType, granted: boolean) => {
    setBusyType(consentType);
    try {
      const created = await authService.recordConsent({
        consent_type: consentType,
        policy_version: CURRENT_POLICY_VERSION,
        granted,
      });
      setRecords((prev) => [created, ...prev]);
      setPage(1);
      showToast({
        title: granted ? 'Consent recorded' : 'Withdrawal recorded',
        description: `${CONSENT_LABELS[consentType]} (v${created.policy_version}) saved to your append-only audit log.`,
        variant: 'success',
      });
    } catch (err) {
      showToast({
        title: 'Unable to update consent',
        description: err instanceof ApiError ? err.message : 'Please check your connection and retry.',
        variant: 'error',
      });
    } finally {
      setBusyType(null);
      setPendingWithdrawal(null);
    }
  };

  const pagedRecords = useMemo(() => {
    const start = (page - 1) * PAGE_SIZE;
    return records.slice(start, start + PAGE_SIZE);
  }, [records, page]);

  return (
    <div className="space-y-8 animate-fade-in">
      <PageHeader
        title="Privacy & Consents"
        description="Inspect and update your explicit consent decisions. Every update appends a new UTC-timestamped record — previous decisions are never silently overwritten."
        breadcrumbs={[
          { label: 'Workspace', to: '/dashboard' },
          { label: 'Privacy & Consents' },
        ]}
      />

      <Alert variant="info" title="Data Minimization Guarantee (Phase 2)">
        No medical documents, lab values, or diagnoses are collected or processed yet. Optional
        notices are never preselected.
      </Alert>

      {loading && (
        <div className="grid gap-4 md:grid-cols-2">
          <Skeleton className="h-36 w-full" label="Loading consent policies" />
          <Skeleton className="h-36 w-full" />
        </div>
      )}

      {error && (
        <ErrorState
          title="Unable to retrieve consent status"
          description={error}
          onRetry={() => void loadConsents()}
        />
      )}

      {!loading && !error && (
        <>
          <section aria-labelledby="consent-controls-heading" className="grid gap-5 md:grid-cols-2">
            <h2 id="consent-controls-heading" className="sr-only">
              Consent Controls
            </h2>
            {CONSENT_CATALOG.map((item) => {
              const latest = latestByType.get(item.type);
              const isGranted = latest?.granted === true;
              const isBusy = busyType === item.type;

              return (
                <Card key={item.type} className="flex flex-col justify-between gap-4">
                  <div className="space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h3 className="text-base font-semibold text-[var(--color-navy-900)]">
                        {item.title}
                      </h3>
                      <div className="flex items-center gap-1.5">
                        <Badge variant={item.required ? 'navy' : 'neutral'}>
                          {item.required ? 'Required' : 'Optional'}
                        </Badge>
                        <Badge variant={isGranted ? 'success' : latest ? 'danger' : 'warning'}>
                          {isGranted ? 'Accepted' : latest ? 'Withdrawn' : 'Not recorded'}
                        </Badge>
                      </div>
                    </div>

                    <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
                      {item.description}
                    </p>

                    {item.policyPath && (
                      <Link
                        to={item.policyPath}
                        className="inline-flex text-xs font-medium text-[var(--color-brand-primary)] hover:underline"
                      >
                        Read full policy
                      </Link>
                    )}
                  </div>

                  <div className="border-t border-[var(--color-border)] pt-3.5">
                    {item.required ? (
                      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--color-text-muted)]">
                        <span>
                          {latest
                            ? `Last recorded: ${formatUtcDateTime(latest.recorded_at)}`
                            : 'No decision recorded yet.'}
                        </span>
                        <div className="flex items-center gap-2">
                          {isGranted ? (
                            <Button
                              variant="outline"
                              size="sm"
                              disabled={isBusy}
                              onClick={() =>
                                setPendingWithdrawal({ consentType: item.type, title: item.title })
                              }
                            >
                              Record withdrawal
                            </Button>
                          ) : (
                            <Button
                              variant="primary"
                              size="sm"
                              loading={isBusy}
                              onClick={() => void submitConsentChange(item.type, true)}
                            >
                              Accept v{CURRENT_POLICY_VERSION}
                            </Button>
                          )}
                        </div>
                      </div>
                    ) : (
                      <Switch
                        checked={isGranted}
                        disabled={isBusy}
                        label={isGranted ? 'Optional notice accepted' : 'Optional notice not accepted'}
                        description={
                          latest
                            ? `Last updated ${formatUtcDateTime(latest.recorded_at)}`
                            : 'Never preselected — toggle to record your preference.'
                        }
                        onChange={(next) => void submitConsentChange(item.type, next)}
                      />
                    )}
                  </div>
                </Card>
              );
            })}
          </section>

          <Card className="space-y-4">
            <CardHeader>
              <CardTitle>Append-Only Consent Audit History</CardTitle>
              <CardDescription>
                Chronological ledger of consent decisions recorded by the backend (v
                {CURRENT_POLICY_VERSION}).
              </CardDescription>
            </CardHeader>

            {records.length === 0 ? (
              <EmptyState
                icon={<ShieldCheck className="h-5 w-5" />}
                title="No history entries"
                description="Use the policy controls above to record a consent decision."
              />
            ) : (
              <>
                <div className="overflow-x-auto">
                  <table className="w-full border-collapse text-left text-sm">
                    <thead>
                      <tr className="border-b border-[var(--color-border)] text-xs font-semibold uppercase tracking-wide text-[var(--color-text-muted)]">
                        <th className="py-2.5 pr-4">Policy</th>
                        <th className="py-2.5 pr-4">Version</th>
                        <th className="py-2.5 pr-4">Decision</th>
                        <th className="py-2.5 pr-4">Source</th>
                        <th className="py-2.5">Recorded (UTC)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {pagedRecords.map((row) => (
                        <tr
                          key={row.id}
                          className="border-b border-[var(--color-border)] last:border-0"
                        >
                          <td className="py-2.5 pr-4 font-medium text-[var(--color-text-primary)]">
                            {CONSENT_LABELS[row.consent_type]}
                          </td>
                          <td className="py-2.5 pr-4 font-mono text-xs text-[var(--color-text-secondary)]">
                            {row.policy_version}
                          </td>
                          <td className="py-2.5 pr-4">
                            <Badge variant={row.granted ? 'success' : 'danger'}>
                              {row.granted ? 'Granted' : 'Withdrawn'}
                            </Badge>
                          </td>
                          <td className="py-2.5 pr-4 text-xs text-[var(--color-text-secondary)]">
                            {row.source}
                          </td>
                          <td className="py-2.5 font-mono text-xs text-[var(--color-text-muted)]">
                            {formatUtcDateTime(row.recorded_at)}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <Pagination
                  currentPage={page}
                  totalItems={records.length}
                  pageSize={PAGE_SIZE}
                  onPageChange={setPage}
                />
              </>
            )}
          </Card>
        </>
      )}

      <ConfirmationDialog
        open={Boolean(pendingWithdrawal)}
        onClose={() => setPendingWithdrawal(null)}
        onConfirm={() => {
          if (pendingWithdrawal) {
            void submitConsentChange(pendingWithdrawal.consentType, false);
          }
        }}
        title={`Withdraw ${pendingWithdrawal?.title ?? 'consent'}?`}
        description="This policy is marked required for full platform participation. Withdrawing records an auditable withdrawal entry immediately; note that automated account deletion is not yet available."
        confirmLabel="Record withdrawal"
        cancelLabel="Cancel"
        variant="danger"
        loading={Boolean(busyType)}
      />
    </div>
  );
}
