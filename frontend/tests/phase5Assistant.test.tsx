import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ProtectedRoute } from '../src/components/RouteGuards';
import { ToastProvider } from '../src/components/ui/Toast';
import { WorkspaceLayout } from '../src/layouts/WorkspaceLayout';
import { AssistantPage } from '../src/pages/AssistantPage';
import { AuthProvider } from '../src/store/authContext';

const MOCK_USER = {
  id: '11111111-1111-1111-1111-111111111111',
  email: 'member@example.com',
  is_active: true,
  is_verified: false,
  role: 'user',
  last_login_at: '2027-01-01T10:00:00Z',
  created_at: '2027-01-01T09:00:00Z',
  profile: {
    display_name: 'Member User',
    preferred_language: 'en',
    timezone: 'UTC',
    updated_at: '2027-01-01T09:00:00Z',
  },
};

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

function renderAssistant() {
  return render(
    <ToastProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={['/assistant']}>
          <Routes>
            <Route
              path="/assistant"
              element={
                <ProtectedRoute>
                  <WorkspaceLayout>
                    <AssistantPage />
                  </WorkspaceLayout>
                </ProtectedRoute>
              }
            />
            <Route path="/privacy-consents" element={<div>Consents Page</div>} />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    </ToastProvider>,
  );
}

describe('Phase 5 AI AssistantPage integration', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('renders connected Nebius status, separates AI explanation from source excerpts, and supports Telugu', async () => {
    const user = userEvent.setup();
    let capturedBody: Record<string, unknown> | null = null;

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/auth/me')) return jsonResponse(MOCK_USER);
      if (url.endsWith('/auth/csrf')) return jsonResponse({ csrf_token: 'csrf.sig' });
      if (url.endsWith('/ai/status')) {
        return jsonResponse({
          available: true,
          configured: true,
          provider: 'nebius',
          model_id: 'nvidia/nemotron-3-super-120b-a12b',
          phase: 'phase_5_nebius_nvidia',
          streaming_supported: false,
          reason: 'Connected to Nebius Token Factory backend proxy.',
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
        });
      }
      if (url.includes('/documents?')) {
        return jsonResponse({
          items: [
            {
              id: 'doc-clean-1',
              original_filename: 'blood_panel.pdf',
              content_type: 'application/pdf',
              byte_size: 1200,
              sha256_hex: 'a'.repeat(64),
              storage_backend: 's3',
              storage_encrypted: true,
              quarantine_status: 'clean',
              malware_status: 'clean',
              malware_scanner: 'clamd',
              malware_scanned_at: '2027-01-01T10:00:00Z',
              ocr_status: 'completed',
              ocr_provider: 'tesseract',
              ocr_confidence: null,
              ocr_page_count: 1,
              ocr_error_code: null,
              ocr_processed_at: '2027-01-01T10:01:00Z',
              processing_attempts: 1,
              max_processing_attempts: 3,
              download_allowed: true,
              created_at: '2027-01-01T09:59:00Z',
              updated_at: '2027-01-01T10:01:00Z',
            },
            {
              id: 'doc-quar-2',
              original_filename: 'quarantined.pdf',
              content_type: 'application/pdf',
              byte_size: 800,
              sha256_hex: 'b'.repeat(64),
              storage_backend: 'local',
              storage_encrypted: false,
              quarantine_status: 'quarantined',
              malware_status: 'unscanned',
              malware_scanner: null,
              malware_scanned_at: null,
              ocr_status: 'deferred',
              ocr_provider: null,
              ocr_confidence: null,
              ocr_page_count: null,
              ocr_error_code: null,
              ocr_processed_at: null,
              processing_attempts: 0,
              max_processing_attempts: 3,
              download_allowed: false,
              created_at: '2027-01-01T09:58:00Z',
              updated_at: '2027-01-01T09:58:00Z',
            },
          ],
          total: 2,
          page: 1,
          page_size: 20,
          total_pages: 1,
        });
      }
      if (url.endsWith('/ai/chat') && init?.method === 'POST') {
        capturedBody = JSON.parse(String(init.body)) as Record<string, unknown>;
        return jsonResponse({
          content: 'సాధారణ అవగాహన కోసం వివరణ.',
          is_ai_generated: true,
          provider: 'nebius',
          model_id: 'nvidia/nemotron-3-super-120b-a12b',
          mode: 'report_explanation',
          language: 'te',
          disclaimer: 'ఇది కేవలం విద్యాపరమైన ఆరోగ్య సమాచారం మాత్రమే.',
          source_excerpts: [
            {
              document_id: 'doc-clean-1',
              document_label: 'Document 1',
              original_filename: 'blood_panel.pdf',
              page_reference: 'Page 1',
              excerpt_text: 'Glucose: 95 mg/dL',
              ocr_attribution_notice: 'Unverified OCR output.',
            },
          ],
          emergency_escalation: true,
          emergency_notice: 'వెంటనే 108 కు కాల్ చేయండి.',
          safety_flags: ['emergency_escalation', 'prompt_injection_defended'],
          limitations: ['AI-generated explanations can contain omissions.'],
          usage: { prompt_tokens: 100, completion_tokens: 50, total_tokens: 150 },
          latency_ms: 420,
          finish_reason: 'stop',
          request_id: 'req-ui-1',
        });
      }
      return jsonResponse({}, 404);
    });

    renderAssistant();
    expect(await screen.findByText('Connected')).toBeInTheDocument();
    expect(screen.getByText('nvidia/nemotron-3-super-120b-a12b')).toBeInTheDocument();
    // Only clean OCR document is selectable; quarantined document is excluded.
    expect(screen.getByLabelText(/blood_panel\.pdf/i)).toBeInTheDocument();
    expect(screen.queryByLabelText(/quarantined\.pdf/i)).not.toBeInTheDocument();

    await user.selectOptions(screen.getByLabelText(/assistant mode/i), 'report_explanation');
    await user.selectOptions(screen.getByLabelText(/response language/i), 'te');
    await user.click(screen.getByLabelText(/blood_panel\.pdf/i));
    await user.type(screen.getByLabelText(/prepare a question/i), 'ఈ నివేదికను వివరించండి');
    await user.click(screen.getByRole('button', { name: /send message/i }));

    expect(await screen.findByText('AI Generated')).toBeInTheDocument();
    expect(screen.getByText('సాధారణ అవగాహన కోసం వివరణ.')).toBeInTheDocument();
    expect(screen.getByText(/source document excerpts/i)).toBeInTheDocument();
    expect(screen.getByText('Glucose: 95 mg/dL')).toBeInTheDocument();
    expect(screen.getByText('Page 1')).toBeInTheDocument();
    expect(screen.getByText(/వెంటనే 108 కు కాల్ చేయండి/i)).toBeInTheDocument();
    expect(screen.getByText(/untrusted document instructions ignored/i)).toBeInTheDocument();
    expect(screen.getByText('Tokens: 150')).toBeInTheDocument();
    expect(capturedBody).toEqual({
      prompt: 'ఈ నివేదికను వివరించండి',
      mode: 'report_explanation',
      language: 'te',
      document_ids: ['doc-clean-1'],
    });
  });

  it('shows consent warning and retries transient provider failures', async () => {
    const user = userEvent.setup();
    let chatCalls = 0;

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      if (url.endsWith('/auth/me')) return jsonResponse(MOCK_USER);
      if (url.endsWith('/auth/csrf')) return jsonResponse({ csrf_token: 'csrf.sig' });
      if (url.endsWith('/ai/status')) {
        return jsonResponse({
          available: true,
          configured: true,
          provider: 'nebius',
          model_id: 'nvidia/nemotron-3-super-120b-a12b',
          phase: 'phase_5_nebius_nvidia',
          streaming_supported: false,
          reason: 'Connected to Nebius Token Factory backend proxy.',
          supported_modes: ['general_education'],
          supported_languages: ['en', 'te'],
          max_input_chars: 12000,
          max_output_tokens: 1024,
          max_context_documents: 5,
          required_consents: ['ai_disclaimer'],
          missing_consents: ['ai_disclaimer'],
          metrics: null,
        });
      }
      if (url.includes('/documents?')) {
        return jsonResponse({ items: [], total: 0, page: 1, page_size: 20, total_pages: 1 });
      }
      if (url.endsWith('/ai/chat') && init?.method === 'POST') {
        chatCalls += 1;
        if (chatCalls === 1) {
          return jsonResponse(
            {
              error: {
                code: 'ai_provider_upstream_error',
                message: 'AI provider is temporarily unavailable.',
                request_id: 'req-1',
              },
            },
            502,
          );
        }
        return jsonResponse({
          content: 'Recovered educational response.',
          is_ai_generated: true,
          provider: 'nebius',
          model_id: 'nvidia/nemotron-3-super-120b-a12b',
          mode: 'general_education',
          language: 'en',
          disclaimer: 'Educational health information only.',
          source_excerpts: [],
          emergency_escalation: false,
          emergency_notice: null,
          safety_flags: [],
          limitations: [],
          usage: null,
          latency_ms: 210,
          finish_reason: 'stop',
          request_id: 'req-2',
        });
      }
      return jsonResponse({}, 404);
    });

    renderAssistant();
    expect(await screen.findByText(/ai disclaimer consent required/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/prepare a question/i), 'What is hemoglobin?');
    await user.click(screen.getByRole('button', { name: /send message/i }));

    expect(await screen.findByText(/temporarily unavailable/i)).toBeInTheDocument();
    const retryBtn = screen.getByRole('button', { name: /retry request/i });
    await user.click(retryBtn);

    await waitFor(() => {
      expect(screen.getByText('Recovered educational response.')).toBeInTheDocument();
    });
    expect(chatCalls).toBe(2);
  });
});
