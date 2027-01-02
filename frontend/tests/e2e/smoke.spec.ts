import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';

const VIEWPORTS = [
  { width: 1440, height: 900 },
  { width: 1280, height: 800 },
  { width: 1024, height: 768 },
  { width: 768, height: 1024 },
  { width: 390, height: 844 },
  { width: 375, height: 812 },
  { width: 320, height: 640 },
] as const;

const MOCK_USER = {
  id: '11111111-1111-1111-1111-111111111111',
  email: 'member@example.com',
  is_active: true,
  is_verified: false,
  role: 'user',
  last_login_at: '2026-12-30T10:00:00Z',
  created_at: '2026-12-30T09:00:00Z',
  profile: {
    display_name: 'Demo Member',
    preferred_language: 'en',
    timezone: 'UTC',
    updated_at: '2026-12-30T09:00:00Z',
  },
};

async function mockPublicApi(page: Page) {
  await page.route('**/api/v1/auth/me', (route) =>
    route.fulfill({
      status: 401,
      contentType: 'application/json',
      body: JSON.stringify({
        error: { code: 'unauthorized', message: 'Authentication required.', request_id: null },
      }),
    }),
  );
  await page.route('**/api/v1/health', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        status: 'ok',
        service: 'VEER AI',
        version: '0.1.0',
        environment: 'test',
        timestamp: new Date().toISOString(),
      }),
    }),
  );
  await page.route('**/api/v1/ready', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        status: 'ready',
        service: 'VEER AI',
        version: '0.1.0',
        checks: { database: 'ok', ai_provider: 'disabled_phase_1' },
        timestamp: new Date().toISOString(),
      }),
    }),
  );
}

async function mockAuthenticatedApi(page: Page) {
  await page.route('**/api/v1/auth/me', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify(MOCK_USER),
    }),
  );
  await page.route('**/api/v1/users/me/consents', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify([
        {
          id: 'c1',
          consent_type: 'terms_of_service',
          policy_version: '1.0.0',
          granted: true,
          source: 'web',
          recorded_at: '2026-12-30T09:00:00Z',
        },
        {
          id: 'c2',
          consent_type: 'privacy_policy',
          policy_version: '1.0.0',
          granted: true,
          source: 'web',
          recorded_at: '2026-12-30T09:00:00Z',
        },
        {
          id: 'c3',
          consent_type: 'ai_disclaimer',
          policy_version: '1.0.0',
          granted: true,
          source: 'web',
          recorded_at: '2026-12-30T09:00:00Z',
        },
      ]),
    }),
  );
  await page.route('**/api/v1/users/me/consents/history**', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        items: [
          {
            id: 'c1',
            consent_type: 'terms_of_service',
            policy_version: '1.0.0',
            granted: true,
            source: 'web',
            recorded_at: '2026-12-30T09:00:00Z',
          },
          {
            id: 'c2',
            consent_type: 'privacy_policy',
            policy_version: '1.0.0',
            granted: true,
            source: 'web',
            recorded_at: '2026-12-30T09:00:00Z',
          },
        ],
        total: 2,
        page: 1,
        page_size: 8,
        total_pages: 1,
      }),
    }),
  );
  await page.route('**/api/v1/auth/sessions**', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        items: [
          {
            id: 's1',
            is_current: true,
            user_agent: 'Playwright Chromium',
            created_at: '2026-12-30T09:00:00Z',
            last_seen_at: '2026-12-30T10:00:00Z',
            expires_at: '2026-12-31T09:00:00Z',
            idle_expires_at: '2026-12-30T12:00:00Z',
            revoked_at: null,
            revocation_reason: null,
          },
          {
            id: 's2',
            is_current: false,
            user_agent: 'Mobile Browser',
            created_at: '2026-12-29T09:00:00Z',
            last_seen_at: '2026-12-29T11:00:00Z',
            expires_at: '2026-12-31T09:00:00Z',
            idle_expires_at: '2026-12-30T12:00:00Z',
            revoked_at: null,
            revocation_reason: null,
          },
        ],
        total: 2,
        page: 1,
        page_size: 20,
        total_pages: 1,
      }),
    }),
  );
  await page.route('**/api/v1/users/me/activity**', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        items: [
          {
            id: 'a1',
            event_type: 'auth.login',
            outcome: 'success',
            request_id: 'req-e2e-1',
            metadata: {},
            occurred_at: '2026-12-30T10:00:00Z',
          },
        ],
        total: 1,
        page: 1,
        page_size: 5,
        total_pages: 1,
      }),
    }),
  );
  await page.route('**/api/v1/users/me/preferences', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        date_format: 'YYYY-MM-DD',
        theme: 'system',
        reading_density: 'comfortable',
        email_security_alerts: true,
        email_product_updates: false,
        reduce_motion: false,
        compact_sidebar: false,
        dashboard_show_activity: true,
        dashboard_show_consent_summary: true,
        updated_at: '2026-12-30T09:00:00Z',
      }),
    }),
  );
  await page.route('**/api/v1/documents/capabilities', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({
        storage_backend: 'local',
        storage_encrypted: false,
        malware_scanner_provider: 'disabled',
        malware_scan_required: true,
        ocr_provider: 'disabled',
        ocr_languages: ['eng'],
        max_upload_bytes: 10485760,
        allowed_mime_types: ['application/pdf', 'image/png', 'image/jpeg'],
      }),
    }),
  );
  await page.route('**/api/v1/documents?**', (route) =>
    route.fulfill({
      status: 200,
      contentType: 'application/json',
      body: JSON.stringify({ items: [], total: 0, page: 1, page_size: 10, total_pages: 1 }),
    }),
  );
}

async function assertNoOverflow(page: Page, context: string) {
  const overflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  );
  expect(overflow, `Horizontal overflow detected on ${context}`).toBe(false);
}

async function assertAxeClean(page: Page, routeLabel: string) {
  const results = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
    .analyze();
  expect(
    results.violations.map((v) => ({
      id: v.id,
      impact: v.impact,
      help: v.help,
      nodes: v.nodes.map((n) => n.html),
    })),
    `Accessibility violations on ${routeLabel}`,
  ).toEqual([]);
}

test.describe('VEER AI Phase 2 E2E, Responsive & Accessibility Verification', () => {
  test('public landing page has zero horizontal overflow across all 7 required viewports', async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on('pageerror', (err) => errors.push(err.message));
    await mockPublicApi(page);

    for (const vp of VIEWPORTS) {
      await page.setViewportSize(vp);
      await page.goto('/');
      await expect(
        page.getByRole('heading', {
          name: /transforming healthcare information into intelligent insights/i,
        }),
      ).toBeVisible();
      await assertNoOverflow(page, `/ @ ${vp.width}x${vp.height}`);
    }
    expect(errors).toEqual([]);
  });

  test('authenticated workspace pages render cleanly across desktop, tablet, and narrow mobile', async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on('pageerror', (err) => errors.push(err.message));
    await mockAuthenticatedApi(page);

    const routes = [
      { path: '/dashboard', heading: /welcome, demo member/i },
      { path: '/profile', heading: /^profile$/i },
      { path: '/privacy-consents', heading: /privacy & consents/i },
      { path: '/settings', heading: /^settings$/i },
      { path: '/documents', heading: /document workspace/i },
      { path: '/assistant', heading: /ai assistant workspace/i },
    ];

    for (const vp of [
      { width: 1440, height: 900 },
      { width: 1024, height: 768 },
      { width: 768, height: 1024 },
      { width: 320, height: 640 },
    ]) {
      await page.setViewportSize(vp);
      for (const route of routes) {
        await page.goto(route.path);
        await expect(page.getByRole('heading', { name: route.heading })).toBeVisible();
        await assertNoOverflow(page, `${route.path} @ ${vp.width}x${vp.height}`);
      }
    }

    expect(errors).toEqual([]);
  });

  test('passes automated WCAG 2.2 AA axe-core scans on critical public and workspace pages', async ({
    page,
  }) => {
    test.setTimeout(90_000);
    await page.setViewportSize({ width: 1280, height: 800 });
    await mockPublicApi(page);

    for (const path of ['/', '/about', '/security', '/privacy', '/terms', '/contact', '/login', '/register']) {
      await page.goto(path);
      await page.waitForLoadState('networkidle');
      await assertAxeClean(page, path);
    }

    await page.unrouteAll({ behavior: 'ignoreErrors' });
    await mockAuthenticatedApi(page);

    for (const path of ['/dashboard', '/profile', '/privacy-consents', '/settings', '/documents', '/assistant']) {
      await page.goto(path);
      await page.waitForLoadState('networkidle');
      await assertAxeClean(page, path);
    }
  });

  test('supports keyboard skip link, FAQ accordion, mobile menu, and 404 recovery', async ({
    page,
  }) => {
    await mockPublicApi(page);
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/');

    // Keyboard skip link receives focus on Tab.
    await page.keyboard.press('Tab');
    await expect(page.getByRole('link', { name: /skip to main content/i })).toBeFocused();

    // Mobile menu opens and closes cleanly on Escape.
    await page.getByRole('button', { name: /open navigation menu/i }).click();
    await expect(page.getByRole('banner').getByRole('link', { name: /^about$/i })).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(page.getByRole('button', { name: /open navigation menu/i })).toBeVisible();

    // FAQ accordion toggles with click/keyboard.
    const secondFaq = page.getByRole('button', {
      name: /can veer ai diagnose conditions/i,
    });
    await secondFaq.click();
    await expect(secondFaq).toHaveAttribute('aria-expanded', 'true');

    // Unknown route renders 404 cleanly.
    await page.goto('/does-not-exist');
    await expect(page.getByRole('heading', { name: /page not found/i })).toBeVisible();
  });
});
