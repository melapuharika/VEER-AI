import type { ReactNode } from 'react';
import { cn } from '../../utils/cn';
import { FormError } from './FormError';

export interface FormFieldProps {
  htmlFor: string;
  label: string;
  required?: boolean;
  hint?: string;
  hintId?: string;
  error?: string | null;
  errorId?: string;
  className?: string;
  children: ReactNode;
}

export function FormField({
  htmlFor,
  label,
  required = false,
  hint,
  hintId,
  error,
  errorId,
  className,
  children,
}: FormFieldProps) {
  return (
    <div className={cn('flex flex-col gap-1.5', className)}>
      <label
        htmlFor={htmlFor}
        className="text-sm font-medium text-[var(--color-text-primary)]"
      >
        {label}
        {required && (
          <span className="ml-1 text-[var(--color-danger-solid)]" aria-hidden="true">
            *
          </span>
        )}
      </label>
      {children}
      {hint && !error && (
        <p id={hintId} className="text-xs text-[var(--color-text-muted)]">
          {hint}
        </p>
      )}
      <FormError id={errorId} message={error} />
    </div>
  );
}
