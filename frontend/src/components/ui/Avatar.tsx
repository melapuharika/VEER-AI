import { cn } from '../../utils/cn';
import { getInitials } from '../../utils/date';

export interface AvatarProps {
  name?: string | null;
  email?: string | null;
  size?: 'sm' | 'md' | 'lg';
  className?: string;
}

const sizeClasses = {
  sm: 'h-8 w-8 text-xs',
  md: 'h-10 w-10 text-sm',
  lg: 'h-14 w-14 text-lg',
};

export function Avatar({ name, email, size = 'md', className }: AvatarProps) {
  const initials = getInitials(name, email);
  const label = name?.trim() || email?.trim() || 'User';

  return (
    <span
      role="img"
      aria-label={`Avatar for ${label}`}
      className={cn(
        'inline-flex shrink-0 items-center justify-center rounded-full bg-[var(--color-navy-900)] font-semibold text-white select-none',
        sizeClasses[size],
        className,
      )}
    >
      {initials}
    </span>
  );
}
