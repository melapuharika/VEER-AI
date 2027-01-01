export interface ApiErrorDetail {
  field: string;
  message: string;
  type: string;
}

export interface ApiErrorBody {
  code: string;
  message: string;
  request_id: string | null;
  details?: ApiErrorDetail[];
}

export interface ApiErrorEnvelope {
  error: ApiErrorBody;
}

export interface HealthResponse {
  status: 'ok';
  service: string;
  version: string;
  environment: string;
  timestamp: string;
}

export interface ReadinessResponse {
  status: 'ready' | 'not_ready';
  service: string;
  version: string;
  checks: {
    database: 'ok' | 'unavailable';
    ai_provider: 'disabled_phase_1' | 'configured_nebius' | 'misconfigured';
  };
  timestamp: string;
}

export interface MessageResponse {
  message: string;
}
