import type { ReactNode } from 'react';
import { DisclaimerBanner } from '../components/DisclaimerBanner';
import { Footer } from '../components/Footer';
import { Navbar } from '../components/Navbar';

export function AuthLayout({ children }: { children: ReactNode }) {
  return (
    <div className="flex min-h-screen flex-col bg-[var(--color-bg-canvas)]">
      <a href="#main-content" className="skip-link">
        Skip to main content
      </a>
      <DisclaimerBanner />
      <Navbar />
      <main
        id="main-content"
        className="mx-auto flex w-full max-w-lg flex-1 flex-col justify-center px-4 py-10 sm:px-6"
      >
        {children}
      </main>
      <Footer />
    </div>
  );
}
