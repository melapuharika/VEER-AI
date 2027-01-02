import type { ApiErrorBody, ApiErrorEnvelope } from '../types/api';
import type { CSRFTokenResponse } from '../types/auth';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/+$/, '');
const API_V1_BASE = `${API_BASE_URL}/api/v1`;
const MUTATING_METHODS = new Set(['POST', 'PUT', 'PATCH', 'DELETE']);
const CSRF_HEADER = 'X-CSRF-Token';

let cachedCsrfToken: string | null = null;
let unauthorizedHandler: (() => void) | null = null;

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string | null;
  readonly details: ApiErrorBody['details'];

  constructor(status: number, body: ApiErrorBody) {
    super(body.message);
    this.name = 'ApiError';
    this.status = status;
    this.code = body.code;
    this.requestId = body.request_id;
    this.details = body.details;
  }
}

export function setCsrfToken(token: string | null): void {
  cachedCsrfToken = token;
}

export function getCsrfTokenFromMemory(): string | null {
  return cachedCsrfToken;
}

export function setUnauthorizedHandler(handler: (() => void) | null): void {
  unauthorizedHandler = handler;
}

export function notifyUnauthorized(): void {
  unauthorizedHandler?.();
}

function readCookie(name: string): string | null {
  if (typeof document === 'undefined') return null;
  const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
  const match = document.cookie.match(new RegExp(`(?:^|;\\s*)${escaped}=([^;]*)`));
  return match?.[1] ? decodeURIComponent(match[1]) : null;
}

async function parseError(response: Response): Promise<ApiError> {
  try {
    const json = (await response.json()) as Partial<ApiErrorEnvelope>;
    if (json.error && typeof json.error.message === 'string') {
      return new ApiError(response.status, json.error);
    }
  } catch {
    // Response was not JSON; fall through to generic envelope.
  }

  return new ApiError(response.status, {
    code: response.status === 0 ? 'network_error' : `http_${response.status}`,
    message:
      response.status >= 500
        ? 'The server encountered an error. Please try again.'
        : 'Unable to complete the request.',
    request_id: response.headers.get('X-Request-ID'),
  });
}

export async function ensureCsrfToken(forceRefresh = false): Promise<string> {
  if (!forceRefresh) {
    if (cachedCsrfToken) return cachedCsrfToken;
    const cookieValue = readCookie('veer_csrf');
    if (cookieValue) {
      cachedCsrfToken = cookieValue;
      return cookieValue;
    }
  }

  const response = await fetch(`${API_V1_BASE}/auth/csrf`, {
    method: 'GET',
    credentials: 'include',
    headers: { Accept: 'application/json' },
  });

  if (!response.ok) {
    throw await parseError(response);
  }

  const data = (await response.json()) as CSRFTokenResponse;
  cachedCsrfToken = data.csrf_token;
  return data.csrf_token;
}

export interface RequestOptions {
  method?: 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE';
  body?: unknown;
  signal?: AbortSignal;
  skipCsrf?: boolean;
  skipUnauthorizedHandler?: boolean;
}

export async function apiRequest<T>(
  path: string,
  options: RequestOptions = {},
): Promise<T> {
  const method = options.method ?? 'GET';
  const headers: Record<string, string> = {
    Accept: 'application/json',
  };

  if (options.body !== undefined) {
    headers['Content-Type'] = 'application/json';
  }

  if (MUTATING_METHODS.has(method) && !options.skipCsrf) {
    const csrfToken = await ensureCsrfToken();
    headers[CSRF_HEADER] = csrfToken;
  }

  const response = await fetch(`${API_V1_BASE}${path}`, {
    method,
    credentials: 'include',
    headers,
    body: options.body !== undefined ? JSON.stringify(options.body) : undefined,
    signal: options.signal,
  });

  if (!response.ok) {
    const parsed = await parseError(response);
    if (
      parsed.status === 401 &&
      !options.skipUnauthorizedHandler &&
      path !== '/auth/login' &&
      path !== '/auth/register' &&
      path !== '/auth/me'
    ) {
      unauthorizedHandler?.();
    }
    throw parsed;
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}
