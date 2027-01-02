import { Download, ShieldCheck, Trash2, UserX } from 'lucide-react';
import { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import {
  Alert,
  Badge,
  Button,
  Card,
  CardDescription,
  CardHeader,
  CardTitle,
  Checkbox,
  ConfirmationDialog,
  EmptyState,
  ErrorState,
  PageHeader,
  Pagination,
  PasswordInput,
  Select,
  Skeleton,
  Switch,
  useToast,
} from '../components/ui';
import { useAuth } from '../hooks/useAuth';
import { ApiError } from '../services/apiClient';
import { authService } from '../services/authService';
import type { ConsentRecord, ConsentType } from '../types/auth';
import type { DataExportMetadata } from '../types/phase3';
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
  const { clearSessionLocally } = useAuth();
  const { showToast } = useToast();
  const location = useLocation();

  const [allLatest, setAllLatest] = useState<ConsentRecord[]>([]);
  const [historyItems, setHistoryItems] = useState<ConsentRecord[]>([]);
  const [historyTotal, setHistoryTotal] = useState(0);
  const [filterType, setFilterType] = useState<ConsentType | ''>('');
  const [filterGranted, setFilterGranted] = useState<'true' | 'false' | ''>('');
  const [page, setPage] = useState(1);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [busyType, setBusyType] = useState<ConsentType | null>(null);
  const [pendingWithdrawal, setPendingWithdrawal] = useState<PendingWithdrawal | null>(null);

  // Data export state
  const [latestExport, setLatestExport] = useState<DataExportMetadata | null>(null);
  const [exportBusy, setExportBusy] = useState(false);

  // Account deactivation state
  const [deactivateOpen, setDeactivateOpen] = useState(false);
  const [deactivatePassword, setDeactivatePassword] = useState('');
  const [deactivateConfirm, setDeactivateConfirm] = useState(false);
  const [deactivateError, setDeactivateError] = useState<string | null>(null);
  const [deactivateBusy, setDeactivateBusy] = useState(false);

  const loadData = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const [latestRows, histRes] = await Promise.all([
        authService.listConsents(signal),
        authService.listConsentHistory(
          {
            consentType: filterType,
            granted: filterGranted,
            page,
            pageSize: PAGE_SIZE,
          },
          signal,
        ),
      ]);
      setAllLatest(latestRows);
      setHistoryItems(histRes.items);
      setHistoryTotal(histRes.total);
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return;
      setError(err instanceof ApiError ? err.message : 'Unable to load consent records.');
    } finally {
      setLoading(false);
    }
  }, [filterType, filterGranted, page]);

  useEffect(() => {
    const controller = new AbortController();
    void loadData(controller.signal);
    return () => controller.abort();
  }, [loadData]);

  const latestByType = useMemo(() => {
    const map = new Map<ConsentType, ConsentRecord>();
    for (const row of allLatest) {
      if (!map.has(row.consent_type)) {
        map.set(row.consent_type, row);
      }
    }
    return map;
  }, [allLatest]);

  const submitConsentChange = async (consentType: ConsentType, granted: boolean) => {
    setBusyType(consentType);
    try {
      const created = await authService.recordConsent({
        consent_type: consentType,
        policy_version: CURRENT_POLICY_VERSION,
        granted,
      });
      setPage(1);
      await loadData();
      showToast({
        title: granted ? 'Consent recorded' : 'Withdrawal recorded',
        description: `${CONSENT_LABELS[consentType]} (v${created.policy_version}) appended to your audit log.`,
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

  const handleCreateExport = async () => {
    setExportBusy(true);
    try {
      const created = await authService.createDataExport();
      setLatestExport(created);
      showToast({
        title: 'Data export ready',
        description: `JSON snapshot (${created.byte_size} bytes) expires at ${formatUtcDateTime(created.expires_at)}.`,
        variant: 'success',
      });
    } catch (err) {
      showToast({
        title: 'Export failed',
        description: err instanceof ApiError ? err.message : 'Unable to create data export.',
        variant: 'error',
      });
    } finally {
      setExportBusy(false);
    }
  };

  const handleDownloadExport = async () => {
    if (!latestExport) return;
    setExportBusy(true);
    try {
      const blob = await authService.downloadDataExport(latestExport.id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `veer-ai-export-${latestExport.id}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      showToast({ title: 'Download started', variant: 'info' });
    } catch (err) {
      showToast({
        title: 'Download failed',
        description: err instanceof Error ? err.message : 'Unable to download export.',
        variant: 'error',
      });
    } finally {
      setExportBusy(false);
    }
  };

  const handleDeleteExport = async () => {
    if (!latestExport) return;
    setExportBusy(true);
    try {
      await authService.deleteDataExport(latestExport.id);
      setLatestExport(null);
      showToast({ title: 'Export deleted', variant: 'info' });
    } catch (err) {
      showToast({
        title: 'Delete failed',
        description: err instanceof ApiError ? err.message : 'Unable to delete export.',
        variant: 'error',
      });
    } finally {
      setExportBusy(false);
    }
  };

  const handleConfirmDeactivate = async () => {
    setDeactivateError(null);
    if (!deactivatePassword) {
      setDeactivateError('Enter your current password to confirm.');
      return;
    }
    if (!deactivateConfirm) {
      setDeactivateError('Check the confirmation box before deactivating.');
      return;
    }

    setDeactivateBusy(true);
    try {
      await authService.deactivateAccount({
        current_password: deactivatePassword,
        confirm: true,
        reason: 'user_requested',
      });
      setDeactivateOpen(false);
      clearSessionLocally(location.pathname);
    } catch (err) {
      setDeactivateError(
        err instanceof ApiError ? err.message : 'Unable to deactivate account right now.',
      );
    } finally {
      setDeactivateBusy(false);
    }
  };

  return (
    <div className="space-y-8 animate-fade-in">
      <PageHeader
        title="Privacy & Consents"
        description="Inspect consent decisions, filter your immutable server-side history, export account data, or deactivate your account."
        breadcrumbs={[{ label: 'Workspace', to: '/dashboard' }, { label: 'Privacy & Consents' }]}
      />

      <Alert variant="info" title="Data Minimization Guarantee (Phase 3)">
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
          onRetry={() => void loadData()}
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

          {/* SERVER-SIDE PAGINATED & FILTERABLE HISTORY */}
          <Card className="min-w-0 space-y-4">
            <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
              <CardHeader className="min-w-0">
                <CardTitle>Append-Only Consent Audit History</CardTitle>
                <CardDescription className="break-words">
                  Retrieved from{' '}
                  <code className="break-all">GET /api/v1/users/me/consents/history</code> (v
                  {CURRENT_POLICY_VERSION}).
                </CardDescription>
              </CardHeader>
              <div className="grid gap-3 sm:grid-cols-2">
                <Select
                  label="Filter policy"
                  value={filterType}
                  onChange={(e) => {
                    setFilterType(e.target.value as ConsentType | '');
                    setPage(1);
                  }}
                  options={[
                    { value: '', label: 'All policies' },
                    { value: 'terms_of_service', label: 'Terms of Service' },
                    { value: 'privacy_policy', label: 'Privacy Policy' },
                    { value: 'ai_disclaimer', label: 'Non-Diagnostic AI Disclaimer' },
                    { value: 'health_data_notice', label: 'Future Health Data Notice' },
                  ]}
                />
                <Select
                  label="Filter status"
                  value={filterGranted}
                  onChange={(e) => {
                    setFilterGranted(e.target.value as 'true' | 'false' | '');
                    setPage(1);
                  }}
                  options={[
                    { value: '', label: 'All decisions' },
                    { value: 'true', label: 'Granted' },
                    { value: 'false', label: 'Withdrawn' },
                  ]}
                />
              </div>
            </div>

            {historyItems.length === 0 ? (
              <EmptyState
                icon={<ShieldCheck className="h-5 w-5" />}
                title="No matching history entries"
                description="Adjust filters above or record a new consent decision."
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
                      {historyItems.map((row) => (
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
                  totalItems={historyTotal}
                  pageSize={PAGE_SIZE}
                  onPageChange={setPage}
                />
              </>
            )}
          </Card>

          {/* PERSONAL DATA EXPORT */}
          <Card className="space-y-4">
            <CardHeader>
              <CardTitle>Personal Data Export (JSON)</CardTitle>
              <CardDescription>
                Generate a time-bounded snapshot of your profile, preferences, consents, session
                metadata, and security activity. Excludes password hashes and token secrets.
              </CardDescription>
            </CardHeader>

            <div className="flex flex-wrap items-center gap-3">
              <Button
                variant="outline"
                loading={exportBusy}
                leftIcon={<Download className="h-4 w-4" aria-hidden="true" />}
                onClick={() => void handleCreateExport()}
              >
                Generate JSON export
              </Button>
              {latestExport && (
                <>
                  <Button
                    variant="primary"
                    disabled={exportBusy}
                    onClick={() => void handleDownloadExport()}
                  >
                    Download ({latestExport.byte_size} bytes)
                  </Button>
                  <Button
                    variant="ghost"
                    disabled={exportBusy}
                    leftIcon={<Trash2 className="h-4 w-4" aria-hidden="true" />}
                    onClick={() => void handleDeleteExport()}
                  >
                    Delete export
                  </Button>
                  <span className="text-xs text-[var(--color-text-muted)]">
                    Expires {formatUtcDateTime(latestExport.expires_at)}
                  </span>
                </>
              )}
            </div>
          </Card>

          {/* ACCOUNT DEACTIVATION */}
          <Card className="space-y-4 border-[var(--color-danger-border)]">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-[var(--color-danger-text)]">
                <UserX className="h-5 w-5" aria-hidden="true" />
                Deactivate Account
              </CardTitle>
              <CardDescription>
                Reversibly deactivates your account, revokes all active sessions immediately, and
                preserves immutable audit and consent records.
              </CardDescription>
            </CardHeader>
            <div>
              <Button
                variant="danger"
                onClick={() => {
                  setDeactivateError(null);
                  setDeactivatePassword('');
                  setDeactivateConfirm(false);
                  setDeactivateOpen(true);
                }}
              >
                Deactivate my account
              </Button>
            </div>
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
        description="This policy is marked required for full platform participation. Withdrawing appends an auditable withdrawal entry immediately."
        confirmLabel="Record withdrawal"
        cancelLabel="Cancel"
        variant="danger"
        loading={Boolean(busyType)}
      />

      <ConfirmationDialog
        open={deactivateOpen}
        onClose={() => setDeactivateOpen(false)}
        onConfirm={() => void handleConfirmDeactivate()}
        title="Confirm account deactivation"
        description="All active sessions will be revoked and sign-in disabled until reactivated by an authorized administrator."
        confirmLabel="Deactivate account"
        cancelLabel="Cancel"
        variant="danger"
        loading={deactivateBusy}
      >
        <div className="space-y-3 pt-1">
          {deactivateError && <Alert variant="error">{deactivateError}</Alert>}
          <PasswordInput
            label="Current password"
            autoComplete="current-password"
            value={deactivatePassword}
            onChange={(e) => setDeactivatePassword(e.target.value)}
            required
          />
          <Checkbox
            checked={deactivateConfirm}
            onChange={(e) => setDeactivateConfirm(e.target.checked)}
            label="I understand this will deactivate my account and sign me out everywhere."
          />
        </div>
      </ConfirmationDialog>
    </div>
  );
}
