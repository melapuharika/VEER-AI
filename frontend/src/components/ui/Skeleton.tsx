import { cn } from '../../utils/cn';

export interface SkeletonProps {
  className?: string;
  label?: string;
}

export function Skeleton({ className, label }: SkeletonProps) {
  return (
    <div
      aria-hidden={label ? undefined : true}
      role={label ? 'status' : undefined}
      aria-label={label}
      className={cn(
        'animate-pulse rounded-[var(--radius-md)] bg-[var(--color-neutral-200)]',
        className,
      )}
    />
  );
}
