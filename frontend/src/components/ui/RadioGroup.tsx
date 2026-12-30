import { useId } from 'react';
import { cn } from '../../utils/cn';
import { FormError } from './FormError';

export interface RadioOption {
  value: string;
  label: string;
  description?: string;
  disabled?: boolean;
}

export interface RadioGroupProps {
  name: string;
  legend: string;
  options: readonly RadioOption[];
  value: string;
  onChange: (value: string) => void;
  error?: string | null;
  orientation?: 'vertical' | 'horizontal';
  className?: string;
}

export function RadioGroup({
  name,
  legend,
  options,
  value,
  onChange,
  error,
  orientation = 'vertical',
  className,
}: RadioGroupProps) {
  const errorId = useId();
  return (
    <fieldset
      aria-invalid={Boolean(error) || undefined}
      aria-describedby={error ? errorId : undefined}
      className={cn('space-y-2', className)}
    >
      <legend className="text-sm font-medium text-[var(--color-text-primary)]">{legend}</legend>
      <div
        className={cn(
          'flex gap-2.5',
          orientation === 'vertical' ? 'flex-col' : 'flex-row flex-wrap',
        )}
      >
        {options.map((opt) => {
          const selected = opt.value === value;
          return (
            <label
              key={opt.value}
              className={cn(
                'flex cursor-pointer items-start gap-2.5 rounded-[var(--radius-md)] border px-3.5 py-2.5 text-sm transition-colors',
                selected
                  ? 'border-[var(--color-brand-primary)] bg-[var(--color-brand-soft)] text-[var(--color-navy-900)]'
                  : 'border-[var(--color-border)] bg-white text-[var(--color-text-primary)] hover:bg-[var(--color-bg-muted)]',
                opt.disabled && 'opacity-55 cursor-not-allowed',
              )}
            >
              <input
                type="radio"
                name={name}
                value={opt.value}
                checked={selected}
                disabled={opt.disabled}
                onChange={() => onChange(opt.value)}
                className="mt-0.5 h-4 w-4 shrink-0 accent-[var(--color-brand-primary)]"
              />
              <span className="flex flex-col gap-0.5 leading-snug">
                <span className="font-medium">{opt.label}</span>
                {opt.description && (
                  <span className="text-xs text-[var(--color-text-secondary)]">
                    {opt.description}
                  </span>
                )}
              </span>
            </label>
          );
        })}
      </div>
      <FormError id={errorId} message={error} />
    </fieldset>
  );
}
