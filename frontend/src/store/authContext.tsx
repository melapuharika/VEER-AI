import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { ApiError, setCsrfToken, setUnauthorizedHandler } from '../services/apiClient';
import { authService } from '../services/authService';
import type { LoginPayload, ProfileUpdatePayload, RegisterPayload, User } from '../types/auth';
import { AuthContext, type AuthContextValue, type AuthStatus } from './authContextDef';

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [status, setStatus] = useState<AuthStatus>('loading');
  const [sessionExpired, setSessionExpired] = useState(false);
  const [signedOutFromPath, setSignedOutFromPath] = useState<string | null>(null);
  const statusRef = useRef<AuthStatus>('loading');

  useEffect(() => {
    statusRef.current = status;
  }, [status]);

  useEffect(() => {
    setUnauthorizedHandler(() => {
      if (statusRef.current === 'authenticated') {
        setCsrfToken(null);
        setUser(null);
        setStatus('unauthenticated');
        setSessionExpired(true);
      }
    });
    return () => setUnauthorizedHandler(null);
  }, []);

  const clearSessionExpired = useCallback(() => {
    setSessionExpired(false);
  }, []);

  const clearSignedOutRedirect = useCallback(() => {
    setSignedOutFromPath(null);
  }, []);

  const refreshUser = useCallback(async (signal?: AbortSignal): Promise<User | null> => {
    try {
      const current = await authService.getCurrentUser(signal);
      setUser(current);
      setStatus('authenticated');
      setSessionExpired(false);
      return current;
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') {
        return null;
      }
      if (error instanceof ApiError && error.status === 401) {
        if (statusRef.current === 'authenticated') {
          setSessionExpired(true);
        }
        setCsrfToken(null);
        setUser(null);
        setStatus('unauthenticated');
        return null;
      }
      setUser(null);
      setStatus('unauthenticated');
      return null;
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void refreshUser(controller.signal);
    return () => controller.abort();
  }, [refreshUser]);

  const login = useCallback(async (payload: LoginPayload): Promise<User> => {
    const session = await authService.login(payload);
    setUser(session.user);
    setStatus('authenticated');
    setSessionExpired(false);
    setSignedOutFromPath(null);
    return session.user;
  }, []);

  const register = useCallback(async (payload: RegisterPayload): Promise<User> => {
    const session = await authService.register(payload);
    setUser(session.user);
    setStatus('authenticated');
    setSessionExpired(false);
    setSignedOutFromPath(null);
    return session.user;
  }, []);

  const logout = useCallback(async (fromPath?: string): Promise<void> => {
    try {
      await authService.logout();
    } finally {
      setCsrfToken(null);
      setUser(null);
      setStatus('unauthenticated');
      setSessionExpired(false);
      setSignedOutFromPath(fromPath ?? null);
    }
  }, []);

  const clearSessionLocally = useCallback((fromPath?: string): void => {
    setCsrfToken(null);
    setUser(null);
    setStatus('unauthenticated');
    setSessionExpired(false);
    setSignedOutFromPath(fromPath ?? null);
  }, []);

  const updateProfile = useCallback(async (payload: ProfileUpdatePayload): Promise<User> => {
    const updated = await authService.updateProfile(payload);
    setUser(updated);
    setStatus('authenticated');
    return updated;
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      status,
      sessionExpired,
      signedOutFromPath,
      clearSessionExpired,
      clearSignedOutRedirect,
      login,
      register,
      logout,
      clearSessionLocally,
      updateProfile,
      refreshUser: () => refreshUser(),
    }),
    [
      user,
      status,
      sessionExpired,
      signedOutFromPath,
      clearSessionExpired,
      clearSignedOutRedirect,
      login,
      register,
      logout,
      clearSessionLocally,
      updateProfile,
      refreshUser,
    ],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
