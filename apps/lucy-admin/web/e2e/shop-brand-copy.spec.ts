import {expect, test} from '@playwright/test';

test('shop description and maintenance notice follow the selected cabinet language', async ({page}) => {
  const config = await page.request.get('/api/public/config');
  expect(config.ok()).toBeTruthy();
  const {brand} = await config.json();
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/cabinet/');
  for (const locale of ['ru', 'en', 'uk']) {
    await expect(page.locator('html')).toHaveAttribute('lang', locale);
    await expect(page.locator('.hero p')).toHaveText(brand.short[locale]);
    await page.locator('.lang-btn').click();
  }
  await page.getByLabel('Электронная почта').fill('customer@example.test');
  await page.getByLabel('Пароль').fill('customer-browser-password');
  await page.locator('form').getByRole('button', {name: 'Войти', exact: true}).click();
  await expect(page.getByRole('region', {name: 'Статус подписки'})).toBeVisible();

  // A 503 may carry newer operator copy than the configuration read at sign-in.
  const notice = {ru: 'Люси обновляет магазин.', en: 'Lusi is updating the shop.', uk: 'Люсі оновлює магазин.'};
  await page.route('**/api/me/partner', route => route.fulfill({
    status: 503, json: {detail: 'Service is in maintenance mode', message: notice},
  }));
  await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: /Партнёрский кабинет/}).click();
  for (const locale of ['ru', 'en', 'uk'] as const) {
    await expect(page.locator('[data-sticker="maintenance"] p')).toHaveText(notice[locale]);
    await page.locator('.lang-btn').click();
  }
});

test('owner cabinet text takes precedence over deployment copy while other languages retain it', async ({page}) => {
  const config = await page.request.get('/api/public/config');
  const {brand} = await config.json();
  await page.route('**/api/public/cabinet-texts', route => route.fulfill({
    json: {ru: {'Безопасный доступ к сети': 'Описание владельца магазина'}},
  }));
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/cabinet/');
  await expect(page.locator('.hero p')).toHaveText('Описание владельца магазина');
  await page.locator('.lang-btn').click();
  await expect(page.locator('.hero p')).toHaveText(brand.short.en);
});
