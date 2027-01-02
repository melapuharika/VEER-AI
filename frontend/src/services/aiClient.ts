import type { AIChatRequest, AIChatResponse, AIStatusResponse } from '../types/ai';
import { ApiError, apiRequest } from './apiClient';

export const UNAVAILABLE_AI_STATUS: AIStatusResponse = {
  available: false,
  configured: false,
  provider: 'disabled',
  model_id: null,
  phase: 'phase_1_boundary_only',
  streaming_supported: false,
  reason:
    'Live AI inference is not connected on this server. Once Nebius Token Factory and a catalog-verified NVIDIA Nemotron model ID are configured server-side, responses will appear here.',
  supported_modes: [
    'general_education',
    'report_explanation',
    'document_summary',
    'document_qa',
    'terminology',
    'health_history_summary',
    'doctor_questions',
  ],
  supported_languages: ['en', 'te'],
  max_input_chars: 12000,
  max_output_tokens: 1024,
  max_context_documents: 5,
  required_consents: ['ai_disclaimer'],
  missing_consents: [],
  metrics: null,
};

const RETRYABLE_ERROR_CODES = new Set([
  'ai_provider_timeout',
  'ai_provider_rate_limited',
  'ai_provider_upstream_error',
  'ai_provider_network_error',
]);

export function isRetryableAIError(error: unknown): boolean {
  if (!(error instanceof ApiError)) return false;
  return (
    RETRYABLE_ERROR_CODES.has(error.code) ||
    error.status === 429 ||
    error.status === 502 ||
    error.status === 504
  );
}

/**
 * Backend-proxied AI client. Never stores credentials, calls external LLM APIs
 * directly from the browser, or fabricates responses when unavailable.
 */
export const aiService = {
  async getStatus(signal?: AbortSignal): Promise<AIStatusResponse> {
    try {
      return await apiRequest<AIStatusResponse>('/ai/status', {
        method: 'GET',
        signal,
      });
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        return UNAVAILABLE_AI_STATUS;
      }
      throw error;
    }
  },

  async sendChat(payload: AIChatRequest, signal?: AbortSignal): Promise<AIChatResponse> {
    return apiRequest<AIChatResponse>('/ai/chat', {
      method: 'POST',
      body: payload,
      signal,
    });
  },
};
