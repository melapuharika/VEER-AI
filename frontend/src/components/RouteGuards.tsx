import { useEffect, type ReactNode } from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../hooks/useAuth';
import { LoadingState } from './ui/LoadingState';

export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { status, sessionExpired, signedOutFromPath, clearSignedOutRedirect } = useAuth();
  const location = useLocation();
  const isIntentionalSignOut = signedOutFromPath === location.pathname;

  useEffect(() => {
    if (!isIntentionalSignOut) return;
    return () => {
      clearSignedOutRedirect();
    };
  }, [isIntentionalSignOut, clearSignedOutRedirect]);

  if (status === 'loading') {
    return <LoadingState fullHeight message="Verifying your session..." />;
  }

  if (status !== 'authenticated') {
    if (isIntentionalSignOut) {
      return <Navigate to="/" replace />;
    }
    const target = sessionExpired ? '/login?reason=session_expired' : '/login';
    return <Navigate to={target} replace state={{ from: `${location.pathname}${location.search}` }} />;
  }

  return <>{children}</>;
}

export function GuestRoute({ children }: { children: ReactNode }) {
  const { status } = useAuth();

  if (status === 'loading') {
    return <LoadingState fullHeight message="Verifying your session..." />;
  }

  if (status === 'authenticated') {
    return <Navigate to="/dashboard" replace />;
  }

  return <>{children}</>;
}
