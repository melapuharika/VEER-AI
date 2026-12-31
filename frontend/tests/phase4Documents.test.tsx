import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ProtectedRoute } from '../src/components/RouteGuards';
import { ToastProvider } from '../src/components/ui/Toast';
import { WorkspaceLayout } from '../src/layouts/WorkspaceLayout';
import { DocumentsPage } from '../src/pages/DocumentsPage';
import { AuthProvider } from '../src/store/authContext';

const MOCK_USER = {
  id: '11111111-1111-1111-1111-111111111111',
  email: 'member@example.com',
  is_active: true,
  is_verified: true,
  role: 'user',
  last_login_at: '2026-12-31T08:00:00Z',
  created_at: '2026-12-30T09:00:00Z',
  profile: {
    display_name: 'Docs Member',
    preferred_language: 'en',
    timezone: 'UTC',
    updated_at: '2026-12-30T09:00:00Z',
  },
};

const CAPS_DISABLED = {
  storage_backend: 'local',
  storage_encrypted: false,
  malware_scanner_provider: 'disabled',
  malware_scan_required: true,
  ocr_provider: 'disabled',
  ocr_languages: ['eng'],
  max_upload_bytes: 1024 * 1024,
  allowed_mime_types: ['application/pdf', 'image/png', 'image/jpeg'],
};

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

function renderDocs() {
  return render(
    <ToastProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={['/documents']}>
          <Routes>
            <Route path="/login" element={<h1>Login Screen</h1>} />
            <Route
              path="/documents"
              element={
                <ProtectedRoute>
                  <WorkspaceLayout>
                    <DocumentsPage />
                  </WorkspaceLayout>
                </ProtectedRoute>
              }
            />
          </Routes>
        </MemoryRouter>
      </AuthProvider>
    </ToastProvider>,
  );
}

describe('Phase 4 DocumentsPage real API integration', () => {
  afterEach(() => {
    vi.restoreAllMocks();
  });

  it('uploads PDF, displays quarantined state, blocks download, retries scan, and deletes with confirmation', async () => {
    const user = userEvent.setup();
    const docs: Array<Record<string, unknown>> = [];

    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input, init) => {
      const url = String(input);
      const method = init?.method ?? 'GET';
      if (url.endsWith('/auth/me')) return jsonResponse(MOCK_USER);
      if (url.endsWith('/auth/csrf')) return jsonResponse({ csrf_token: 'tok.sig' });
      if (url.endsWith('/documents/capabilities')) return jsonResponse(CAPS_DISABLED);
      if (url.endsWith('/users/me/consents')) {
        return jsonResponse([
          {
            id: 'c1',
            consent_type: 'health_data_notice',
            policy_version: '1.0.0',
            granted: true,
            source: 'web',
            recorded_at: '2026-12-31T08:00:00Z',
          },
        ]);
      }
      if (url.includes('/documents?') && method === 'GET') {
        return jsonResponse({
          items: docs,
          total: docs.length,
          page: 1,
          page_size: 10,
          total_pages: 1,
        });
      }
      if (url.endsWith('/documents') && method === 'POST') {
        const created = {
          id: 'doc-1',
          original_filename: 'cbc_report.pdf',
          content_type: 'application/pdf',
          byte_size: 128,
          sha256_hex: 'abcdef0123456789abcdef0123456789abcdef0123456789abcdef0123456789',
          storage_backend: 'local',
          storage_encrypted: false,
          quarantine_status: 'quarantined',
          malware_status: 'scan_unavailable',
          malware_scanner: 'disabled',
          malware_scanned_at: '2026-12-31T08:05:00Z',
          ocr_status: 'deferred',
          ocr_provider: null,
          ocr_confidence: null,
          ocr_page_count: null,
          ocr_error_code: null,
          ocr_processed_at: null,
          processing_attempts: 1,
          max_processing_attempts: 3,
          download_allowed: false,
          created_at: '2026-12-31T08:05:00Z',
          updated_at: '2026-12-31T08:05:00Z',
        };
        docs.splice(0, docs.length, created);
        return jsonResponse(created, 201);
      }
      if (url.endsWith('/documents/doc-1/process') && method === 'POST') {
        const updated = { ...docs[0], processing_attempts: 2 };
        docs.splice(0, docs.length, updated);
        return jsonResponse(updated);
      }
      if (url.endsWith('/documents/doc-1') && method === 'DELETE') {
        docs.splice(0, docs.length);
        return jsonResponse({ message: 'Document deleted and quarantined file purged.' });
      }
      return jsonResponse({}, 404);
    });

    renderDocs();
    expect(await screen.findByText(/no documents uploaded yet/i)).toBeInTheDocument();
    expect(screen.getByText(/not configured/i)).toBeInTheDocument();

    const fileInput = screen.getByLabelText(/select pdf, png, or jpeg file/i);
    const pdf = new File(['%PDF-1.7 test'], 'cbc_report.pdf', { type: 'application/pdf' });
    await user.upload(fileInput, pdf);
    await user.click(screen.getByRole('button', { name: /upload to quarantine/i }));

    expect(await screen.findByText('cbc_report.pdf')).toBeInTheDocument();
    expect(screen.getByText(/scanner unavailable/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^download$/i })).toBeDisabled();

    await user.click(screen.getByRole('button', { name: /^retry$/i }));
    expect(await screen.findByText(/processing attempt completed/i)).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: /delete cbc_report\.pdf/i }));
    await user.click(screen.getByRole('button', { name: /delete document/i }));
    await waitFor(() => {
      expect(screen.getByText(/no documents uploaded yet/i)).toBeInTheDocument();
    });
  });

  it('rejects unsupported client file types and opens OCR attribution dialog for clean docs', async () => {
    const user = userEvent.setup({ applyAccept: false });
    vi.spyOn(globalThis, 'fetch').mockImplementation(async (input) => {
      const url = String(input);
      if (url.endsWith('/auth/me')) return jsonResponse(MOCK_USER);
      if (url.endsWith('/documents/capabilities')) return jsonResponse(CAPS_DISABLED);
      if (url.endsWith('/users/me/consents')) {
        return jsonResponse([
          {
            id: 'c1',
            consent_type: 'health_data_notice',
            policy_version: '1.0.0',
            granted: true,
            source: 'web',
            recorded_at: '2026-12-31T08:00:00Z',
          },
        ]);
      }
      if (url.includes('/documents?')) {
        return jsonResponse({
          items: [
            {
              id: 'doc-clean',
              original_filename: 'verified_scan.png',
              content_type: 'image/png',
              byte_size: 2048,
              sha256_hex: '1111111111111111222222222222222233333333333333334444444444444444',
              storage_backend: 's3',
              storage_encrypted: true,
              quarantine_status: 'clean',
              malware_status: 'clean',
              malware_scanner: 'clamd',
              malware_scanned_at: '2026-12-31T08:05:00Z',
              ocr_status: 'completed',
              ocr_provider: 'tesseract',
              ocr_confidence: null,
              ocr_page_count: 1,
              ocr_error_code: null,
              ocr_processed_at: '2026-12-31T08:06:00Z',
              processing_attempts: 1,
              max_processing_attempts: 3,
              download_allowed: true,
              created_at: '2026-12-31T08:05:00Z',
              updated_at: '2026-12-31T08:06:00Z',
            },
          ],
          total: 1,
          page: 1,
          page_size: 10,
          total_pages: 1,
        });
      }
      if (url.endsWith('/documents/doc-clean/ocr')) {
        return jsonResponse({
          document_id: 'doc-clean',
          ocr_status: 'completed',
          ocr_provider: 'tesseract',
          ocr_confidence: null,
          ocr_page_count: 1,
          extracted_text: 'Glucose: 92 mg/dL',
          attribution_notice:
            'Unverified OCR output. Compare against the original source document.',
        });
      }
      return jsonResponse({}, 404);
    });

    renderDocs();
    expect(await screen.findByText('verified_scan.png')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /^download$/i })).toBeEnabled();

    await user.click(screen.getByRole('button', { name: /ocr text/i }));
    expect(await screen.findByText(/unverified ocr output/i)).toBeInTheDocument();
    expect(screen.getByText(/glucose: 92 mg\/dl/i)).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /close dialog/i }));

    // Client-side file type validation
    const badFile = new File(['hello'], 'notes.txt', { type: 'text/plain' });
    const fileInput = screen.getByLabelText(/select pdf, png, or jpeg file/i);
    await user.upload(fileInput, badFile);
    expect(await screen.findByText(/only pdf, png, and jpeg files are supported/i)).toBeInTheDocument();
  });
});
