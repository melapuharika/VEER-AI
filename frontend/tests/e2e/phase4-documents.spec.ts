import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';

const MOCK_USER = {
  id: '11111111-1111-1111-1111-111111111111',
  email: 'member@example.com',
  is_active: true,
  is_verified: true,
  role: 'user',
  last_login_at: '2026-12-31T08:00:00Z',
  created_at: '2026-12-30T09:00:00Z',
  profile: {
    display_name: 'Docs User',
    preferred_language: 'en',
    timezone: 'UTC',
    updated_at: '2026-12-30T09:00:00Z',
  },
};

const CAPS = {
  storage_backend: 'local',
  storage_encrypted: false,
  malware_scanner_provider: 'disabled',
  malware_scan_required: true,
  ocr_provider: 'disabled',
  ocr_languages: ['eng'],
  max_upload_bytes: 10 * 1024 * 1024,
  allowed_mime_types: ['application/pdf', 'image/png', 'image/jpeg'],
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

test.describe('VEER AI Phase 4 Documents E2E, Responsive & Accessibility', () => {
  test('enforces consent gate, uploads PDF to quarantine, blocks download, deletes cleanly, and passes WCAG 2.2 AA', async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on('pageerror', (err) => errors.push(err.message));

    const docs: Array<Record<string, unknown>> = [];
    let consentGranted = false;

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
    await page.route('**/api/v1/documents/capabilities', (route) =>
      route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify(CAPS) }),
    );
    await page.route('**/api/v1/users/me/consents', (route) =>
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify(
          consentGranted
            ? [
                {
                  id: 'c1',
                  consent_type: 'health_data_notice',
                  policy_version: '1.0.0',
                  granted: true,
                  source: 'web',
                  recorded_at: '2026-12-31T08:00:00Z',
                },
              ]
            : [],
        ),
      }),
    );
    await page.route('**/api/v1/documents?**', (route) =>
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          items: docs,
          total: docs.length,
          page: 1,
          page_size: 10,
          total_pages: 1,
        }),
      }),
    );
    await page.route('**/api/v1/documents', (route) => {
      if (route.request().method() === 'POST') {
        const created = {
          id: 'e2e-doc-1',
          original_filename: 'lab_panel.pdf',
          content_type: 'application/pdf',
          byte_size: 256,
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
        return route.fulfill({
          status: 201,
          contentType: 'application/json',
          body: JSON.stringify(created),
        });
      }
      return route.continue();
    });
    await page.route('**/api/v1/documents/e2e-doc-1', (route) => {
      if (route.request().method() === 'DELETE') {
        docs.splice(0, docs.length);
        return route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({ message: 'Document deleted.' }),
        });
      }
      return route.continue();
    });

    // 1. Without consent: upload disabled & honest alert shown
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto('/documents');
    await expect(page.getByText(/future health data notice required before upload/i)).toBeVisible();
    await expect(page.getByRole('button', { name: /upload to quarantine/i })).toBeDisabled();
    await assertAxe(page, '/documents (consent gate)');

    // 2. With consent: upload PDF -> quarantined row -> download disabled -> 320px overflow check
    consentGranted = true;
    await page.goto('/documents');
    await page.setInputFiles('#veer-doc-file', {
      name: 'lab_panel.pdf',
      mimeType: 'application/pdf',
      buffer: Buffer.from('%PDF-1.7\n% e2e sample\n'),
    });
    await page.getByRole('button', { name: /upload to quarantine/i }).click();
    await expect(page.getByText('lab_panel.pdf', { exact: true })).toBeVisible();
    await expect(page.getByRole('button', { name: /^download$/i })).toBeDisabled();
    await assertAxe(page, '/documents (populated table)');

    await page.setViewportSize({ width: 320, height: 640 });
    const overflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
    );
    expect(overflow, 'Horizontal overflow on /documents @ 320x640').toBe(false);

    // 3. Delete confirmation dialog + axe scan + cleanup
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.getByRole('button', { name: /delete lab_panel\.pdf/i }).click();
    await expect(page.getByRole('alertdialog')).toBeVisible();
    await assertAxe(page, '/documents (delete dialog)');
    await page.getByRole('button', { name: /delete document/i }).click();
    await expect(page.getByText(/no documents uploaded yet/i)).toBeVisible();

    expect(errors).toEqual([]);
  });
});
