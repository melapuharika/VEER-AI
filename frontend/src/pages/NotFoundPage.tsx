import { Link } from 'react-router-dom';
import { Card } from '../components/Card';

export function NotFoundPage() {
  return (
    <div className="mx-auto max-w-md pt-8">
      <Card className="space-y-4 text-center">
        <p className="text-sm font-semibold text-[var(--color-brand-primary)]">404</p>
        <h1 className="text-2xl font-bold text-[var(--color-text-primary)]">Page not found</h1>
        <p className="text-sm text-[var(--color-text-secondary)]">
          The page you requested does not exist or may have moved.
        </p>
        <div className="pt-2">
          <Link
            to="/"
            className="inline-flex items-center justify-center rounded-lg bg-[var(--color-brand-primary)] px-4 py-2 text-sm font-medium text-white hover:bg-[var(--color-brand-hover)]"
          >
            Back to home
          </Link>
        </div>
      </Card>
    </div>
  );
}
