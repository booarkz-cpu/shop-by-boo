import {expect, test} from '@playwright/test';

test('shop description and maintenance notice follow the selected cabinet language', async ({page}) => {
  const config = await page.request.get('/api/public/config');
  expect(config.ok()).toBeTruthy();
  const {brand} = await config.json();
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/cabinet/');
  for (const locale of ['ru', 'en', 'uk']) {
    await expect(page.locator('html')).toHaveAttribute('lang', locale);
    await expect(page.locator('.brand-tagline')).toHaveText(brand.tagline[locale]);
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

test('Mini App shows its subtitle without other content and localizes only the default', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.addInitScript(() => {
    localStorage.setItem('rw_lang', 'ru');
    (window as any).Telegram = {WebApp: {initData: 'query_id=browser-test', version: '8.0'}};
  });
  await page.route('**/api/auth/telegram', route => route.fulfill({status: 401, json: {detail: 'Test session'}}));
  const {brand, miniapp} = await (await page.request.get('/api/public/config')).json();
  expect(miniapp.subtitle).toBe(brand.tagline.ru);
  // The menu editor scenario can leave buttons in the shared fixture.
  let custom: string | undefined;
  await page.route('**/api/public/config', async route => {
    const response = await route.fetch();
    const config = await response.json();
    config.miniapp = {...config.miniapp, buttons: [], image: '', instructions: ''};
    if (custom !== undefined) {
      config.miniapp.subtitle = custom;
      config.miniapp.subtitle_is_default = false;
    }
    await route.fulfill({response, json: config});
  });
  await page.goto('/cabinet/');
  const subtitle = page.locator('.miniapp-extras h2');
  for (const locale of ['ru', 'en', 'uk']) {
    await expect(page.locator('html')).toHaveAttribute('lang', locale);
    await expect(subtitle).toBeVisible();
    await expect(subtitle).toHaveText(brand.tagline[locale]);
    await page.locator('.lang-btn').click();
  }
  custom = brand.tagline.ru;
  await page.reload();
  await expect(subtitle).toHaveText(custom);
  await page.locator('.lang-btn').click();
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  await expect(subtitle).toHaveText(custom);
  custom = '';
  await page.reload();
  await expect(page.locator('.hero p')).toHaveText(brand.short.ru);
  await expect(page.locator('.miniapp-extras')).toHaveCount(0);
});
