import { Lock, ShieldCheck, UserCheck } from 'lucide-react';
import type { ReactNode } from 'react';
import { Link } from 'react-router-dom';
import { BrandLogo } from '../components/brand/BrandLogo';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { APP_TAGLINE } from '../utils/constants';

export function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col bg-[var(--color-bg-canvas)]">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>
      <DisclaimerBanner />

      <div className="grid flex-1 lg:grid-cols-2">
        <aside className="navy-surface hidden flex-col justify-between p-10 text-white lg:flex xl:p-14">
          <Link to="/" className="inline-flex w-fit no-underline">
            <BrandLogo tone="light" />
          </Link>

          <div className="max-w-md space-y-6">
            <h2 className="text-3xl font-bold tracking-tight leading-tight text-white">
              {APP_TAGLINE}
            </h2>
            <p className="text-sm leading-relaxed text-[#cbd5e1]">
              Built with security-first engineering practices so you can manage your account
              preferences and consent records transparently while future document intelligence
              capabilities are developed responsibly.
            </p>
            <ul className="space-y-4 list-none p-0 m-0 text-sm text-[#e2e8f0]">
              <li className="flex items-start gap-3">
                <Lock className="mt-0.5 h-5 w-5 shrink-0 text-[#93c5fd]" aria-hidden="true" />
                <span>Argon2id password hashing and HttpOnly server-managed sessions.</span>
              </li>
              <li className="flex items-start gap-3">
                <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-[#93c5fd]" aria-hidden="true" />
                <span>Session-bound CSRF verification and strict security headers.</span>
              </li>
              <li className="flex items-start gap-3">
                <UserCheck className="mt-0.5 h-5 w-5 shrink-0 text-[#93c5fd]" aria-hidden="true" />
                <span>Zero medical records stored in Phase 1 or Phase 2.</span>
              </li>
            </ul>
          </div>

          <p className="text-xs text-[#94a3b8]">
            © {new Date().getFullYear()} VEER AI · Informational platform, not diagnostic advice.
          </p>
        </aside>

        <div className="flex flex-col">
          <header className="flex items-center justify-between border-b border-[var(--color-border)] bg-white px-4 py-3.5 sm:px-6 lg:border-b-0 lg:bg-transparent">
            <Link to="/" className="inline-flex lg:hidden no-underline">
              <BrandLogo />
            </Link>
            <Link
              to="/"
              className="ml-auto text-sm font-medium text-[var(--color-text-secondary)] hover:text-[var(--color-brand-primary)] hover:underline"
            >
              Back to home
            </Link>
          </header>

          <main
            id="main-content"
            className="mx-auto flex w-full max-w-lg flex-1 flex-col justify-center px-4 py-8 sm:px-6"
          >
            {children}
          </main>
        </div>
      </div>
    </div>
  );
}
