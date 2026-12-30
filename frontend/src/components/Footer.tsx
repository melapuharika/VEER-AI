import { ExternalLink } from 'lucide-react';
import { Link } from 'react-router-dom';
import { APP_TAGLINE, GITHUB_REPO_URL } from '../utils/constants';
import { BrandLogo } from './brand/BrandLogo';

export function Footer() {
  return (
    <footer className="border-t border-[var(--color-border)] bg-white text-sm text-[var(--color-text-secondary)]">
      <div className="mx-auto grid max-w-[var(--container-xl)] gap-10 px-4 py-12 sm:px-6 md:grid-cols-4">
        <div className="space-y-3 md:col-span-2">
          <Link to="/" className="inline-flex no-underline">
            <BrandLogo />
          </Link>
          <p className="max-w-sm text-sm leading-relaxed text-[var(--color-text-secondary)]">
            {APP_TAGLINE}
          </p>
          <p className="max-w-sm text-xs leading-relaxed text-[var(--color-text-muted)]">
            Phase 2 delivers the frontend foundation and account workspace experience. Medical
            document processing and live AI inference are not yet active.
          </p>
        </div>

        <div className="space-y-3">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--color-text-primary)]">
            Platform
          </h2>
          <ul className="space-y-2 list-none p-0 m-0 text-sm">
            <li>
              <Link to="/" className="hover:text-[var(--color-brand-primary)] hover:underline">
                Home
              </Link>
            </li>
            <li>
              <Link to="/about" className="hover:text-[var(--color-brand-primary)] hover:underline">
                About
              </Link>
            </li>
            <li>
              <Link to="/security" className="hover:text-[var(--color-brand-primary)] hover:underline">
                Security &amp; Privacy
              </Link>
            </li>
            <li>
              <Link to="/contact" className="hover:text-[var(--color-brand-primary)] hover:underline">
                Contact
              </Link>
            </li>
          </ul>
        </div>

        <div className="space-y-3">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-[var(--color-text-primary)]">
            Legal &amp; Source
          </h2>
          <ul className="space-y-2 list-none p-0 m-0 text-sm">
            <li>
              <Link to="/privacy" className="hover:text-[var(--color-brand-primary)] hover:underline">
                Privacy Policy
              </Link>
            </li>
            <li>
              <Link to="/terms" className="hover:text-[var(--color-brand-primary)] hover:underline">
                Terms of Service
              </Link>
            </li>
            <li>
              <a
                href={GITHUB_REPO_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 hover:text-[var(--color-brand-primary)] hover:underline"
              >
                GitHub Repository
                <ExternalLink className="h-3.5 w-3.5" aria-hidden="true" />
              </a>
            </li>
          </ul>
        </div>
      </div>

      <div className="border-t border-[var(--color-border)] bg-[var(--color-bg-muted)]">
        <div className="mx-auto flex max-w-[var(--container-xl)] flex-col items-center justify-between gap-2 px-4 py-4 text-xs text-[var(--color-text-muted)] sm:flex-row sm:px-6">
          <p>© {new Date().getFullYear()} VEER AI. Released under the MIT License.</p>
          <p>Not a diagnostic service. Always consult a licensed healthcare professional.</p>
        </div>
      </div>
    </footer>
  );
}
