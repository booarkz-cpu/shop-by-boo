import {expect, test} from '@playwright/test';
import {captureDocumentation} from './documentation-capture';

const status = {
  providers: {
    fcm: {configured: false, project_id: null},
    apns: {configured: true, bundle_id: 'test.example.app', environment: 'sandbox'},
  },
  devices: {android: 0, ios: 12345},
  deliveries_24h: {sent: 12345, queued: 10, sending: 2, failed: 2, skipped: 3, expired: 7},
  revoked_7d: {invalid_token: 2, upstream_reason: 1},
  top_errors_24h: [{error: 'Ошибка', count: 2}],
};

test('push diagnostics announces loading, delivery and failures in the selected language', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.addInitScript(() => {
    localStorage.setItem('rw_lang', 'uk');
    localStorage.setItem('rw_theme', 'dark');
  });
  const requests: string[] = [];
  let response = {json: status};
  let releaseResponse!: () => void;
  const responseReady = new Promise<void>(resolve => { releaseResponse = resolve; });
  await page.route('**/api/admin/push/status', async route => {
    requests.push(route.request().method());
    await responseReady;
    await route.fulfill(response);
  });
  await page.goto('/');
  await page.locator('input[type="email"]').fill('browser@example.test');
  await page.locator('input[type="password"]').fill('browser-only-password');
  await page.locator('form button[type="submit"]').click();
  await expect(page.locator('.hub-card').first()).toBeVisible();
  await page.evaluate(() => { location.hash = '#notifications'; });
  const panel = page.getByRole('region', {name: 'Push-сповіщення'});
  await expect(panel).toBeVisible();
  await expect(panel.getByRole('status')).toHaveText('Завантажуємо діагностику push-сповіщень…');
  await expect(panel.locator('[aria-busy="true"]')).toBeVisible();
  releaseResponse();

  const delivery = panel.getByRole('group', {name: 'Доставка за 24 години'});
  await expect(delivery).toContainText('Доставлено: ' + new Intl.NumberFormat('uk-UA').format(12345));
  await expect(delivery).toContainText('Помилка: 2');
  await expect(panel).toContainText('FCM_PROJECT_ID не задано');
  await expect(panel.getByText('Налаштовано', {exact: true})).toBeVisible();
  await expect(panel.getByText('Не налаштовано', {exact: true})).toBeVisible();
  await expect(panel).toContainText('Android 0');
  await expect(panel).toContainText('токен недійсний — 2, upstream_reason — 1');
  await expect(panel.getByRole('list', {name: 'Помилки доставки за 24 години'}).locator('code')).toHaveText('Ошибка');
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(391);
  await captureDocumentation(page, 'admin/push-status-uk.png', panel);

  const badges = panel.locator('.ui-badge');
  await expect(badges).toHaveCount(8);
  const themeSwitch = page.getByRole('button', {name: 'Змінити тему', exact: true});
  for (const [theme, item] of [['light', 'Світла'], ['dark', 'Темна']] as const) {
    await themeSwitch.press('Enter');
    await page.getByRole('menuitemradio', {name: item, exact: true}).press('Enter');
    await expect(page.locator('html')).toHaveAttribute('data-theme', theme);
    await expect.poll(() => badges.evaluateAll(elements =>
      elements.every(badge => getComputedStyle(badge).color === getComputedStyle(document.body).color),
    )).toBe(true);
  }

  await page.getByRole('button', {name: 'Вибрати мову', exact: true}).press('Enter');
  await page.getByRole('menuitemradio', {name: 'English', exact: true}).press('Enter');
  const english = page.getByRole('region', {name: 'Push notifications'});
  await expect(english.getByRole('group', {name: 'Delivery in the last 24 hours'})).toContainText('Delivered: 12,345');
  await expect(english.locator('code')).toHaveText('Ошибка');
  await page.getByRole('button', {name: 'Choose language', exact: true}).press('Enter');
  await page.getByRole('menuitemradio', {name: 'Русский', exact: true}).press('Enter');
  await expect(page.getByRole('region', {name: 'Push-уведомления'})).toContainText('Не настроен');

  response = {json: {...status, deliveries_24h: {}, revoked_7d: {}, top_errors_24h: []}};
  await page.getByRole('button', {name: 'Выбрать язык', exact: true}).press('Enter');
  await page.getByRole('menuitemradio', {name: 'Українська (частково)', exact: true}).press('Enter');
  await page.getByRole('button', {name: 'Оновити', exact: true}).press('Enter');
  await expect(page.getByRole('group', {name: 'Доставка за 24 години'})).toHaveText('За 24 години надсилань не було');
  await expect(page.locator('.push-errors')).toHaveCount(0);

  await page.route('**/api/admin/push/status', route => {
    requests.push(route.request().method());
    return route.fulfill({status: 503, json: {detail: 'fixture diagnostic'}});
  });
  await page.getByRole('button', {name: 'Оновити', exact: true}).press('Enter');
  const unavailable = page.getByRole('region', {name: 'Push-сповіщення'});
  await expect(unavailable.getByRole('status')).toContainText('Не вдалося завантажити діагностику push-сповіщень.');
  expect(new Set(requests)).toEqual(new Set(['GET']));
});
