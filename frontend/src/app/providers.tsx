import type { ReactNode } from 'react';
import { ErrorBoundary } from '../components/ErrorBoundary';
import { AuthProvider } from '../store/authContext';

export function AppProviders({ children }: { children: ReactNode }) {
  return (
    <ErrorBoundary>
      <AuthProvider>{children}</AuthProvider>
    </ErrorBoundary>
  );
}
