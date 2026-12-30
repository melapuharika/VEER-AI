import type { ReactNode } from 'react';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { Footer } from '../components/Footer';
import { Navbar } from '../components/Navbar';

export interface PublicLayoutProps {
  fullBleed?: boolean;
  children: ReactNode;
}

export function PublicLayout({ fullBleed = false, children }: PublicLayoutProps) {
  return (
    <div className="flex min-h-screen flex-col bg-[var(--color-bg-canvas)]">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>
      <DisclaimerBanner />
      <Navbar />
      <main
        id="main-content"
        className={
          fullBleed
            ? 'flex-1 w-full'
            : 'mx-auto w-full max-w-[var(--container-xl)] flex-1 px-4 py-10 sm:px-6'
        }
      >
        {children}
      </main>
      <Footer />
    </div>
  );
}
