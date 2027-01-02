import {
  ChevronDown,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquare,
  PanelLeftClose,
  PanelLeftOpen,
  Settings,
  ShieldCheck,
  User,
  X,
} from 'lucide-react';
import { useEffect, useState, type ReactNode } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { BrandLogo } from '../components/brand/BrandLogo';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import {
  AccessibleNavigationMenu,
  Avatar,
  Badge,
  ConfirmationDialog,
  Dropdown,
  IconButton,
  useToast,
  type NavMenuItem,
} from '../components/ui';
import { useAuth } from '../hooks/useAuth';
import { cn } from '../utils/cn';

const PRIMARY_NAV_ITEMS: readonly NavMenuItem[] = [
  {
    to: '/dashboard',
    label: 'Dashboard',
    icon: <LayoutDashboard className="h-4 w-4" />,
    end: true,
  },
  {
    to: '/documents',
    label: 'Documents',
    icon: <FileText className="h-4 w-4" />,
    badge: 'Soon',
  },
  {
    to: '/assistant',
    label: 'AI Assistant',
    icon: <MessageSquare className="h-4 w-4" />,
    badge: 'Preview',
  },
];

const ACCOUNT_NAV_ITEMS: readonly NavMenuItem[] = [
  {
    to: '/profile',
    label: 'Profile',
    icon: <User className="h-4 w-4" />,
  },
  {
    to: '/privacy-consents',
    label: 'Privacy & Consents',
    icon: <ShieldCheck className="h-4 w-4" />,
  },
  {
    to: '/settings',
    label: 'Settings',
    icon: <Settings className="h-4 w-4" />,
  },
];

const SIDEBAR_PREF_KEY = 'veer_ui_sidebar_collapsed';

function readSidebarPreference(): boolean {
  try {
    return window.localStorage.getItem(SIDEBAR_PREF_KEY) === '1';
  } catch {
    return false;
  }
}

export function WorkspaceLayout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const { showToast } = useToast();
  const navigate = useNavigate();

  const [collapsed, setCollapsed] = useState<boolean>(readSidebarPreference);
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [confirmSignOut, setConfirmSignOut] = useState(false);
  const [signingOut, setSigningOut] = useState(false);

  const toggleCollapsed = () => {
    setCollapsed((prev) => {
      const next = !prev;
      try {
        window.localStorage.setItem(SIDEBAR_PREF_KEY, next ? '1' : '0');
      } catch {
        // Ignore storage errors (e.g. private browsing restrictions).
      }
      return next;
    });
  };

  useEffect(() => {
    if (!drawerOpen) return;
    const prevOverflow = document.body.style.overflow;
    document.body.style.overflow = 'hidden';
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setDrawerOpen(false);
    };
    document.addEventListener('keydown', onKey);
    return () => {
      document.body.style.overflow = prevOverflow;
      document.removeEventListener('keydown', onKey);
    };
  }, [drawerOpen]);

  const handleConfirmLogout = async () => {
    setSigningOut(true);
    try {
      await logout();
      setConfirmSignOut(false);
      showToast({
        title: 'Signed out',
        description: 'Your session has been revoked safely.',
        variant: 'info',
      });
      navigate('/', { replace: true });
    } catch {
      showToast({
        title: 'Sign-out issue',
        description: 'Local session state was cleared. Please refresh if needed.',
        variant: 'warning',
      });
      setConfirmSignOut(false);
      navigate('/', { replace: true });
    } finally {
      setSigningOut(false);
    }
  };

  const displayName = user?.profile?.display_name ?? user?.email ?? 'Account';

  return (
    <div className="flex min-h-screen flex-col bg-[var(--color-bg-canvas)]">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>
      <DisclaimerBanner />

      <div className="flex flex-1 min-w-0">
        {/* Desktop Sidebar */}
        <aside
          aria-label="Workspace sidebar"
          className={cn(
            'hidden shrink-0 flex-col border-r border-[var(--color-border)] bg-white transition-[width] duration-[var(--duration-base)] lg:flex',
            collapsed ? 'w-[var(--sidebar-width-collapsed)]' : 'w-[var(--sidebar-width)]',
          )}
        >
          <div
            className={cn(
              'flex h-[var(--topbar-height)] items-center border-b border-[var(--color-border)] px-4',
              collapsed ? 'justify-center' : 'justify-between',
            )}
          >
            <Link
              to="/dashboard"
              aria-label={collapsed ? 'VEER AI Dashboard' : undefined}
              className="inline-flex items-center no-underline"
            >
              <BrandLogo compact={collapsed} />
            </Link>
            {!collapsed && <Badge variant="blue">Phase 4</Badge>}
          </div>

          <div className="flex flex-1 flex-col gap-6 overflow-y-auto p-3">
            <div className="space-y-1.5">
              {!collapsed && (
                <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-[var(--color-text-muted)]">
                  Workspace
                </p>
              )}
              <AccessibleNavigationMenu
                ariaLabel="Workspace navigation"
                items={PRIMARY_NAV_ITEMS}
                collapsed={collapsed}
              />
            </div>

            <div className="space-y-1.5">
              {!collapsed && (
                <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-[var(--color-text-muted)]">
                  Account
                </p>
              )}
              <AccessibleNavigationMenu
                ariaLabel="Account navigation"
                items={ACCOUNT_NAV_ITEMS}
                collapsed={collapsed}
              />
            </div>
          </div>

          <div className="border-t border-[var(--color-border)] p-3">
            <button
              type="button"
              onClick={toggleCollapsed}
              aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              className={cn(
                'flex min-h-9 w-full items-center gap-2 rounded-[var(--radius-md)] px-3 py-1.5 text-xs font-medium text-[var(--color-text-secondary)] hover:bg-[var(--color-bg-subtle)] hover:text-[var(--color-text-primary)] cursor-pointer',
                collapsed && 'justify-center px-0',
              )}
            >
              {collapsed ? (
                <PanelLeftOpen className="h-4 w-4" aria-hidden="true" />
              ) : (
                <>
                  <PanelLeftClose className="h-4 w-4" aria-hidden="true" />
                  <span>Collapse sidebar</span>
                </>
              )}
            </button>
          </div>
        </aside>

        {/* Mobile Drawer */}
        {drawerOpen && (
          <div className="fixed inset-0 z-[var(--z-drawer)] lg:hidden" role="presentation">
            <div
              aria-hidden="true"
              className="fixed inset-0 bg-[rgb(6_18_36/0.5)]"
              onClick={() => setDrawerOpen(false)}
            />
            <aside
              role="dialog"
              aria-modal="true"
              aria-label="Mobile workspace navigation"
              className="relative z-10 flex h-full w-72 max-w-[85vw] flex-col bg-white shadow-[var(--shadow-lg)] animate-fade-in"
            >
              <div className="flex h-[var(--topbar-height)] items-center justify-between border-b border-[var(--color-border)] px-4">
                <Link
                  to="/dashboard"
                  onClick={() => setDrawerOpen(false)}
                  className="inline-flex no-underline"
                >
                  <BrandLogo />
                </Link>
                <IconButton
                  label="Close workspace menu"
                  size="sm"
                  onClick={() => setDrawerOpen(false)}
                  icon={<X className="h-5 w-5" aria-hidden="true" />}
                />
              </div>
              <div className="flex flex-1 flex-col gap-6 overflow-y-auto p-3">
                <div className="space-y-1.5">
                  <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-[var(--color-text-muted)]">
                    Workspace
                  </p>
                  <AccessibleNavigationMenu
                    ariaLabel="Mobile workspace navigation links"
                    items={PRIMARY_NAV_ITEMS}
                    onNavigate={() => setDrawerOpen(false)}
                  />
                </div>
                <div className="space-y-1.5">
                  <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-[var(--color-text-muted)]">
                    Account
                  </p>
                  <AccessibleNavigationMenu
                    ariaLabel="Mobile account navigation links"
                    items={ACCOUNT_NAV_ITEMS}
                    onNavigate={() => setDrawerOpen(false)}
                  />
                </div>
              </div>
              <div className="border-t border-[var(--color-border)] p-3">
                <button
                  type="button"
                  onClick={() => {
                    setDrawerOpen(false);
                    setConfirmSignOut(true);
                  }}
                  className="flex min-h-10 w-full items-center gap-2.5 rounded-[var(--radius-md)] px-3 py-2 text-sm font-medium text-[var(--color-danger-text)] hover:bg-[var(--color-danger-bg)] cursor-pointer"
                >
                  <LogOut className="h-4 w-4" aria-hidden="true" />
                  <span>Sign out</span>
                </button>
              </div>
            </aside>
          </div>
        )}

        {/* Main Content Area */}
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-[var(--z-sticky)] flex h-[var(--topbar-height)] items-center justify-between gap-3 border-b border-[var(--color-border)] bg-white px-4 sm:px-6">
            <div className="flex min-w-0 items-center gap-3">
              <IconButton
                label="Open workspace menu"
                className="lg:hidden"
                aria-expanded={drawerOpen}
                onClick={() => setDrawerOpen(true)}
                icon={<Menu className="h-5 w-5" aria-hidden="true" />}
              />
              <Link
                to="/dashboard"
                aria-label="VEER AI Dashboard"
                className="inline-flex lg:hidden no-underline"
              >
                <BrandLogo compact />
              </Link>
              <Link
                to="/"
                className="hidden text-xs font-medium text-[var(--color-text-muted)] hover:text-[var(--color-brand-primary)] hover:underline sm:inline"
              >
                Public site
              </Link>
            </div>

            <div className="flex items-center gap-3">
              <Badge variant="neutral" className="hidden sm:inline-flex">
                Foundation Mode
              </Badge>
              <Dropdown
                align="right"
                trigger={
                  <span className="inline-flex items-center gap-2.5 rounded-[var(--radius-md)] border border-[var(--color-border)] bg-white px-2.5 py-1.5 hover:bg-[var(--color-bg-subtle)]">
                    <Avatar name={displayName} email={user?.email} size="sm" />
                    <span className="hidden max-w-36 truncate text-left sm:block">
                      <span className="block truncate text-xs font-semibold text-[var(--color-text-primary)]">
                        {displayName}
                      </span>
                      <span className="block truncate text-[11px] text-[var(--color-text-muted)]">
                        {user?.email}
                      </span>
                    </span>
                    <span className="sr-only">Account menu</span>
                    <ChevronDown
                      className="h-4 w-4 text-[var(--color-text-muted)]"
                      aria-hidden="true"
                    />
                  </span>
                }
                items={[
                  {
                    id: 'profile',
                    label: 'Profile',
                    icon: <User className="h-4 w-4" aria-hidden="true" />,
                    onSelect: () => navigate('/profile'),
                  },
                  {
                    id: 'privacy',
                    label: 'Privacy & Consents',
                    icon: <ShieldCheck className="h-4 w-4" aria-hidden="true" />,
                    onSelect: () => navigate('/privacy-consents'),
                  },
                  {
                    id: 'settings',
                    label: 'Settings',
                    icon: <Settings className="h-4 w-4" aria-hidden="true" />,
                    onSelect: () => navigate('/settings'),
                  },
                  {
                    id: 'sign-out',
                    label: 'Sign out',
                    icon: <LogOut className="h-4 w-4" aria-hidden="true" />,
                    danger: true,
                    onSelect: () => setConfirmSignOut(true),
                  },
                ]}
              />
            </div>
          </header>

          <main
            id="main-content"
            className="mx-auto w-full max-w-[var(--container-xl)] flex-1 px-4 py-6 sm:px-6 sm:py-8"
          >
            {children}
          </main>

          <footer className="border-t border-[var(--color-border)] bg-white px-4 py-4 text-xs text-[var(--color-text-muted)] sm:px-6">
            <div className="mx-auto flex max-w-[var(--container-xl)] flex-col items-center justify-between gap-2 sm:flex-row">
              <p>VEER AI · Secure Account &amp; Document Workspace (Phase 4)</p>
              <div className="flex items-center gap-4">
                <Link to="/privacy" className="hover:text-[var(--color-brand-primary)] hover:underline">
                  Privacy
                </Link>
                <Link to="/terms" className="hover:text-[var(--color-brand-primary)] hover:underline">
                  Terms
                </Link>
                <Link to="/security" className="hover:text-[var(--color-brand-primary)] hover:underline">
                  Security
                </Link>
              </div>
            </div>
          </footer>
        </div>
      </div>

      <ConfirmationDialog
        open={confirmSignOut}
        onClose={() => setConfirmSignOut(false)}
        onConfirm={() => void handleConfirmLogout()}
        title="Sign out of VEER AI?"
        description="Your active server-side session will be revoked immediately and cookies cleared from this browser."
        confirmLabel="Sign out"
        cancelLabel="Stay signed in"
        variant="danger"
        loading={signingOut}
      />
    </div>
  );
}
