import { expect, test } from '@playwright/test';

/**
 * Reference Playwright TypeScript spec demonstrating [REQ-###][TC-###]
 * traceability tagging aligned with Quality-app-skill.
 *
 * Run against a target TaskBoard server:
 *   APP_BASE_URL=http://127.0.0.1:3000 npx playwright test
 */
test.describe('TaskBoard API & UI Traceability Examples', () => {
  test('[REQ-001][TC-001] creates a task with valid title and returns HTTP 201', async ({ request }) => {
    const title = `Smoke task ${Date.now()}`;
    const response = await request.post('/api/tasks', {
      data: { title },
    });

    expect(response.status()).toBe(201);
    const body = await response.json();
    expect(body.id).toBeTruthy();
    expect(body.title).toBe(title);
    expect(body.status).toBe('todo');
  });

  test('[REQ-001][TC-003] rejects task title exceeding 120-character boundary', async ({ request }) => {
    const validRes = await request.post('/api/tasks', {
      data: { title: 'a'.repeat(120) },
    });
    expect(validRes.status()).toBe(201);

    const invalidRes = await request.post('/api/tasks', {
      data: { title: 'a'.repeat(121) },
    });
    expect(invalidRes.status()).toBe(400);
    const errorBody = await invalidRes.json();
    expect(String(errorBody.error ?? '')).toMatch(/title/i);
  });

  test('[REQ-002][TC-005] rejects unauthenticated read of task list with HTTP 401', async ({ playwright }) => {
    const anon = await playwright.request.newContext({
      baseURL: process.env.APP_BASE_URL ?? 'http://127.0.0.1:3000',
    });
    const response = await anon.get('/api/tasks');
    expect(response.status()).toBe(401);
    await anon.dispose();
  });

  test('[REQ-010][TC-021] exposes keyboard-accessible create form with visible label', async ({ page }) => {
    await page.goto('/board');
    const titleInput = page.getByLabel(/task title/i);
    await expect(titleInput).toBeVisible();
    await titleInput.focus();
    await expect(titleInput).toBeFocused();
    await page.keyboard.type('Keyboard reachable task');
    await page.getByRole('button', { name: /create task/i }).click();
    await expect(page.getByText('Keyboard reachable task')).toBeVisible();
  });
});
