import { cn } from '../../utils/cn';

export interface BrandLogoProps {
  compact?: boolean;
  tone?: 'dark' | 'light';
  className?: string;
}

export function BrandLogo({ compact = false, tone = 'dark', className }: BrandLogoProps) {
  return (
    <span className={cn('inline-flex items-center gap-2.5 select-none', className)}>
      <span
        aria-hidden="true"
        className={cn(
          'inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-[var(--radius-md)] shadow-[var(--shadow-xs)]',
          tone === 'dark'
            ? 'bg-[var(--color-navy-900)] text-white'
            : 'bg-white text-[var(--color-navy-900)]',
        )}
      >
        <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" aria-hidden="true">
          <path
            d="M4.5 6.5L10.6 18.5C11.1 19.5 12.9 19.5 13.4 18.5L19.5 6.5"
            stroke="currentColor"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="12" cy="7.5" r="2" fill="#3b82f6" />
        </svg>
      </span>
      {!compact && (
        <span
          className={cn(
            'text-lg font-bold tracking-tight',
            tone === 'dark' ? 'text-[var(--color-navy-900)]' : 'text-white',
          )}
        >
          VEER <span className={tone === 'dark' ? 'text-[var(--color-blue-600)]' : 'text-[#93c5fd]'}>AI</span>
        </span>
      )}
    </span>
  );
}
