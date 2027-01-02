import type { ConsentRecord } from './auth';

export interface SessionSummary {
  id: string;
  is_current: boolean;
  user_agent: string | null;
  created_at: string;
  last_seen_at: string;
  expires_at: string;
  idle_expires_at: string;
  revoked_at: string | null;
  revocation_reason: string | null;
}

export interface SessionListResponse {
  items: SessionSummary[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface RevokeSessionsResponse {
  revoked_count: number;
  message: string;
}

export interface ActivityEvent {
  id: string;
  event_type: string;
  outcome: 'success' | 'failure' | 'denied';
  request_id: string | null;
  metadata: Record<string, unknown>;
  occurred_at: string;
}

export interface ActivityListResponse {
  items: ActivityEvent[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export type DateFormat = 'YYYY-MM-DD' | 'DD/MM/YYYY' | 'MM/DD/YYYY';
export type ThemeChoice = 'system' | 'light' | 'dark';
export type ReadingDensity = 'comfortable' | 'compact';

export interface UserPreferences {
  date_format: DateFormat;
  theme: ThemeChoice;
  reading_density: ReadingDensity;
  email_security_alerts: boolean;
  email_product_updates: boolean;
  reduce_motion: boolean;
  compact_sidebar: boolean;
  dashboard_show_activity: boolean;
  dashboard_show_consent_summary: boolean;
  updated_at: string;
}

export type UserPreferencesUpdatePayload = Partial<Omit<UserPreferences, 'updated_at'>>;

export interface ChangePasswordPayload {
  current_password: string;
  new_password: string;
}

export interface EmailVerificationRequestResponse {
  already_verified: boolean;
  delivered: boolean;
  provider: string;
  message: string;
}

export interface ConsentHistoryResponse {
  items: ConsentRecord[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface DataExportMetadata {
  id: string;
  status: 'ready' | 'expired';
  format: 'json';
  byte_size: number;
  expires_at: string;
  downloaded_count: number;
  created_at: string;
}

export interface AccountDeactivatePayload {
  current_password: string;
  confirm: true;
  reason?: string;
}
