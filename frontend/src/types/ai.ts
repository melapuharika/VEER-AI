export type AIMode =
  | 'report_explanation'
  | 'document_summary'
  | 'document_qa'
  | 'terminology'
  | 'health_history_summary'
  | 'doctor_questions'
  | 'general_education';

export type AILanguage = 'en' | 'te';

export interface AIUsage {
  prompt_tokens: number | null;
  completion_tokens: number | null;
  total_tokens: number | null;
}

export interface AIMetrics {
  total_requests: number;
  total_successes: number;
  total_failures: number;
  total_cancelled?: number;
  total_retries: number;
  total_prompt_tokens: number;
  total_completion_tokens: number;
  last_latency_ms: number | null;
  avg_latency_ms?: number | null;
  p50_latency_ms?: number | null;
  p95_latency_ms?: number | null;
  latency_window_size?: number;
  last_status: string | null;
  last_error_code: string | null;
  process_started_at?: string | null;
  error_counts_by_code?: Record<string, number>;
}

export interface AIStatusResponse {
  available: boolean;
  configured: boolean;
  provider: 'disabled' | 'nebius';
  model_id: string | null;
  phase: 'phase_1_boundary_only' | 'phase_5_nebius_nvidia';
  streaming_supported: boolean;
  reason: string;
  supported_modes: AIMode[];
  supported_languages: AILanguage[];
  max_input_chars: number;
  max_output_tokens: number;
  max_context_documents: number;
  required_consents: string[];
  missing_consents: string[];
  metrics: AIMetrics | null;
}

export interface AIChatRequest {
  prompt: string;
  mode: AIMode;
  language: AILanguage;
  document_ids: string[];
}

export interface AISourceExcerpt {
  document_id: string;
  document_label: string;
  original_filename: string;
  page_reference: string | null;
  excerpt_text: string;
  ocr_attribution_notice: string;
}

export interface AIChatResponse {
  content: string;
  is_ai_generated: true;
  provider: string;
  model_id: string;
  mode: AIMode;
  language: AILanguage;
  disclaimer: string;
  source_excerpts: AISourceExcerpt[];
  emergency_escalation: boolean;
  emergency_notice: string | null;
  safety_flags: string[];
  limitations: string[];
  usage: AIUsage | null;
  latency_ms: number | null;
  finish_reason: string | null;
  request_id: string | null;
}

export interface AssistantTurn {
  id: string;
  role: 'user' | 'assistant';
  prompt?: string;
  mode: AIMode;
  language: AILanguage;
  createdAt: string;
  response?: AIChatResponse;
}
