import type { ButtonHTMLAttributes, ReactNode } from 'react';
import { cn } from '../../utils/cn';
import { Spinner } from './Spinner';

export type IconButtonVariant = 'ghost' | 'outline' | 'secondary' | 'primary' | 'danger';
export type IconButtonSize = 'sm' | 'md' | 'lg';

export interface IconButtonProps
  extends Omit<ButtonHTMLAttributes<HTMLButtonElement>, 'aria-label' | 'children'> {
  label: string;
  variant?: IconButtonVariant;
  size?: IconButtonSize;
  loading?: boolean;
  icon: ReactNode;
}

const variantClasses: Record<IconButtonVariant, string> = {
  ghost:
    'bg-transparent text-[var(--color-text-secondary)] border border-transparent hover:bg-[var(--color-bg-subtle)] hover:text-[var(--color-text-primary)]',
  outline:
    'bg-white text-[var(--color-text-primary)] border border-[var(--color-border-strong)] hover:bg-[var(--color-bg-subtle)]',
  secondary:
    'bg-[var(--color-bg-subtle)] text-[var(--color-text-primary)] border border-transparent hover:bg-[var(--color-neutral-200)]',
  primary:
    'bg-[var(--color-brand-primary)] text-white border border-transparent hover:bg-[var(--color-brand-primary-hover)]',
  danger:
    'bg-transparent text-[var(--color-danger-text)] border border-transparent hover:bg-[var(--color-danger-bg)]',
};

const sizeClasses: Record<IconButtonSize, string> = {
  sm: 'h-8 w-8 rounded-[var(--radius-md)]',
  md: 'h-10 w-10 rounded-[var(--radius-md)]',
  lg: 'h-11 w-11 rounded-[var(--radius-lg)]',
};

export function IconButton({
  label,
  variant = 'ghost',
  size = 'md',
  loading = false,
  icon,
  disabled,
  type = 'button',
  className,
  ...props
}: IconButtonProps) {
  return (
    <button
      type={type}
      aria-label={label}
      title={label}
      disabled={Boolean(disabled) || loading}
      aria-busy={loading || undefined}
      className={cn(
        'inline-flex shrink-0 items-center justify-center transition-colors duration-[var(--duration-fast)] cursor-pointer disabled:opacity-55 disabled:cursor-not-allowed',
        variantClasses[variant],
        sizeClasses[size],
        className,
      )}
      {...props}
    >
      {loading ? <Spinner size="sm" label={label} /> : icon}
    </button>
  );
}
