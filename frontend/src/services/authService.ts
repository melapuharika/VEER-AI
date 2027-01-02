import type { MessageResponse } from '../types/api';
import type {
  AuthSessionResponse,
  ConsentCreatePayload,
  ConsentRecord,
  ConsentType,
  LoginPayload,
  ProfileUpdatePayload,
  RegisterPayload,
  User,
} from '../types/auth';
import type {
  AccountDeactivatePayload,
  ActivityListResponse,
  ChangePasswordPayload,
  ConsentHistoryResponse,
  DataExportMetadata,
  EmailVerificationRequestResponse,
  RevokeSessionsResponse,
  SessionListResponse,
  UserPreferences,
  UserPreferencesUpdatePayload,
} from '../types/phase3';
import { apiRequest, notifyUnauthorized, setCsrfToken } from './apiClient';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '');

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

  async listConsentHistory(
    params: {
      consentType?: ConsentType | '';
      granted?: 'true' | 'false' | '';
      page?: number;
      pageSize?: number;
    } = {},
    signal?: AbortSignal,
  ): Promise<ConsentHistoryResponse> {
    const search = new URLSearchParams();
    if (params.consentType) search.set('consent_type', params.consentType);
    if (params.granted) search.set('granted', params.granted);
    search.set('page', String(params.page ?? 1));
    search.set('page_size', String(params.pageSize ?? 8));
    return apiRequest<ConsentHistoryResponse>(`/users/me/consents/history?${search.toString()}`, {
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

  async listSessions(
    params: { includeRevoked?: boolean; page?: number; pageSize?: number } = {},
    signal?: AbortSignal,
  ): Promise<SessionListResponse> {
    const search = new URLSearchParams();
    search.set('include_revoked', String(Boolean(params.includeRevoked)));
    search.set('page', String(params.page ?? 1));
    search.set('page_size', String(params.pageSize ?? 20));
    return apiRequest<SessionListResponse>(`/auth/sessions?${search.toString()}`, {
      method: 'GET',
      signal,
    });
  },

  async revokeSession(sessionId: string): Promise<MessageResponse> {
    return apiRequest<MessageResponse>(`/auth/sessions/${encodeURIComponent(sessionId)}`, {
      method: 'DELETE',
    });
  },

  async revokeOtherSessions(): Promise<RevokeSessionsResponse> {
    return apiRequest<RevokeSessionsResponse>('/auth/sessions/revoke-others', {
      method: 'POST',
    });
  },

  async listActivity(
    params: { eventType?: string; outcome?: string; page?: number; pageSize?: number } = {},
    signal?: AbortSignal,
  ): Promise<ActivityListResponse> {
    const search = new URLSearchParams();
    if (params.eventType) search.set('event_type', params.eventType);
    if (params.outcome) search.set('outcome', params.outcome);
    search.set('page', String(params.page ?? 1));
    search.set('page_size', String(params.pageSize ?? 5));
    return apiRequest<ActivityListResponse>(`/users/me/activity?${search.toString()}`, {
      method: 'GET',
      signal,
    });
  },

  async getPreferences(signal?: AbortSignal): Promise<UserPreferences> {
    return apiRequest<UserPreferences>('/users/me/preferences', {
      method: 'GET',
      signal,
    });
  },

  async updatePreferences(payload: UserPreferencesUpdatePayload): Promise<UserPreferences> {
    return apiRequest<UserPreferences>('/users/me/preferences', {
      method: 'PATCH',
      body: payload,
    });
  },

  async changePassword(payload: ChangePasswordPayload): Promise<RevokeSessionsResponse> {
    return apiRequest<RevokeSessionsResponse>('/auth/change-password', {
      method: 'POST',
      body: payload,
    });
  },

  async requestEmailVerification(): Promise<EmailVerificationRequestResponse> {
    return apiRequest<EmailVerificationRequestResponse>('/auth/email/verification/request', {
      method: 'POST',
    });
  },

  async createDataExport(): Promise<DataExportMetadata> {
    return apiRequest<DataExportMetadata>('/users/me/export', {
      method: 'POST',
    });
  },

  async downloadDataExport(exportId: string): Promise<Blob> {
    const response = await fetch(
      `${API_BASE_URL}/api/v1/users/me/export/${encodeURIComponent(exportId)}`,
      {
        method: 'GET',
        credentials: 'include',
        headers: { Accept: 'application/json' },
      },
    );
    if (!response.ok) {
      if (response.status === 401) {
        notifyUnauthorized();
        throw new Error('Your session has expired. Please sign in again.');
      }
      throw new Error(
        response.status === 410
          ? 'This data export has expired. Generate a new export.'
          : 'Unable to download data export.',
      );
    }
    return response.blob();
  },

  async deleteDataExport(exportId: string): Promise<MessageResponse> {
    return apiRequest<MessageResponse>(`/users/me/export/${encodeURIComponent(exportId)}`, {
      method: 'DELETE',
    });
  },

  async deactivateAccount(payload: AccountDeactivatePayload): Promise<MessageResponse> {
    const result = await apiRequest<MessageResponse>('/users/me/deactivate', {
      method: 'POST',
      body: payload,
    });
    setCsrfToken(null);
    return result;
  },
};
