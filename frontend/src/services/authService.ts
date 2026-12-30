import type { MessageResponse } from '../types/api';
import type {
  AuthSessionResponse,
  ConsentCreatePayload,
  ConsentRecord,
  LoginPayload,
  ProfileUpdatePayload,
  RegisterPayload,
  User,
} from '../types/auth';
import { apiRequest, setCsrfToken } from './apiClient';

export const authService = {
  async register(payload: RegisterPayload): Promise<AuthSessionResponse> {
    const result = await apiRequest<AuthSessionResponse>('/auth/register', {
      method: 'POST',
      body: payload,
    });
    setCsrfToken(result.csrf_token);
    return result;
  },

  async login(payload: LoginPayload): Promise<AuthSessionResponse> {
    const result = await apiRequest<AuthSessionResponse>('/auth/login', {
      method: 'POST',
      body: payload,
    });
    setCsrfToken(result.csrf_token);
    return result;
  },

  async logout(): Promise<MessageResponse> {
    const result = await apiRequest<MessageResponse>('/auth/logout', {
      method: 'POST',
    });
    setCsrfToken(null);
    return result;
  },

  async getCurrentUser(signal?: AbortSignal): Promise<User> {
    return apiRequest<User>('/auth/me', { method: 'GET', signal });
  },

  async updateProfile(payload: ProfileUpdatePayload): Promise<User> {
    return apiRequest<User>('/users/me', {
      method: 'PATCH',
      body: payload,
    });
  },

  async listConsents(signal?: AbortSignal): Promise<ConsentRecord[]> {
    return apiRequest<ConsentRecord[]>('/users/me/consents', {
      method: 'GET',
      signal,
    });
  },

  async recordConsent(payload: ConsentCreatePayload): Promise<ConsentRecord> {
    return apiRequest<ConsentRecord>('/users/me/consents', {
      method: 'POST',
      body: payload,
    });
  },
};
