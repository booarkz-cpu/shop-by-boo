import {expect, test, type Page} from '@playwright/test';
import {captureDocumentation} from './documentation-capture';

// v28.62.0 (stage 6): System Control Center — «Состояние системы» lists every part and opens its section.
async function signIn(page: Page) {
  await page.goto('/');
  await page.locator('input[type="email"]').fill('browser@example.test');
  await page.locator('input[type="password"]').fill('browser-only-password');
  await page.locator('form button[type="submit"]').click();
  await expect(page.locator('.hub-card').first()).toBeVisible();
}

const PARTS = ['backend', 'frontend', 'database', 'migrations', 'redis', 'remnawave', 'nodes', 'caddy', 'tls', 'payments', 'jobs', 'backup', 'telegram', 'updates'];

test('system status shows every part with a reason and opens the section that manages it', async ({page}) => {
  test.setTimeout(60_000);
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await signIn(page);
  await page.locator('.sidebar').getByRole('button', {name: /Состояние системы/}).click();
  const status = page.locator('[data-system-status]');
  await expect(status.locator('[data-check]')).toHaveCount(PARTS.length, {timeout: 20_000});
  for (const key of PARTS) await expect(status.locator(`[data-check="${key}"] small`)).not.toBeEmpty();
  await expect(status.locator('[data-check="database"]')).toHaveAttribute('data-status', 'ok');
  // The browser test stand has no Remnawave panel: the check says so instead of failing.
  await expect(status.locator('[data-check="remnawave"]')).toHaveAttribute('data-status', 'off');
  await expect(status.locator('[data-check="remnawave"]')).toContainText('REMNAWAVE_URL');
  await status.getByRole('button', {name: 'Проверить снова'}).click();
  await expect(status.locator('[data-check]')).toHaveCount(PARTS.length, {timeout: 20_000});
  await status.locator('[data-check="backup"]').getByRole('button', {name: 'Резервные копии'}).click();
  await expect(page.getByRole('heading', {level: 1, name: 'Резервные копии'})).toBeVisible();
});


test('Ukrainian system status announces state and supports keyboard retry and navigation', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'uk'));
  const requests: string[] = [];
  let checksAvailable = false;
  await page.route('**/api/admin/health/summary', route => {
    requests.push(route.request().method());
    return route.fulfill({json: checksAvailable ? {
      status: 'attention', incident_mode: true, payments_paused: false,
      checked_at: '2027-01-02T00:01:02+00:00',
      checks: [
        {key: 'database', name: 'PostgreSQL', status: 'ok', detail: 'Отвечает на запросы.', tab: 'operations', latency_ms: 0},
        {key: 'backup', name: 'Резервные копии', status: 'warn', detail: 'Нет данных', tab: 'backups'},
        {key: 'redis', name: 'Redis', status: 'error', detail: 'REDIS_URL не заданий.', tab: 'operations'},
      ],
    } : {checks: []}});
  });
  await signIn(page);
  await page.evaluate(() => { location.hash = '#health'; });
  const status = page.getByRole('region', {name: 'Стан системи'});
  await expect(status.getByText('Перевірок немає', {exact: true})).toBeVisible();
  await expect(status).toContainText('Режим інциденту: даних немає');
  checksAvailable = true;
  await status.getByRole('button', {name: 'Повторити', exact: true}).press('Enter');
  await expect(status.getByText('Працює, але дещо потребує перевірки', {exact: true})).toBeVisible();
  await expect(status.locator('[data-check="database"]')).toContainText(/у нормі.*0\s*мс/);
  const backup = status.locator('[data-check="backup"]');
  await expect(backup).toContainText('потребує уваги');
  await expect(backup.locator('small')).toHaveText('Нет данных');
  await expect(status.locator('[data-check="redis"]')).toContainText('помилка');
  await expect(status).toContainText('Режим інциденту: увімкнено');
  await expect(status).toContainText('Платежі: приймаються');
  await expect(status.locator('time')).toHaveAttribute('datetime', '2027-01-02T00:01:02.000Z');
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(391);
  await captureDocumentation(page, 'admin/system-status-uk.png', status);
  await page.getByRole('button', {name: 'Вибрати мову', exact: true}).press('Enter');
  await page.getByRole('menuitemradio', {name: 'English', exact: true}).press('Enter');
  const english = page.getByRole('region', {name: 'System health'});
  await expect(english.getByText('Some checks need attention', {exact: true})).toBeVisible();
  await expect(english.locator('[data-check="database"]')).toContainText(/healthy.*0\s*ms/);
  await expect(english.locator('[data-check="backup"] small')).toHaveText('Нет данных');
  await page.getByRole('button', {name: 'Choose language', exact: true}).press('Enter');
  await page.getByRole('menuitemradio', {name: 'Українська (частково)', exact: true}).press('Enter');
  await backup.getByRole('button', {name: 'Резервні копії', exact: true}).press('Enter');
  await expect(page.getByRole('heading', {level: 1, name: 'Резервні копії'})).toBeVisible();
  expect(requests).toEqual(['GET', 'GET']);
});
