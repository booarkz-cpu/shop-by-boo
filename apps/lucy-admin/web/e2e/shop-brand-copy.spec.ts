import {miniAppOrigin, signedLaunch} from './miniapp-launch';
import {expect, test, type Page} from '@playwright/test';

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
    await expect(page.locator('.hero h1')).toHaveText(brand.headings.miniapp[locale]);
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

test('the shop heading adapts to width and language, preserving an explicit owner title', async ({page}) => {
  const {brand} = await (await page.request.get('/api/public/config')).json();
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/cabinet/');
  for (const locale of ['ru', 'en', 'uk']) {
    for (const width of [1280, 481, 480, 320]) {
      await page.setViewportSize({width, height: 800});
      const heading = page.locator('.hero h1');
      await expect(heading).toHaveAccessibleName(brand.headings[width > 480 ? 'full' : 'compact'][locale]);
      expect(await heading.evaluate(h => h.scrollWidth <= h.clientWidth)).toBe(true);
    }
    await page.locator('.lang-btn').click();
  }
  await page.route('**/api/public/config', async route => {
    const response = await route.fetch();
    const json = await response.json();
    delete json.brand.headings;
    await route.fulfill({response, json});
  });
  await page.reload();
  await page.locator('.lang-btn').click();
  await expect(page.locator('.hero h1')).toHaveText(brand.name.ru);
});

async function checkout(page: Page, routed = false, sandbox = false, mini = false) {
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.route('**/api/public/config', async route => {
    const response = await route.fetch();
    const json = await response.json();
    json.payments_sandbox = sandbox;
    json.payment_providers = ['yookassa', 'cryptobot'];
    json.payment_methods = routed ? [
      {key: 'sbp', title: 'СБП', providers: 1}, {key: 'card', title: 'Карта', providers: 2},
      {key: 'crypto', title: 'Криптовалюта', providers: 1},
    ] : [];
    json.yookassa_copy = {
      expires: Math.floor(Date.now() / 1000) + 600,
      all: {ru: 'СБП или «Мир»', en: 'SBP or Mir', uk: 'СБП або «Мир»'},
      sbp: {ru: 'Только СБП'}, card: {ru: 'Только «Мир»'},
    };
    await route.fulfill({response, json});
  });
  if (mini) {
    await page.setViewportSize({width: 390, height: 844});
    await page.addInitScript(initData => {
      (window as any).Telegram = {WebApp: {initData, version: '8.0'}};
    }, signedLaunch(0, 71039));
    await page.goto(miniAppOrigin + '/cabinet/');
    await expect(page.locator('html')).toHaveAttribute('data-surface', 'miniapp');
  } else {
    await page.goto('/cabinet/');
    await page.getByLabel('Электронная почта').fill('customer@example.test');
    await page.getByLabel('Пароль').fill('customer-browser-password');
    await page.locator('form').getByRole('button', {name: 'Войти', exact: true}).click();
  }
  await page.getByRole('region', {name: 'Статус подписки'}).getByRole('button', {name: 'Выбрать тариф'}).click();
  await expect(page.locator('.checkout-options')).toBeVisible();
}

test('YooKassa checkout text follows the provider and locale and expires on an open page', async ({page}) => {
  await page.clock.install();
  await checkout(page);
  const provider = page.getByLabel('Провайдер оплаты');
  await provider.selectOption('cryptobot');
  const note = page.locator('.yookassa-note');
  await expect(note).toHaveCount(0);
  await provider.selectOption('yookassa');
  for (const text of ['СБП или «Мир»', 'SBP or Mir', 'СБП або «Мир»']) {
    await expect(note).toHaveText(text);
    await page.locator('.lang-btn').click();
  }
  await page.clock.fastForward(601000);
  await expect(note).toHaveCount(0);
});

test('YooKassa method text excludes ambiguous routes and crypto', async ({page}) => {
  await checkout(page, true);
  const note = page.locator('.yookassa-note');
  await expect(note).toHaveText('Только СБП');
  for (const name of ['Карта', 'Криптовалюта']) {
    await page.getByRole('radio', {name, exact: true}).check();
    await expect(note).toHaveCount(0);
  }
});

test('YooKassa is not advertised in sandbox', async ({page}) => {
  await checkout(page, false, true);
  await page.getByLabel('Провайдер оплаты').selectOption('yookassa');
  await expect(page.locator('.yookassa-note')).toHaveCount(0);
});

test('wallet copy names only the selected YooKassa method', async ({page}) => {
  await page.route('**/api/app-config*', async route => {
    const response = await route.fetch();
    const json = await response.json();
    json.wallet.methods = ['bank_card', 'sbp', 'other'].map(id => ({
      id, title: id, icon: 'card', available: true, provider: 'yookassa', yookassa_method: id,
    }));
    await route.fulfill({response, json});
  });
  await checkout(page);
  await page.getByRole('button', {name: /Кошелёк/}).first().click();
  const note = page.locator('.yookassa-note');
  await expect(note).toHaveText('Только «Мир»');
  await page.locator('[data-method="sbp"]').click();
  await expect(note).toHaveText('Только СБП');
  await page.locator('[data-method="other"]').click();
  await expect(note).toHaveCount(0);
});

test('Mini App uses the same confirmation after signed Telegram login', async ({page}) => {
  await checkout(page, false, false, true);
  await page.getByLabel('Провайдер оплаты').selectOption('yookassa');
  const note = page.locator('.yookassa-note');
  await expect(note).toHaveText('СБП или «Мир»');
  expect(await note.evaluate(p => p.scrollWidth <= p.clientWidth)).toBe(true);
  await page.getByLabel('Провайдер оплаты').selectOption('cryptobot');
  await expect(note).toHaveCount(0);
});
