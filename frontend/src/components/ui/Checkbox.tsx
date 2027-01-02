import { forwardRef, useId, type InputHTMLAttributes, type ReactNode } from 'react';
import { cn } from '../../utils/cn';
import { FormError } from './FormError';

export interface CheckboxProps extends Omit<InputHTMLAttributes<HTMLInputElement>, 'type'> {
  label: ReactNode;
  description?: string;
  error?: string | null;
}

export const Checkbox = forwardRef<HTMLInputElement, CheckboxProps>(function Checkbox(
  { label, description, error, id, className, ...props },
  ref,
) {
  const generatedId = useId();
  const checkboxId = id ?? generatedId;
  const descriptionId = `${checkboxId}-desc`;
  const errorId = `${checkboxId}-error`;
  const describedBy = [description ? descriptionId : null, error ? errorId : null]
    .filter(Boolean)
    .join(' ');

  return (
    <div className={cn('space-y-1', className)}>
      <label
        htmlFor={checkboxId}
        className="flex min-h-6 cursor-pointer items-start gap-2.5 text-sm text-[var(--color-text-primary)]"
      >
        <input
          ref={ref}
          id={checkboxId}
          type="checkbox"
          aria-invalid={Boolean(error) || undefined}
          aria-describedby={describedBy || undefined}
          className="mt-0.5 h-4 w-4 shrink-0 rounded border-[var(--color-border-strong)] accent-[var(--color-brand-primary)] cursor-pointer disabled:cursor-not-allowed"
          {...props}
        />
        <span className="flex flex-col gap-0.5 leading-snug">
          <span>{label}</span>
          {description && (
            <span id={descriptionId} className="text-xs text-[var(--color-text-muted)]">
              {description}
            </span>
          )}
        </span>
      </label>
      <FormError id={errorId} message={error} />
    </div>
  );
});
