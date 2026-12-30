import type { ReactNode } from 'react';
import { cn } from '../utils/cn';

export interface CardProps {
  children: ReactNode;
  className?: string;
}

export function Card({ children, className }: CardProps) {
  return (
    <div
      className={cn(
        'rounded-xl border border-[var(--color-border)] bg-[var(--color-bg-surface)] p-6 shadow-[var(--shadow-card)]',
        className,
      )}
    >
      {children}
    </div>
  );
}
