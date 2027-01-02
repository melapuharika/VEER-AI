import type { ReactNode } from 'react';
import { NavLink } from 'react-router-dom';
import { cn } from '../../utils/cn';
import { Tooltip } from './Tooltip';

export interface NavMenuItem {
  to: string;
  label: string;
  icon?: ReactNode;
  badge?: string;
  end?: boolean;
}

export interface AccessibleNavigationMenuProps {
  ariaLabel: string;
  items: readonly NavMenuItem[];
  orientation?: 'vertical' | 'horizontal';
  collapsed?: boolean;
  onNavigate?: () => void;
  className?: string;
}

export function AccessibleNavigationMenu({
  ariaLabel,
  items,
  orientation = 'vertical',
  collapsed = false,
  onNavigate,
  className,
}: AccessibleNavigationMenuProps) {
  return (
    <nav aria-label={ariaLabel} className={className}>
      <ul
        className={cn(
          'flex list-none gap-1 p-0 m-0',
          orientation === 'vertical' ? 'flex-col' : 'flex-row items-center',
        )}
      >
        {items.map((item) => {
          const link = (
            <NavLink
              to={item.to}
              end={item.end}
              onClick={onNavigate}
              className={({ isActive }) =>
                cn(
                  'group flex min-h-10 items-center rounded-[var(--radius-md)] text-sm font-medium transition-colors duration-[var(--duration-fast)] no-underline',
                  collapsed ? 'justify-center px-2.5' : 'justify-between gap-2.5 px-3',
                  isActive
                    ? 'bg-[var(--color-blue-50)] text-[var(--color-blue-700)]'
                    : 'text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-subtle)] hover:text-[var(--color-text-primary)]',
                )
              }
            >
              <span className="flex min-w-0 items-center gap-2.5">
                {item.icon && (
                  <span aria-hidden="true" className="shrink-0">
                    {item.icon}
                  </span>
                )}
                {!collapsed && <span className="truncate">{item.label}</span>}
                {collapsed && <span className="sr-only">{item.label}</span>}
              </span>
              {!collapsed && item.badge && (
                <span className="shrink-0 rounded-full bg-[var(--color-bg-subtle)] px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide text-[var(--color-text-muted)]">
                  <span className="sr-only"> (</span>
                  {item.badge}
                  <span className="sr-only">)</span>
                </span>
              )}
            </NavLink>
          );

          return (
            <li key={item.to}>
              {collapsed ? (
                <Tooltip content={item.label} placement="bottom" className="w-full justify-center">
                  {link}
                </Tooltip>
              ) : (
                link
              )}
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
