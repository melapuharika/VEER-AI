import { CheckCircle2, FileKey2, Lock, ShieldCheck, Server } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Alert, Badge, Card, PageHeader } from '../components/ui';
import { systemService } from '../services/systemService';
import type { ReadinessResponse } from '../types/api';

const CONTROLS = [
  {
    icon: Lock,
    title: 'Password & Session Security',
    items: [
      'Argon2id memory-hard hashing with complexity and email-overlap rules',
      '256-bit random opaque session tokens delivered in HttpOnly, SameSite=Lax cookies',
      'Only keyed HMAC-SHA256 digests stored in the database — never raw tokens',
      'Automatic session rotation on login, absolute TTL, and idle timeout enforcement',
    ],
  },
  {
    icon: ShieldCheck,
    title: 'Browser & Request Protections',
    items: [
      'Origin/Referer validation paired with signed double-submit and session-bound CSRF tokens',
      'Strict Content-Security-Policy, X-Frame-Options: DENY, nosniff, and no-referrer headers',
      'Explicit CORS allowlist with credentialed wildcard origins rejected at startup',
      'Zero authentication tokens stored in localStorage or sessionStorage',
    ],
  },
  {
    icon: FileKey2,
    title: 'Privacy & Data Minimization',
    items: [
      'Phase 1 and Phase 2 store zero medical documents, diagnoses, or clinical records',
      'Structured logs redact secrets, passwords, cookies, and API keys automatically',
      'Client IP addresses are hashed with a keyed HMAC before audit storage',
      'AI provider configuration is backend-only and disabled (fail-closed) in Phase 2',
    ],
  },
];

export function SecurityPage() {
  const [readiness, setReadiness] = useState<ReadinessResponse | null>(null);
  const [probeError, setProbeError] = useState(false);

  useEffect(() => {
    const controller = new AbortController();
    systemService
      .getReadiness(controller.signal)
      .then((res) => setReadiness(res))
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === 'AbortError') return;
        setProbeError(true);
      });
    return () => controller.abort();
  }, []);

  return (
    <div className="space-y-8">
      <PageHeader
        title="Security & Privacy"
        description="Transparent summary of implemented security controls and current Phase 2 data boundaries."
        breadcrumbs={[{ label: 'Home', to: '/' }, { label: 'Security & Privacy' }]}
      />

      <Alert variant="info" title="Compliance Accuracy Notice">
        VEER AI implements engineering security controls inspired by OWASP guidance, but does{' '}
        <strong>not</strong> hold or claim HIPAA, SOC 2, ISO 27001, or regulatory medical device
        certification at this stage. Formal compliance review is required before storing real
        protected health information in future phases.
      </Alert>

      <div className="grid gap-6 lg:grid-cols-3">
        {CONTROLS.map((group) => {
          const Icon = group.icon;
          return (
            <Card key={group.title} className="space-y-4">
              <div className="flex h-10 w-10 items-center justify-center rounded-[var(--radius-lg)] bg-[var(--color-navy-100)] text-[var(--color-navy-900)]">
                <Icon className="h-5 w-5" aria-hidden="true" />
              </div>
              <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">{group.title}</h2>
              <ul className="space-y-2.5 list-none p-0 m-0 text-sm text-[var(--color-text-secondary)]">
                {group.items.map((line) => (
                  <li key={line} className="flex items-start gap-2">
                    <CheckCircle2
                      className="mt-0.5 h-4 w-4 shrink-0 text-[var(--color-brand-primary)]"
                      aria-hidden="true"
                    />
                    <span>{line}</span>
                  </li>
                ))}
              </ul>
            </Card>
          );
        })}
      </div>

      <Card className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <Server className="h-5 w-5 text-[var(--color-navy-900)]" aria-hidden="true" />
            <h2 className="text-lg font-semibold text-[var(--color-navy-900)]">
              Live Backend Readiness Snapshot
            </h2>
          </div>
          {readiness ? (
            <Badge variant={readiness.status === 'ready' ? 'success' : 'warning'} dot>
              {readiness.status === 'ready' ? 'Backend Ready' : 'Not Ready'}
            </Badge>
          ) : probeError ? (
            <Badge variant="neutral" dot>
              API unreachable
            </Badge>
          ) : (
            <Badge variant="neutral">Checking...</Badge>
          )}
        </div>

        {readiness ? (
          <dl className="grid gap-4 sm:grid-cols-3 text-sm">
            <div className="rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-bg-muted)] p-3.5">
              <dt className="text-xs text-[var(--color-text-muted)]">Database Check</dt>
              <dd className="mt-1 font-semibold text-[var(--color-text-primary)]">
                {readiness.checks.database}
              </dd>
            </div>
            <div className="rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-bg-muted)] p-3.5">
              <dt className="text-xs text-[var(--color-text-muted)]">AI Provider State</dt>
              <dd className="mt-1 font-semibold text-[var(--color-text-primary)]">
                Disabled (Phase 1/2)
              </dd>
            </div>
            <div className="rounded-[var(--radius-md)] border border-[var(--color-border)] bg-[var(--color-bg-muted)] p-3.5">
              <dt className="text-xs text-[var(--color-text-muted)]">Service Version</dt>
              <dd className="mt-1 font-mono font-semibold text-[var(--color-text-primary)]">
                v{readiness.version}
              </dd>
            </div>
          </dl>
        ) : (
          <p className="text-sm text-[var(--color-text-secondary)]">
            {probeError
              ? 'No backend readiness response was received from /api/v1/ready. Start the FastAPI backend to view live status.'
              : 'Probing /api/v1/ready...'}
          </p>
        )}

        <div className="pt-1 text-sm">
          <Link to="/privacy" className="font-medium text-[var(--color-brand-primary)] hover:underline">
            Read the full Phase 1/2 Privacy Policy
          </Link>
        </div>
      </Card>
    </div>
  );
}
