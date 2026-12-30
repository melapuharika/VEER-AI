import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react';
import { ApiError } from '../services/apiClient';
import { authService } from '../services/authService';
import type { LoginPayload, ProfileUpdatePayload, RegisterPayload, User } from '../types/auth';
import { AuthContext, type AuthContextValue, type AuthStatus } from './authContextDef';

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [status, setStatus] = useState<AuthStatus>('loading');

  const refreshUser = useCallback(async (signal?: AbortSignal): Promise<User | null> => {
    try {
      const current = await authService.getCurrentUser(signal);
      setUser(current);
      setStatus('authenticated');
      return current;
    } catch (error) {
      if (error instanceof DOMException && error.name === 'AbortError') {
        return null;
      }
      if (error instanceof ApiError && error.status === 401) {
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
    return session.user;
  }, []);

  const register = useCallback(async (payload: RegisterPayload): Promise<User> => {
    const session = await authService.register(payload);
    setUser(session.user);
    setStatus('authenticated');
    return session.user;
  }, []);

  const logout = useCallback(async (): Promise<void> => {
    await authService.logout();
    setUser(null);
    setStatus('unauthenticated');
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
      login,
      register,
      logout,
      updateProfile,
      refreshUser: () => refreshUser(),
    }),
    [user, status, login, register, logout, updateProfile, refreshUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
