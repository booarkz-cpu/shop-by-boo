import {expect, test, type Page} from '@playwright/test';

// v28.63.0 (stage 8): Google sign-in, sessions one by one, devices under the limit, Lucy tariffs and the Lucy Mini trial.
async function customer(page: Page) {
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/cabinet/');
  await expect(page.getByRole('button', {name: 'Продолжить с Google'})).toBeVisible();
  await page.getByLabel('Электронная почта').fill('customer@example.test');
  await page.getByLabel('Пароль').fill('customer-browser-password');
  await page.locator('form').getByRole('button', {name: 'Войти', exact: true}).click();
  await expect(page.getByRole('region', {name: 'Статус подписки'})).toBeVisible();
}

async function admin(page: Page) {
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/');
  await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
  await page.getByLabel('Пароль', {exact: true}).fill('browser-only-password');
  await page.getByRole('button', {name: 'Войти', exact: true}).click();
  await expect(page.locator('.hub-card').first()).toBeVisible();
}

test('the customer ends a session and sees the devices section', async ({page}) => {
  await customer(page);
  const nav = page.getByRole('navigation', {name: 'Разделы кабинета'});
  await nav.getByRole('button', {name: /Безопасность/}).click();
  const sessions = page.locator('[data-sessions="ready"]');
  await expect(sessions.getByText('Эта сессия')).toBeVisible();
  await expect(sessions.getByRole('button', {name: 'Завершить'}).first()).toBeVisible();
  await nav.getByRole('button', {name: /Устройства/}).click();
  await expect(page.locator('[data-hwid-devices="none"]')).toContainText('после покупки подписки');
  page.once('dialog', d => d.accept());
  await page.goto('/cabinet/');
  await nav.getByRole('button', {name: /Безопасность/}).click();
  await sessions.locator('[data-session]').filter({hasText: 'Эта сессия'}).getByRole('button', {name: 'Завершить'}).click();
  await expect(page.getByLabel('Электронная почта')).toBeVisible();
});

test('the owner creates the Lucy tariffs and the trial is offered on Lucy Mini only', async ({page, browser}) => {
  await admin(page);
  await page.locator('.sidebar').getByRole('button', {name: /^Тарифы$/}).click();
  const lucy = page.locator('[data-lucy-plans]');
  await lucy.getByRole('textbox', {name: 'Цена Lucy Max'}).fill('300');
  await lucy.getByRole('textbox', {name: 'Цена Lucy Ultra'}).fill('700');
  await lucy.getByRole('button', {name: /тарифы Lucy/}).click();
  await expect(lucy.getByRole('alert')).toContainText('выгоднее');
  await lucy.getByRole('textbox', {name: 'Цена Lucy Ultra'}).fill('500');
  await lucy.getByRole('button', {name: /тарифы Lucy/}).click();
  await expect(lucy.locator('[data-state="success"]')).toContainText('Lucy Ultra');
  await expect(lucy.locator('tr[data-plan="Lucy Mini"]')).toContainText('пробный тариф');
  await expect(lucy.locator('tr[data-plan="Lucy Ultra"]')).toContainText('4');

  const cabinet = await browser.newPage();
  await customer(cabinet);
  const nav = cabinet.getByRole('navigation', {name: 'Разделы кабинета'});
  await nav.getByRole('button', {name: /^Тарифы$/}).click();
  await cabinet.getByText('Сравнить тарифы', {exact: true}).click();
  const comparison = cabinet.getByRole('table', {name: 'Сравнение тарифов'});
  for (const [name, expected] of [
    ['Lucy Mini', ['3', '1', 'Безлимит', 'Бесплатно', '—']],
    ['Lucy Max', ['30', '2', 'Безлимит', '300 ₽', '150 ₽']],
    ['Lucy Ultra', ['30', '4', 'Безлимит', '500 ₽', '125 ₽']],
  ] as const) {
    await expect(comparison.getByRole('row', {name: new RegExp(name)}).getByRole('cell')).toHaveText([...expected]);
  }
  await cabinet.setViewportSize({width: 390, height: 844});
  await cabinet.getByText('Коротко о тарифах', {exact: true}).focus();
  await cabinet.keyboard.press('Enter');
  for (const [lang, switcher, short, table, mini, max, ultra, saving] of [
    ['ru', 'Сменить язык', 'Коротко о тарифах', 'Сравнение тарифов', '3 дня', '2 устройства', '4 устройства', 'За устройство дешевле, чем Lucy Max.'],
    ['en', 'Change language', 'Plans at a glance', 'Plan comparison', '3 days', '2 devices', '4 devices', 'Costs less per device than Lucy Max.'],
    ['uk', 'Змінити мову', 'Коротко про тарифи', 'Порівняння тарифів', '3 дні', '2 пристрої', '4 пристрої', 'За пристрій дешевше, ніж Lucy Max.'],
  ] as const) {
    await expect(cabinet.locator('html')).toHaveAttribute('lang', lang);
    const shortList = cabinet.getByRole('list', {name: short});
    await expect(shortList.getByRole('listitem')).toHaveCount(3);
    await expect(shortList.getByText('Lucy Ultra', {exact: true}).locator('..')).toContainText(saving);
    await expect(cabinet.getByRole('article', {name: 'Lucy Mini'})).toContainText(mini);
    await expect(cabinet.getByRole('article', {name: 'Lucy Max'})).toContainText(max);
    await expect(cabinet.getByRole('article', {name: 'Lucy Ultra'})).toContainText(ultra);
    const advantage = cabinet.getByRole('article', {name: 'Lucy Ultra'}).getByText(saving, {exact: true});
    await expect(advantage).toBeVisible();
    await expect(advantage).toHaveCSS('font-weight', '700');
    await expect(advantage.locator('..')).toHaveCSS('border-inline-start-width', '3px');
    await expect(cabinet.getByRole('table', {name: table}).getByRole('row')).toHaveCount(4);
    await cabinet.getByRole('button', {name: switcher, exact: true}).click();
  }
  await cabinet.getByRole('textbox', {name: 'Промокод'}).fill('ЛИЧНЫЙ');
  await expect(cabinet.getByRole('article', {name: 'Lucy Ultra'}).getByText('За устройство дешевле, чем Lucy Max.')).toHaveCount(0);
  await cabinet.getByRole('article', {name: 'Lucy Mini'}).getByRole('button', {name: 'Перейти к пробному периоду'}).click();
  const trial = cabinet.locator('[data-trial-plan]');
  await expect(trial).toContainText('Lucy Mini');
  for (const [locale, text] of [
    ['ru', 'Бесплатно · 3 дня · 1 устройство · Безлимитный трафик'],
    ['en', 'Free · 3 days · 1 device · Unlimited traffic'],
    ['uk', 'Безкоштовно · 3 дні · 1 пристрій · Трафік без обмежень'],
  ] as const) {
    await expect(cabinet.locator('html')).toHaveAttribute('lang', locale);
    await expect(trial.locator('.section-sub')).toHaveText(text);
    await cabinet.locator('.lang-btn').click();
  }
  await expect(trial.locator('article')).toHaveCount(1);
  await cabinet.setViewportSize({width: 1280, height: 800});
  // An ongoing secondary subscription or a previous trial can block this account even when the shop offers Lucy Mini.
  for (const reason of ['Пробный период недоступен при действующей подписке', 'Пробный период уже использован']) {
    await cabinet.route('**/api/me/dashboard', async route => {
      const response = await route.fetch();
      await route.fulfill({response, json: {...await response.json(), trial_unavailable_reason: reason}});
    });
    await cabinet.reload();
    await expect(cabinet.getByText(reason, {exact: true})).toBeVisible();
    await expect(cabinet.getByRole('button', {name: 'Активировать пробный период'})).toHaveCount(0);
    await nav.getByRole('button', {name: /^Тарифы$/}).click();
    await expect(cabinet.getByRole('article', {name: 'Lucy Max'})).toBeVisible();
    await expect(cabinet.getByRole('article', {name: 'Lucy Mini'})).toHaveCount(0);
    await nav.getByRole('button', {name: /Пробный период/}).click();
    await cabinet.unroute('**/api/me/dashboard');
  }
  await cabinet.close();

  page.once('dialog', d => d.accept());
  await lucy.getByRole('button', {name: 'Пробный период на любом тарифе'}).click();
  await expect(lucy.getByRole('button', {name: 'Пробный период на любом тарифе'})).toHaveCount(0);
});

test('request the trial length shown when the public settings are unavailable', async ({page}) => {
  await customer(page);
  await page.route('**/api/public/config', route => route.abort('failed'));
  const sale = {id: 12, name: 'Lucy Max', price: 300, duration_days: 30, device_limit: 2, traffic_limit_gb: null};
  await page.route('**/api/plans', route => route.fulfill({json: [sale]}));
  await page.route('**/api/me/trial', route => route.fulfill({json: {ok: true}}));
  const mini = {id: 7, name: 'Lucy Mini', days: 30, device_limit: 1, traffic_limit_gb: null};
  for (const [plan, expectedDays] of [[{...mini, effective_days: 6}, 6], [mini, 3], [null, 3]] as const) {
    await page.route('**/api/public/trial', route => route.fulfill({json: {plan}}));
    await page.reload();
    await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: /Пробный период/}).click();
    const card = page.getByRole('article').filter({has: page.getByRole('heading', {name: plan?.name ?? sale.name})});
    await expect(card).toContainText(expectedDays === 6 ? 'Бесплатно · 6 дней' : 'Бесплатно · 3 дня');
    if (!plan) {
      for (const [summary, price] of [
        ['Пробный период · 3 дня', 'Бесплатно · 3 дня'],
        ['Trial · 3 days', 'Free · 3 days'],
        ['Пробний період · 3 дні', 'Безкоштовно · 3 дні'],
      ]) {
        await expect(page.getByText(summary, {exact: true})).toBeVisible();
        await expect(card).toContainText(price);
        await page.locator('.lang-btn').click();
      }
    }
    const submitted = page.waitForRequest(request => request.method() === 'POST' && new URL(request.url()).pathname === '/api/me/trial');
    await card.getByRole('button', {name: 'Активировать пробный период'}).click();
    expect((await submitted).postDataJSON()).toEqual({plan_id: plan?.id ?? sale.id, days: expectedDays});
    await expect(page.getByText('Пробный период активирован', {exact: true})).toBeVisible();
    await page.unroute('**/api/public/trial');
  }
});
