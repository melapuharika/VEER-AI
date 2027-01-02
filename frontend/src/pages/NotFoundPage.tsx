import { ArrowLeft, Compass } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Card } from '../components/ui';
import { useAuth } from '../hooks/useAuth';

export function NotFoundPage() {
  const { status } = useAuth();

  return (
    <div className="mx-auto max-w-md py-12">
      <Card elevated className="space-y-4 text-center">
        <div
          aria-hidden="true"
          className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-[var(--color-navy-100)] text-[var(--color-navy-900)]"
        >
          <Compass className="h-6 w-6" />
        </div>
        <p className="font-mono text-sm font-semibold text-[var(--color-brand-primary)]">404</p>
        <h1 className="text-2xl font-bold text-[var(--color-navy-900)]">Page not found</h1>
        <p className="text-sm leading-relaxed text-[var(--color-text-secondary)]">
          The page you requested does not exist or may have moved.
        </p>
        <div className="flex flex-wrap items-center justify-center gap-2.5 pt-2">
          <Link
            to="/"
            className="inline-flex min-h-10 items-center gap-1.5 rounded-[var(--radius-md)] bg-[var(--color-navy-900)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--color-navy-800)] no-underline"
          >
            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
            Back to home
          </Link>
          {status === 'authenticated' && (
            <Link
              to="/dashboard"
              className="inline-flex min-h-10 items-center rounded-[var(--radius-md)] border border-[var(--color-border-strong)] bg-white px-4 py-2 text-sm font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-bg-subtle)] no-underline"
            >
              Open dashboard
            </Link>
          )}
        </div>
      </Card>
    </div>
  );
}
