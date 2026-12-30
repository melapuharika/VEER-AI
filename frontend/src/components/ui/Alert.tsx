import { AlertCircle, AlertTriangle, CheckCircle2, Info } from 'lucide-react';
import type { ReactNode } from 'react';
import { cn } from '../../utils/cn';

type AlertVariant = 'info' | 'success' | 'warning' | 'error';

const variantStyles: Record<AlertVariant, string> = {
  info: 'bg-[var(--color-info-bg)] border-[var(--color-info-border)] text-[var(--color-info-text)]',
  success:
    'bg-[var(--color-success-bg)] border-[var(--color-success-border)] text-[var(--color-success-text)]',
  warning:
    'bg-[var(--color-warning-bg)] border-[var(--color-warning-border)] text-[var(--color-warning-text)]',
  error:
    'bg-[var(--color-danger-bg)] border-[var(--color-danger-border)] text-[var(--color-danger-text)]',
};

function AlertIcon({ variant }: { variant: AlertVariant }) {
  const cls = 'mt-0.5 h-4 w-4 shrink-0';
  if (variant === 'success') return <CheckCircle2 className={cls} aria-hidden="true" />;
  if (variant === 'warning') return <AlertTriangle className={cls} aria-hidden="true" />;
  if (variant === 'error') return <AlertCircle className={cls} aria-hidden="true" />;
  return <Info className={cls} aria-hidden="true" />;
}

export interface AlertProps {
  variant?: AlertVariant;
  title?: string;
  children: ReactNode;
  className?: string;
}

export function Alert({ variant = 'info', title, children, className }: AlertProps) {
  const role = variant === 'error' || variant === 'warning' ? 'alert' : 'status';
  return (
    <div
      role={role}
      className={cn(
        'flex items-start gap-3 rounded-[var(--radius-lg)] border px-4 py-3 text-sm leading-relaxed',
        variantStyles[variant],
        className,
      )}
    >
      <AlertIcon variant={variant} />
      <div className="min-w-0 flex-1">
        {title && <p className="font-semibold mb-0.5">{title}</p>}
        <div>{children}</div>
      </div>
    </div>
  );
}
