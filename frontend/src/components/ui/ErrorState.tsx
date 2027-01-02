import { AlertTriangle, RotateCw } from 'lucide-react';
import { cn } from '../../utils/cn';
import { Button } from './Button';

export interface ErrorStateProps {
  title?: string;
  description: string;
  onRetry?: () => void;
  retryLabel?: string;
  className?: string;
}

export function ErrorState({
  title = 'Unable to load content',
  description,
  onRetry,
  retryLabel = 'Try again',
  className,
}: ErrorStateProps) {
  return (
    <div
      role="alert"
      className={cn(
        'flex flex-col items-center justify-center gap-3 rounded-[var(--radius-xl)] border border-[var(--color-danger-border)] bg-[var(--color-danger-bg)] px-6 py-8 text-center',
        className,
      )}
    >
      <div
        aria-hidden="true"
        className="flex h-11 w-11 items-center justify-center rounded-full bg-white text-[var(--color-danger-solid)] shadow-[var(--shadow-xs)]"
      >
        <AlertTriangle className="h-5 w-5" />
      </div>
      <div className="max-w-md space-y-1">
        <h3 className="text-base font-semibold text-[var(--color-danger-text)]">{title}</h3>
        <p className="text-sm text-[var(--color-danger-text)] opacity-90">{description}</p>
      </div>
      {onRetry && (
        <Button
          variant="outline"
          size="sm"
          leftIcon={<RotateCw className="h-3.5 w-3.5" aria-hidden="true" />}
          onClick={onRetry}
        >
          {retryLabel}
        </Button>
      )}
    </div>
  );
}
