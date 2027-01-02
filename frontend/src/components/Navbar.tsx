import { Menu, X } from 'lucide-react';
import { useEffect, useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { cn } from '../utils/cn';
import { BrandLogo } from './brand/BrandLogo';
import { Badge } from './ui/Badge';
import { Button } from './ui/Button';
import { IconButton } from './ui/IconButton';

const PUBLIC_NAV_LINKS = [
  { to: '/about', label: 'About' },
  { to: '/security', label: 'Security & Privacy' },
  { to: '/#faq', label: 'FAQ', isHash: true },
  { to: '/contact', label: 'Contact' },
] as const;

export function Navbar() {
  const { user, status, logout } = useAuth();
  const navigate = useNavigate();
  const [signingOut, setSigningOut] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    if (!mobileOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setMobileOpen(false);
    };
    document.addEventListener('keydown', onKey);
    return () => document.removeEventListener('keydown', onKey);
  }, [mobileOpen]);

  const handleSignOut = async () => {
    setSigningOut(true);
    try {
      await logout();
      setMobileOpen(false);
      navigate('/', { replace: true });
    } finally {
      setSigningOut(false);
    }
  };

  return (
    <header className="sticky top-0 z-[var(--z-sticky)] border-b border-[var(--color-border)] bg-white/95 backdrop-blur-sm">
      <nav
        aria-label="Primary navigation"
        className="mx-auto flex h-[var(--topbar-height)] max-w-[var(--container-xl)] items-center justify-between gap-4 px-4 sm:px-6"
      >
        <div className="flex items-center gap-3">
          <Link to="/" className="inline-flex items-center no-underline" onClick={() => setMobileOpen(false)}>
            <BrandLogo />
          </Link>
          <Badge variant="navy" className="hidden sm:inline-flex">
            Phase 2
          </Badge>
        </div>

        <ul className="hidden list-none items-center gap-1 p-0 m-0 md:flex">
          {PUBLIC_NAV_LINKS.map((item) => (
            <li key={item.to}>
              {'isHash' in item && item.isHash ? (
                <a
                  href={item.to}
                  className="inline-flex min-h-9 items-center rounded-[var(--radius-md)] px-3 py-1.5 text-sm font-medium text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-subtle)] hover:text-[var(--color-text-primary)] no-underline"
                >
                  {item.label}
                </a>
              ) : (
                <NavLink
                  to={item.to}
                  className={({ isActive }) =>
                    cn(
                      'inline-flex min-h-9 items-center rounded-[var(--radius-md)] px-3 py-1.5 text-sm font-medium no-underline transition-colors',
                      isActive
                        ? 'bg-[var(--color-blue-50)] text-[var(--color-blue-700)]'
                        : 'text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-subtle)] hover:text-[var(--color-text-primary)]',
                    )
                  }
                >
                  {item.label}
                </NavLink>
              )}
            </li>
          ))}
        </ul>

        <div className="hidden items-center gap-2.5 md:flex">
          {status === 'authenticated' && user ? (
            <>
              <Link
                to="/dashboard"
                className="inline-flex min-h-9 items-center rounded-[var(--radius-md)] bg-[var(--color-blue-50)] px-3.5 py-1.5 text-sm font-medium text-[var(--color-blue-700)] hover:bg-[var(--color-blue-100)] no-underline"
              >
                Dashboard
              </Link>
              <Button variant="outline" size="sm" loading={signingOut} onClick={handleSignOut}>
                Sign out
              </Button>
            </>
          ) : (
            <>
              <Link
                to="/login"
                className="inline-flex min-h-9 items-center rounded-[var(--radius-md)] px-3.5 py-1.5 text-sm font-medium text-[var(--color-text-primary)] hover:bg-[var(--color-bg-subtle)] no-underline"
              >
                Sign in
              </Link>
              <Link
                to="/register"
                className="inline-flex min-h-9 items-center justify-center rounded-[var(--radius-md)] bg-[var(--color-navy-900)] px-4 py-1.5 text-sm font-semibold text-white hover:bg-[var(--color-navy-800)] no-underline shadow-[var(--shadow-xs)]"
              >
                Get started
              </Link>
            </>
          )}
        </div>

        <IconButton
          label={mobileOpen ? 'Close navigation menu' : 'Open navigation menu'}
          className="md:hidden"
          aria-expanded={mobileOpen}
          onClick={() => setMobileOpen((prev) => !prev)}
          icon={
            mobileOpen ? (
              <X className="h-5 w-5" aria-hidden="true" />
            ) : (
              <Menu className="h-5 w-5" aria-hidden="true" />
            )
          }
        />
      </nav>

      {mobileOpen && (
        <div className="border-t border-[var(--color-border)] bg-white px-4 py-4 shadow-[var(--shadow-md)] md:hidden animate-fade-in">
          <div className="flex flex-col gap-1">
            {PUBLIC_NAV_LINKS.map((item) =>
              'isHash' in item && item.isHash ? (
                <a
                  key={item.to}
                  href={item.to}
                  onClick={() => setMobileOpen(false)}
                  className="rounded-[var(--radius-md)] px-3 py-2.5 text-sm font-medium text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-subtle)] hover:text-[var(--color-text-primary)] no-underline"
                >
                  {item.label}
                </a>
              ) : (
                <NavLink
                  key={item.to}
                  to={item.to}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      'rounded-[var(--radius-md)] px-3 py-2.5 text-sm font-medium no-underline',
                      isActive
                        ? 'bg-[var(--color-blue-50)] text-[var(--color-blue-700)]'
                        : 'text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-subtle)]',
                    )
                  }
                >
                  {item.label}
                </NavLink>
              ),
            )}
          </div>

          <div className="mt-4 flex flex-col gap-2 border-t border-[var(--color-border)] pt-4">
            {status === 'authenticated' && user ? (
              <>
                <Link
                  to="/dashboard"
                  onClick={() => setMobileOpen(false)}
                  className="inline-flex min-h-10 items-center justify-center rounded-[var(--radius-md)] bg-[var(--color-brand-primary)] px-4 text-sm font-medium text-white no-underline"
                >
                  Open Dashboard
                </Link>
                <Button variant="outline" fullWidth loading={signingOut} onClick={handleSignOut}>
                  Sign out
                </Button>
              </>
            ) : (
              <>
                <Link
                  to="/login"
                  onClick={() => setMobileOpen(false)}
                  className="inline-flex min-h-10 items-center justify-center rounded-[var(--radius-md)] border border-[var(--color-border-strong)] px-4 text-sm font-medium text-[var(--color-text-primary)] no-underline"
                >
                  Sign in
                </Link>
                <Link
                  to="/register"
                  onClick={() => setMobileOpen(false)}
                  className="inline-flex min-h-10 items-center justify-center rounded-[var(--radius-md)] bg-[var(--color-navy-900)] px-4 text-sm font-semibold text-white no-underline"
                >
                  Get started
                </Link>
              </>
            )}
          </div>
        </div>
      )}
    </header>
  );
}
