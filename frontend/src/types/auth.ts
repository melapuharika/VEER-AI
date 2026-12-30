export interface UserProfile {
  display_name: string;
  preferred_language: string;
  timezone: string;
  updated_at: string;
}

export interface User {
  id: string;
  email: string;
  is_active: boolean;
  is_verified: boolean;
  role: string;
  last_login_at: string | null;
  created_at: string;
  profile: UserProfile | null;
}

export interface CSRFTokenResponse {
  csrf_token: string;
}

export interface AuthSessionResponse {
  user: User;
  csrf_token: string;
  session_expires_at: string;
}

export interface RegisterPayload {
  email: string;
  password: string;
  display_name: string;
  accept_terms: boolean;
  accept_privacy: boolean;
  acknowledge_ai_disclaimer: boolean;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export interface ProfileUpdatePayload {
  display_name?: string;
  preferred_language?: string;
  timezone?: string;
}

export type ConsentType =
  | 'terms_of_service'
  | 'privacy_policy'
  | 'health_data_notice'
  | 'ai_disclaimer';

export interface ConsentRecord {
  id: string;
  consent_type: ConsentType;
  policy_version: string;
  granted: boolean;
  source: string;
  recorded_at: string;
}

export interface ConsentCreatePayload {
  consent_type: ConsentType;
  policy_version: string;
  granted: boolean;
}
