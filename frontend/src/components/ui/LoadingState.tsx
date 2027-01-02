import { cn } from '../../utils/cn';
import { Spinner } from './Spinner';

export interface LoadingStateProps {
  message?: string;
  fullHeight?: boolean;
  className?: string;
}

export function LoadingState({
  message = 'Loading...',
  fullHeight = false,
  className,
}: LoadingStateProps) {
  return (
    <div
      role="status"
      aria-live="polite"
      className={cn(
        'flex flex-col items-center justify-center gap-3 text-sm text-[var(--color-text-secondary)]',
        fullHeight ? 'min-h-[60vh]' : 'py-10',
        className,
      )}
    >
      <Spinner size="lg" label={message} className="text-[var(--color-brand-primary)]" />
      <span>{message}</span>
    </div>
  );
}
