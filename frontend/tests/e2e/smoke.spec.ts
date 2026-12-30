import { expect, test } from '@playwright/test';

test.describe('VEER AI Phase 1 browser smoke tests', () => {
  test('landing page renders cleanly on desktop without overflow or page errors', async ({ page }) => {
    const pageErrors: string[] = [];
    page.on('pageerror', (err) => pageErrors.push(err.message));

    // Mock API endpoints for isolated static-build smoke test.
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

    await page.goto('/');
    await expect(page.getByRole('heading', { name: /secure foundations/i })).toBeVisible();
    await expect(page.getByLabel(/medical information disclaimer/i)).toBeVisible();
    await expect(page.getByText(/API v0.1.0 online/i)).toBeVisible();

    const hasOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
    );
    expect(hasOverflow).toBe(false);
    expect(pageErrors).toEqual([]);
  });

  test('navigates between login, register, and 404 routes on mobile viewport', async ({ page }) => {
    const pageErrors: string[] = [];
    page.on('pageerror', (err) => pageErrors.push(err.message));

    await page.setViewportSize({ width: 390, height: 844 });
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
      route.fulfill({ status: 503, contentType: 'application/json', body: '{}' }),
    );

    await page.goto('/login');
    await expect(page.getByRole('heading', { name: /sign in to veer ai/i })).toBeVisible();
    await page.getByRole('link', { name: /create one/i }).click();
    await expect(page.getByRole('heading', { name: /create your veer ai account/i })).toBeVisible();

    const hasOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
    );
    expect(hasOverflow).toBe(false);

    await page.goto('/unknown-page');
    await expect(page.getByRole('heading', { name: /page not found/i })).toBeVisible();
    expect(pageErrors).toEqual([]);
  });
});
