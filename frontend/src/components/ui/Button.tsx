import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { cn } from '../../utils/cn';
import { Spinner } from './Spinner';

export type ButtonVariant = 'primary' | 'secondary' | 'navy' | 'outline' | 'ghost' | 'danger';
export type ButtonSize = 'sm' | 'md' | 'lg';

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  fullWidth?: boolean;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
  children: ReactNode;
}

const variantClasses: Record<ButtonVariant, string> = {
  primary:
    'bg-[var(--color-brand-primary)] text-white border border-transparent hover:bg-[var(--color-brand-primary-hover)] shadow-[var(--shadow-xs)]',
  navy:
    'bg-[var(--color-brand-secondary)] text-white border border-transparent hover:bg-[var(--color-brand-secondary-hover)] shadow-[var(--shadow-xs)]',
  secondary:
    'bg-[var(--color-bg-subtle)] text-[var(--color-text-primary)] border border-transparent hover:bg-[var(--color-neutral-200)]',
  outline:
    'bg-white text-[var(--color-text-primary)] border border-[var(--color-border-strong)] hover:bg-[var(--color-bg-subtle)] shadow-[var(--shadow-xs)]',
  ghost:
    'bg-transparent text-[var(--color-text-secondary)] border border-transparent hover:bg-[var(--color-bg-subtle)] hover:text-[var(--color-text-primary)]',
  danger:
    'bg-[var(--color-danger-solid)] text-white border border-transparent hover:bg-[var(--color-danger-hover)] shadow-[var(--shadow-xs)]',
};

const sizeClasses: Record<ButtonSize, string> = {
  sm: 'min-h-9 px-3 py-1.5 text-sm rounded-[var(--radius-md)]',
  md: 'min-h-10 px-4 py-2 text-sm rounded-[var(--radius-md)]',
  lg: 'min-h-11 px-5 py-2.5 text-sm font-semibold rounded-[var(--radius-lg)]',
};

export function Button({
  variant = 'primary',
  size = 'md',
  loading = false,
  fullWidth = false,
  leftIcon,
  rightIcon,
  disabled,
  className,
  type = 'button',
  children,
  ...props
}: ButtonProps) {
  const isDisabled = Boolean(disabled) || loading;
  return (
    <button
      type={type}
      disabled={isDisabled}
      aria-busy={loading || undefined}
      className={cn(
        'inline-flex items-center justify-center gap-2 font-medium transition-colors duration-[var(--duration-fast)] cursor-pointer disabled:opacity-55 disabled:cursor-not-allowed whitespace-nowrap',
        variantClasses[variant],
        sizeClasses[size],
        fullWidth && 'w-full',
        className,
      )}
      {...props}
    >
      {loading ? <Spinner size="sm" label="Submitting" /> : leftIcon}
      <span>{children}</span>
      {!loading && rightIcon}
    </button>
  );
}
