import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';

const MOCK_USER = {
  id: '11111111-1111-1111-1111-111111111111',
  email: 'member@example.com',
  is_active: true,
  is_verified: true,
  role: 'user',
  last_login_at: '2027-01-01T08:00:00Z',
  created_at: '2026-12-30T09:00:00Z',
  profile: {
    display_name: 'Assistant User',
    preferred_language: 'en',
    timezone: 'UTC',
    updated_at: '2026-12-30T09:00:00Z',
  },
};

async function assertAxe(page: Page, label: string) {
  const res = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
    .analyze();
  expect(
    res.violations.map((v) => ({ id: v.id, help: v.help, nodes: v.nodes.map((n) => n.html) })),
    `axe-core violations on ${label}`,
  ).toEqual([]);
}

test.describe('VEER AI Phase 5 Assistant E2E, Responsive & Accessibility', () => {
  test('renders connected Nebius status, Telugu grounded response with separated excerpts, 320x640 layout, and WCAG 2.2 AA', async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on('pageerror', (err) => errors.push(err.message));

    await page.route('**/api/v1/auth/me', (route) =>
      route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(MOCK_USER) }),
    );
    await page.route('**/api/v1/auth/csrf', (route) =>
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ csrf_token: 'e2e.sig' }),
      }),
    );
    await page.route('**/api/v1/ai/status', (route) =>
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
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
        }),
      }),
    );
    await page.route('**/api/v1/documents?**', (route) =>
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          items: [
            {
              id: 'doc-1',
              original_filename: 'synthetic_cbc.pdf',
              content_type: 'application/pdf',
              byte_size: 1024,
              sha256_hex: 'a'.repeat(64),
              storage_backend: 's3',
              storage_encrypted: true,
              quarantine_status: 'clean',
              malware_status: 'clean',
              malware_scanner: 'clamd',
              malware_scanned_at: '2027-01-01T08:00:00Z',
              ocr_status: 'completed',
              ocr_provider: 'tesseract',
              ocr_confidence: null,
              ocr_page_count: 1,
              ocr_error_code: null,
              ocr_processed_at: '2027-01-01T08:01:00Z',
              processing_attempts: 1,
              max_processing_attempts: 3,
              download_allowed: true,
              created_at: '2027-01-01T07:59:00Z',
              updated_at: '2027-01-01T08:01:00Z',
            },
          ],
          total: 1,
          page: 1,
          page_size: 20,
          total_pages: 1,
        }),
      }),
    );
    await page.route('**/api/v1/ai/chat', (route) =>
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          content: 'ఇది విద్యాపరమైన వివరణ మాత్రమే. వైద్యుని సంప్రదించండి.',
          is_ai_generated: true,
          provider: 'nebius',
          model_id: 'nvidia/nemotron-3-super-120b-a12b',
          mode: 'report_explanation',
          language: 'te',
          disclaimer: 'ఇది కేవలం విద్యాపరమైన ఆరోగ్య సమాచారం మాత్రమే.',
          source_excerpts: [
            {
              document_id: 'doc-1',
              document_label: 'Document 1',
              original_filename: 'synthetic_cbc.pdf',
              page_reference: 'Page 1',
              excerpt_text: 'Hemoglobin: 13.5 g/dL (synthetic test value)',
              ocr_attribution_notice: 'Unverified OCR output.',
            },
          ],
          emergency_escalation: false,
          emergency_notice: null,
          safety_flags: [],
          limitations: ['AI-generated explanations are not medical advice.'],
          usage: { prompt_tokens: 95, completion_tokens: 42, total_tokens: 137 },
          latency_ms: 380,
          finish_reason: 'stop',
          request_id: 'req-e2e-5',
        }),
      }),
    );

    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto('/assistant');
    await expect(page.getByRole('heading', { name: /ai assistant workspace/i })).toBeVisible();
    await expect(page.getByText('Connected', { exact: true })).toBeVisible();
    await assertAxe(page, '/assistant (connected initial)');

    await page.getByLabel(/assistant mode/i).selectOption('report_explanation');
    await page.getByLabel(/response language/i).selectOption('te');
    await page.getByLabel(/synthetic_cbc\.pdf/i).check();
    await page.getByLabel(/prepare a question/i).fill('ఈ నివేదికను వివరించండి');
    await page.getByRole('button', { name: /send message/i }).click();

    await expect(page.getByText('AI Generated')).toBeVisible();
    await expect(page.getByText(/source document excerpts/i)).toBeVisible();
    await expect(page.getByText('Page 1')).toBeVisible();
    await expect(page.getByText('Tokens: 137')).toBeVisible();
    await assertAxe(page, '/assistant (grounded Telugu response)');

    await page.setViewportSize({ width: 320, height: 640 });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > window.innerWidth + 1,
    );
    expect(overflow).toBe(false);
    expect(errors).toEqual([]);
  });
});
