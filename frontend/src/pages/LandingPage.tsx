import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { Card } from '../components/Card';
import { useAuth } from '../hooks/useAuth';
import { systemService } from '../services/systemService';
import type { HealthResponse } from '../types/api';

type ServiceProbeState =
  | { kind: 'idle' }
  | { kind: 'online'; data: HealthResponse }
  | { kind: 'offline' };

export function LandingPage() {
  const { status } = useAuth();
  const [health, setHealth] = useState<ServiceProbeState>({ kind: 'idle' });

  useEffect(() => {
    const controller = new AbortController();
    systemService
      .getHealth(controller.signal)
      .then((data) => setHealth({ kind: 'online', data }))
      .catch((error: unknown) => {
        if (error instanceof DOMException && error.name === 'AbortError') return;
        setHealth({ kind: 'offline' });
      });
    return () => controller.abort();
  }, []);

  return (
    <div className="space-y-12">
      <section className="mx-auto max-w-3xl text-center space-y-6 pt-4">
        <div className="inline-flex items-center gap-2 rounded-full border border-[var(--color-brand-border)] bg-[var(--color-brand-soft)] px-3.5 py-1 text-xs font-medium text-[#115e59]">
          <span>Phase 1 Engineering Foundation</span>
          {health.kind === 'online' && (
            <span className="inline-flex items-center gap-1 border-l border-[var(--color-brand-border)] pl-2 text-[var(--color-status-success-text)]">
              <span className="h-2 w-2 rounded-full bg-[#10b981]" aria-hidden="true" />
              API v{health.data.version} online
            </span>
          )}
          {health.kind === 'offline' && (
            <span className="inline-flex items-center gap-1 border-l border-[var(--color-brand-border)] pl-2 text-[var(--color-status-warning-text)]">
              <span className="h-2 w-2 rounded-full bg-[#f59e0b]" aria-hidden="true" />
              API unreachable
            </span>
          )}
        </div>

        <h1 className="text-4xl font-bold tracking-tight text-[var(--color-text-primary)] sm:text-5xl">
          Secure foundations for organized healthcare information
        </h1>

        <p className="text-lg leading-relaxed text-[var(--color-text-secondary)]">
          VEER AI is designed to help you organize personal medical records, review source
          documents clearly, and prepare informed questions for licensed healthcare professionals.
        </p>

        <div className="flex flex-col items-center justify-center gap-3 pt-2 sm:flex-row">
          {status === 'authenticated' ? (
            <Link
              to="/dashboard"
              className="inline-flex items-center justify-center rounded-lg bg-[var(--color-brand-primary)] px-6 py-3 text-sm font-semibold text-white hover:bg-[var(--color-brand-hover)]"
            >
              Open account foundation
            </Link>
          ) : (
            <>
              <Link
                to="/register"
                className="inline-flex w-full items-center justify-center rounded-lg bg-[var(--color-brand-primary)] px-6 py-3 text-sm font-semibold text-white hover:bg-[var(--color-brand-hover)] sm:w-auto"
              >
                Create account
              </Link>
              <Link
                to="/login"
                className="inline-flex w-full items-center justify-center rounded-lg border border-[var(--color-border-strong)] bg-white px-6 py-3 text-sm font-semibold text-[var(--color-text-primary)] hover:bg-[var(--color-bg-subtle)] sm:w-auto"
              >
                Sign in
              </Link>
            </>
          )}
        </div>
      </section>

      <section aria-labelledby="foundation-heading" className="grid gap-5 md:grid-cols-3">
        <h2 id="foundation-heading" className="sr-only">
          Phase 1 Foundation Capabilities
        </h2>
        <Card className="space-y-2">
          <h3 className="text-base font-semibold text-[var(--color-text-primary)]">
            Security-first architecture
          </h3>
          <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
            Argon2id password hashing, opaque server-managed HttpOnly sessions with HMAC-digested
            tokens, session-bound CSRF checks, strict headers, and deny-by-default authorization.
          </p>
        </Card>

        <Card className="space-y-2">
          <h3 className="text-base font-semibold text-[var(--color-text-primary)]">
            Consent & audit trail
          </h3>
          <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
            Explicit policy acknowledgements persisted as append-only records alongside
            sanitized security audit logs that exclude passwords, tokens, and clinical data.
          </p>
        </Card>

        <Card className="space-y-2">
          <h3 className="text-base font-semibold text-[var(--color-text-primary)]">
            Clear product boundaries
          </h3>
          <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
            Medical document intelligence and Nebius + NVIDIA model inference are intentionally
            disabled in Phase 1. No synthetic clinical output is generated.
          </p>
        </Card>
      </section>
    </div>
  );
}
