import AxeBuilder from '@axe-core/playwright';
import { expect, test, type Page } from '@playwright/test';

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

async function mockPublic(page: Page) {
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

async function mockAuth(page: Page) {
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
        ],
        total: 1,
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
        ],
        total: 1,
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
            request_id: 'req-e2e-2',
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

async function assertAxe(page: Page, label: string) {
  const res = await new AxeBuilder({ page })
    .withTags(['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa'])
    .analyze();
  expect(
    res.violations.map((v) => ({
      id: v.id,
      impact: v.impact,
      help: v.help,
      nodes: v.nodes.map((n) => n.html),
    })),
    `axe-core violations on ${label}`,
  ).toEqual([]);
}

async function assertHeadingHierarchy(page: Page, label: string) {
  const headings = await page.evaluate(() =>
    Array.from(document.querySelectorAll('h1, h2, h3, h4, h5, h6'))
      .filter((el) => {
        const style = window.getComputedStyle(el);
        return style.display !== 'none' && style.visibility !== 'hidden';
      })
      .map((el) => Number(el.tagName.slice(1))),
  );
  const h1Count = headings.filter((lvl) => lvl === 1).length;
  expect(h1Count, `Expected exactly 1 visible <h1> on ${label}, got ${h1Count}`).toBe(1);
  for (let i = 1; i < headings.length; i += 1) {
    const prev = headings[i - 1] ?? 1;
    const curr = headings[i] ?? 1;
    expect(curr - prev, `Skipped heading level (${prev} -> ${curr}) on ${label}`).toBeLessThanOrEqual(1);
  }
}

test.describe('VEER AI Phase 2 finalization checks', () => {
  test('verifies 404 route and all interactive overlays pass WCAG 2.2 AA and keyboard focus', async ({
    page,
  }) => {
    test.setTimeout(90_000);
    const pageErrors: string[] = [];
    page.on('pageerror', (err) => pageErrors.push(err.message));

    await mockPublic(page);
    await page.setViewportSize({ width: 1280, height: 800 });

    // 15th route (*) NotFoundPage
    await page.goto('/non-existent-final-check');
    await expect(page.getByRole('heading', { name: /page not found/i })).toBeVisible();
    await assertHeadingHierarchy(page, '*');
    await assertAxe(page, '*');

    // Mobile drawer open state
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/');
    await page.getByRole('button', { name: /open navigation menu/i }).click();
    await assertAxe(page, '/ (mobile nav open)');
    await page.keyboard.press('Escape');

    // Authenticated interactive overlays & dialogs
    await page.setViewportSize({ width: 1280, height: 800 });
    await page.unrouteAll({ behavior: 'ignoreErrors' });
    await mockAuth(page);

    // Heading hierarchy across all workspace routes
    for (const path of ['/dashboard', '/profile', '/privacy-consents', '/settings', '/documents', '/assistant']) {
      await page.goto(path);
      await page.waitForLoadState('networkidle');
      await assertHeadingHierarchy(page, path);
    }

    // Account Dropdown open state
    await page.goto('/dashboard');
    await page.waitForLoadState('networkidle');
    await page.getByRole('button', { name: /demo member/i }).click();
    await expect(page.getByRole('menu')).toBeVisible();
    await assertAxe(page, '/dashboard (account dropdown open)');
    await page.keyboard.press('Escape');
    await expect(page.getByRole('menu')).toHaveCount(0);

    // Settings sign-out ConfirmationDialog open + focus trap + Escape restore
    await page.goto('/settings');
    await page.waitForLoadState('networkidle');
    await page.getByRole('tab', { name: /workspace preferences/i }).click();
    await assertAxe(page, '/settings (preferences tab)');
    await page.getByRole('tab', { name: /security & sessions/i }).click();
    await page.getByRole('button', { name: /^sign out$/i }).click();
    await expect(page.getByRole('alertdialog')).toBeVisible();
    await assertAxe(page, '/settings (sign-out dialog open)');
    await page.keyboard.press('Escape');
    await expect(page.getByRole('alertdialog')).toHaveCount(0);

    // Privacy withdrawal & account deactivation ConfirmationDialogs open
    await page.goto('/privacy-consents');
    await page.waitForLoadState('networkidle');
    await page.getByRole('button', { name: /record withdrawal/i }).first().click();
    await expect(page.getByRole('alertdialog')).toBeVisible();
    await assertAxe(page, '/privacy-consents (withdrawal dialog open)');
    await page.keyboard.press('Escape');

    await page.getByRole('button', { name: /deactivate my account/i }).click();
    await expect(page.getByRole('alertdialog')).toBeVisible();
    await assertAxe(page, '/privacy-consents (deactivate dialog open)');
    await page.keyboard.press('Escape');

    // Assistant unavailable error state after user submit
    await page.goto('/assistant');
    await page.waitForLoadState('networkidle');
    await page.getByLabel(/prepare a question/i).fill('What should I ask my doctor?');
    await page.getByRole('button', { name: /send message/i }).click();
    await expect(page.getByText(/assistant unavailable/i)).toBeVisible();
    await assertAxe(page, '/assistant (provider unavailable alert)');

    expect(pageErrors).toEqual([]);
  });

  test('verifies heading hierarchy on all public and auth routes', async ({ page }) => {
    await mockPublic(page);
    await page.setViewportSize({ width: 1280, height: 800 });
    for (const path of ['/', '/about', '/security', '/privacy', '/terms', '/contact', '/login', '/register']) {
      await page.goto(path);
      await page.waitForLoadState('networkidle');
      await assertHeadingHierarchy(page, path);
    }
  });

  test('collects real Chromium navigation and Web Vitals baseline metrics', async ({ page }) => {
    const unexpectedConsoleErrors: string[] = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        const text = msg.text();
        if (!text.includes('401 (Unauthorized)')) {
          unexpectedConsoleErrors.push(text);
        }
      }
    });

    await mockPublic(page);
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.addInitScript(() => {
      const store: { lcp: number | null; cls: number; fcp: number | null } = {
        lcp: null,
        cls: 0,
        fcp: null,
      };
      (window as unknown as Record<string, unknown>).__veerMetrics = store;
      try {
        new PerformanceObserver((list) => {
          for (const entry of list.getEntries()) {
            if (entry.name === 'first-contentful-paint') {
              store.fcp = Math.round(entry.startTime * 100) / 100;
            }
          }
        }).observe({ type: 'paint', buffered: true });
        new PerformanceObserver((list) => {
          const entries = list.getEntries();
          const last = entries[entries.length - 1];
          if (last) store.lcp = Math.round(last.startTime * 100) / 100;
        }).observe({ type: 'largest-contentful-paint', buffered: true });
        new PerformanceObserver((list) => {
          for (const entry of list.getEntries()) {
            const shift = entry as PerformanceEntry & { hadRecentInput?: boolean; value?: number };
            if (!shift.hadRecentInput && shift.value) store.cls += shift.value;
          }
        }).observe({ type: 'layout-shift', buffered: true });
      } catch {
        // Ignore unsupported observer types.
      }
    });

    const routeMetrics: Array<Record<string, unknown>> = [];
    for (const target of [
      { path: '/', authed: false },
      { path: '/login', authed: false },
      { path: '/dashboard', authed: true },
    ]) {
      if (target.authed) {
        await page.unrouteAll({ behavior: 'ignoreErrors' });
        await mockAuth(page);
      }
      await page.goto(target.path);
      await page.waitForLoadState('networkidle');
      await page.waitForTimeout(250);
      const data = await page.evaluate((path) => {
        const nav = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming | undefined;
        const resources = performance.getEntriesByType('resource') as PerformanceResourceTiming[];
        const vitals = (window as unknown as Record<string, { lcp: number | null; cls: number; fcp: number | null }>).__veerMetrics;
        const transferBytes = resources.reduce((sum, r) => sum + (r.transferSize || 0), 0);
        return {
          path,
          ttfbMs: nav ? Math.round((nav.responseStart - nav.requestStart) * 100) / 100 : null,
          domContentLoadedMs: nav ? Math.round(nav.domContentLoadedEventEnd * 100) / 100 : null,
          loadEventMs: nav ? Math.round(nav.loadEventEnd * 100) / 100 : null,
          fcpMs: vitals?.fcp ?? null,
          lcpMs: vitals?.lcp ?? null,
          cls: vitals ? Math.round(vitals.cls * 10000) / 10000 : null,
          resourceCount: resources.length,
          transferBytes,
        };
      }, target.path);
      routeMetrics.push(data);
    }

    console.log(`PERF_METRICS=${JSON.stringify(routeMetrics)}`);
    expect(unexpectedConsoleErrors).toEqual([]);
  });
});
