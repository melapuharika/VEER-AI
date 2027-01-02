import { createContext } from 'react';
import type { LoginPayload, ProfileUpdatePayload, RegisterPayload, User } from '../types/auth';

export type AuthStatus = 'loading' | 'authenticated' | 'unauthenticated';

export interface AuthContextValue {
  user: User | null;
  status: AuthStatus;
  sessionExpired: boolean;
  signedOutFromPath: string | null;
  clearSessionExpired: () => void;
  clearSignedOutRedirect: () => void;
  login: (payload: LoginPayload) => Promise<User>;
  register: (payload: RegisterPayload) => Promise<User>;
  logout: (fromPath?: string) => Promise<void>;
  clearSessionLocally: (fromPath?: string) => void;
  updateProfile: (payload: ProfileUpdatePayload) => Promise<User>;
  refreshUser: () => Promise<User | null>;
}

export const AuthContext = createContext<AuthContextValue | null>(null);
