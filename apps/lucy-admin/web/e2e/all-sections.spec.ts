import {expect, test, type Page} from '@playwright/test';
import {EXTRA_SECTIONS, SECTION_GROUPS, type SectionGroup} from '../src/sections';
import {captureDocumentation} from './documentation-capture';

// v28.61.0 (stage 7): no black screens. Every section of the menu opens with its heading, without the
// error boundary, and fits a phone without horizontal scrolling.
const FAILED = /Раздел не удалось открыть|Панель не открылась|Application error/;

async function signIn(page: Page) {
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/');
  await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
  await page.getByLabel('Пароль', {exact: true}).fill('browser-only-password');
  await page.getByRole('button', {name: 'Войти', exact: true}).click();
  await expect(page.locator('.hub-card').first()).toBeVisible();
}

const viewports = [{name: 'desktop', width: 1440, height: 900}, {name: 'phone', width: 390, height: 844}];
const menu = (SECTION_GROUPS as readonly SectionGroup[]).flatMap(group => group.items);
const hub = EXTRA_SECTIONS.find(section => section.tab === 'panel')!;
const direct = EXTRA_SECTIONS.filter(section => section.tab !== 'panel');

async function checkAdminSection(page: Page, tab: string, label: string) {
  await expect(page.locator('main h1').first()).toHaveText(label);
  await expect(page).toHaveURL(url => url.hash === '#' + tab);
  await page.waitForLoadState('networkidle');
  const content = page.locator('main .content-wrap').first();
  await expect(content.locator('.loading-bar')).toHaveCount(0);
  // A persistent toolbar and a page description must not hide a blank section.
  const body = content.locator(':scope > :not(.page-description):not(.toast):visible');
  await expect.poll(async () => (await body.allInnerTexts()).join('').trim(), {message: label}).not.toBe('');
  await expect(content).not.toContainText(FAILED);
  await expect(content).not.toContainText('Не удалось загрузить раздел');
  expect.soft(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth), label).toBeLessThanOrEqual(1);
}

for (const viewport of viewports) {
  test(`every section opens on ${viewport.name}`, async ({page}) => {
    test.setTimeout(240_000);
    const errors: string[] = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.setViewportSize({width: viewport.width, height: viewport.height});
    await signIn(page);
    const buttons = page.locator('.sidebar nav button');
    const sections = [hub, ...menu];
    const tabs = [...sections, ...direct].map(section => section.tab);
    expect(new Set(tabs).size).toBe(tabs.length);
    expect(tabs.length).toBeGreaterThanOrEqual(94);
    await expect(buttons).toHaveCount(sections.length);
    for (const {tab, label} of sections) {
      await test.step(tab, async () => {
        if (viewport.name === 'phone') await page.getByRole('button', {name: 'Открыть меню', exact: true}).click();
        const button = page.locator('.sidebar nav').getByRole('button', {name: label, exact: true});
        await button.click();
        await checkAdminSection(page, tab, label);
      });
    }
    expect(errors).toEqual([]);
  });

  // covers: GET /api/admin/v6/command-center, GET /api/admin/v6/integrations, GET /api/admin/v6/events
  test(`sections without a menu item open by link on ${viewport.name}`, async ({page}) => {
    await page.setViewportSize({width: viewport.width, height: viewport.height});
    await signIn(page);
    const errors: string[] = [];
    page.on('pageerror', error => errors.push(error.message));
    for (const {tab, label} of direct) {
      await page.evaluate(hash => { location.hash = hash; }, tab);
      await checkAdminSection(page, tab, label);
    }
    expect(errors).toEqual([]);
  });
}

test('the error journal exposes stack traces to the keyboard without resolving errors', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  const trace = 'Fixture stack trace';
  const fixture = {process: 'backend', logger: 'fixture', count: 1, last_seen: '2026-12-31T12:00:00Z'};
  await page.route('**/api/admin/errors', route => route.fulfill({json: {open: 2, items: [
    {...fixture, id: 21, count: 1200, message: 'Remnawave недоступен', traceback: trace},
    {...fixture, id: 22, message: 'Fixture error without trace', traceback: ''},
  ]}}));
  const mutationPaths: string[] = [];
  await page.route('**/api/admin/errors/**', route => {
    mutationPaths.push(new URL(route.request().url()).pathname);
    return route.fulfill({json: {ok: true}});
  });
  await signIn(page);
  await page.evaluate(() => { location.hash = 'opsReadiness'; });
  const tracedRow = page.getByRole('row').filter({hasText: 'Remnawave недоступен'});
  const plainRow = page.getByRole('row').filter({hasText: 'Fixture error without trace'});
  for (const [locale, show, hide, stack] of [
    ['ru', 'Показать стек вызовов', 'Скрыть стек вызовов', 'Стек вызовов'],
    ['en', 'Show stack trace', 'Hide stack trace', 'Stack trace'],
    ['uk', 'Показати стек викликів', 'Приховати стек викликів', 'Стек викликів'],
  ] as const) {
    if (locale === 'en') {
      await page.getByRole('button', {name: 'Выбрать язык'}).press('Enter');
      await page.getByRole('menuitemradio', {name: 'English'}).press('Enter');
    }
    if (locale === 'uk') {
      await page.getByRole('button', {name: 'Choose language'}).press('Enter');
      await page.getByRole('menuitemradio', {name: 'Українська (частково)'}).press('Enter');
      await expect(page.getByRole('heading', {name: 'Журнал помилок (2)', exact: true})).toBeVisible();
      const table = page.getByRole('table', {name: 'Журнал помилок', exact: true});
      await expect(table.getByRole('columnheader')).toHaveText([
        'Востаннє', 'Джерело', 'Повідомлення', 'Повторень', 'Дії',
      ]);
      await expect(tracedRow.getByRole('cell', {name: 'Remnawave недоступен', exact: true})).toBeVisible();
      await expect(tracedRow.getByRole('cell', {name: '1 200', exact: true})).toBeVisible();
      await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
    }
    await expect(page.locator('html')).toHaveAttribute('lang', locale);
    const showTrace = tracedRow.getByRole('button', {name: show});
    const hideTrace = tracedRow.getByRole('button', {name: hide});
    const details = page.getByRole('region', {name: stack});
    await expect(plainRow.getByRole('button', {name: show})).toHaveCount(0);
    await expect(showTrace).toHaveAttribute('aria-expanded', 'false');
    const target = await showTrace.getAttribute('aria-controls');
    expect(target).toBeTruthy();
    await showTrace.press('Enter');
    await expect(hideTrace).toBeFocused();
    await expect(hideTrace).toHaveAttribute('aria-expanded', 'true');
    await expect(page.locator(`[id="${target}"]`).getByRole('region', {name: stack})).toHaveText(trace);
    if (locale === 'uk') {
      await page.setViewportSize({width: 1200, height: 844});
      await captureDocumentation(page, 'admin/error-journal-uk.png',
        page.getByRole('table', {name: 'Журнал помилок', exact: true}).locator('xpath=../..'));
      await page.setViewportSize({width: 390, height: 844});
    }
    await hideTrace.press('Space');
    await expect(showTrace).toBeFocused();
    await expect(showTrace).toHaveAttribute('aria-expanded', 'false');
    await expect(details).toHaveCount(0);
  }
  expect(mutationPaths).toEqual([]);
});

test('the error journal restores an empty list after a failed read in Ukrainian', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  let reads = 0;
  let available = false;
  await page.route('**/api/admin/errors', route => {
    expect(route.request().method()).toBe('GET');
    reads++;
    if (!available) return route.fulfill({status: 503, json: {detail: 'Fixture unavailable'}});
    return route.fulfill({json: {open: 0, items: []}});
  });
  await signIn(page);
  await page.getByRole('button', {name: 'Выбрать язык'}).press('Enter');
  await page.getByRole('menuitemradio', {name: 'Українська (частково)'}).press('Enter');
  await page.evaluate(() => { location.hash = 'opsReadiness'; });
  const alert = page.getByRole('alert').filter({hasText: 'Не вдалося завантажити журнал помилок.'});
  await expect(alert).toBeVisible();
  const readsBeforeRetry = reads;
  expect(readsBeforeRetry).toBeGreaterThan(0);
  available = true;
  await page.getByRole('button', {name: 'Завантажити журнал ще раз', exact: true}).press('Enter');
  await expect(alert).toHaveCount(0);
  await expect(page.getByRole('status').filter({hasText: 'Відкритих помилок немає.'})).toBeVisible();
  expect(reads).toBe(readsBeforeRetry + 1);
});

test('the dashboard recovers after a failed request without leaving its section', async ({page}) => {
  await signIn(page);
  await page.route('**/api/admin/analytics', route =>
    route.fulfill({status: 503, json: {detail: 'Аналитика временно недоступна'}}), {times: 1});
  await page.locator('.sidebar nav').getByRole('button', {name: 'Главная', exact: true}).click();
  const content = page.locator('main .content-wrap').first();
  await expect(content.getByRole('heading', {name: 'Не удалось загрузить раздел'})).toBeVisible();
  await expect(content).toContainText('Ответ сервера');
  await content.getByRole('button', {name: 'Повторить загрузку'}).click();
  await expect(content.locator('.dash-metric').first()).toBeVisible();
  await checkAdminSection(page, 'dashboard', 'Главная');
});

const zeroAnalytics = {
  users: {total: 0, new_24h: 0}, subscriptions: {active: 0},
  revenue: {'24h': 0, '7d': 0, '30d': 0}, payments: {pending: 0, fulfillment_failed: 0},
};
const liveNode = {name: 'North', country: 'SE', status: 'online', users_online: 0};

async function openSummary(page: Page, analytics: object, nodes: object, lang = 'ru') {
  await page.addInitScript(locale => localStorage.setItem('rw_lang', locale), lang);
  await page.route('**/api/admin/security', route => route.fulfill({json: {}}));
  await page.route('**/api/admin/subscription-feed?*', route => route.fulfill({json: {items: []}}));
  await page.route('**/api/admin/overview', route => route.fulfill({json: {
    plans: 0, payments: 0, role: 'admin', remnawave_users: {response: {total: 42}}, nodes,
  }}));
  await page.route('**/api/admin/analytics', route => route.fulfill({json: analytics}));
  await page.route('**/health', route => route.fulfill({json: {version: '1', database: true, redis: true}}));
  await page.goto('/#dashboard');
  const dash = page.locator('.dash');
  await expect(dash.locator('.dash-metric')).toHaveCount(4);
  await expect(dash.locator('time')).toHaveAttribute('datetime', /^\d{4}-\d{2}-\d{2}T/);
  return dash;
}

test('dashboard distinguishes an incomplete response from measured zeroes', async ({page}) => {
  const dash = await openSummary(page, {}, {nodes: [liveNode]});
  await expect(dash.locator('.dash-metric strong')).toHaveText(['—', '—', '—', '—']);
  await expect(dash.locator('.dash-strip b')).toHaveText(['—', '—', '—', '0', '0', '0']);
  await expect(dash).not.toContainText('Очередь чистая');
  await expect(dash.locator('h2')).toHaveText('Часть данных недоступна');
  await page.route('**/api/admin/analytics', route => route.fulfill({json: zeroAnalytics}));
  await dash.getByRole('button', {name: 'Обновить', exact: true}).click();
  await expect(dash.locator('.dash-metric strong')).toHaveText(['0', '0', '0 ₽', '0']);
  await expect(dash).toContainText('Очередь чистая');
  await expect(dash.locator('h2')).toHaveText('Все системы работают штатно');
});

test('dashboard refuses invalid amounts and partial node totals on a phone', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  const dash = await openSummary(page, {
    ...zeroAnalytics, revenue: {'24h': ' ', '7d': true, '30d': 'invalid'},
    payments: {pending: null, fulfillment_failed: false},
  }, {nodes: [{...liveNode, users_online: 4}, {...liveNode, name: 'South', users_online: null}]}, 'en');
  await expect(dash.locator('.dash-metric strong')).toHaveText(['0', '0', '—', '—']);
  await expect(dash.locator('.dash-strip b')).toHaveText(['—', '—', '—', '0', '0', '—']);
  await expect(dash.locator('h2')).toHaveText('Some data is unavailable');
  await expect(dash.locator('.dash-node-users').first()).toHaveText('4 online');
  await expect(dash.locator('.dash-node-users').first()).toBeVisible();
  await expect(dash.locator('.dash-banner')).toContainText('A dash means no data is available.');
  await expect(dash.locator('.dash-node-users').last()).toHaveText('—');
  await expect(dash.locator('.dash-node-users').last()).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(1);
});

test('dashboard fits a long server name and online count in a narrow server card', async ({page}) => {
  await page.setViewportSize({width: 320, height: 720});
  const dash = await openSummary(page, zeroAnalytics, {
    nodes: [{...liveNode, name: 'North'.repeat(12), users_online: 1234567890123456}],
  }, 'en');
  const node = dash.getByRole('region', {name: 'Server list', exact: true}).getByRole('article');
  const users = node.getByText('1,234,567,890,123,456 online', {exact: true});
  await expect(users).toBeVisible();
  await expect(node.getByText('Online', {exact: true})).toBeVisible();
  await expect(node).toContainText('North'.repeat(12));
  await expect.poll(() => node.evaluate(el => el.scrollWidth - el.clientWidth)).toBeLessThanOrEqual(1);
});

test('dashboard keeps valid revenue and errors when nodes cannot be reached', async ({page}) => {
  const dash = await openSummary(page, {
    ...zeroAnalytics, revenue: {'24h': '0.50', '7d': 98.2, '30d': 101.24},
    payments: {pending: 1, fulfillment_failed: 3},
  }, {error: 'unavailable'});
  await expect(dash.locator('.dash-metric strong')).toHaveText(['0', '0', '101,24 ₽', '3']);
  await expect(dash.locator('.dash-strip b')).toHaveText(['0,5 ₽', '98,2 ₽', '1', '0', '0', '—']);
  await expect(dash.locator('.dash-metric[data-tone="danger"]')).toContainText('Требуют внимания');
  await expect(dash.locator('[role="radio"] b')).toHaveCount(0);
});

test('dashboard rejects invalid counts but preserves totals from a healthy empty node list', async ({page}) => {
  const dash = await openSummary(page, {
    ...zeroAnalytics, users: {total: -1, new_24h: '0'}, subscriptions: {active: 2.5},
    payments: {pending: '9007199254740992', fulfillment_failed: '0'},
  }, {nodes: []});
  await expect(dash.locator('.dash-metric strong')).toHaveText(['—', '—', '0 ₽', '0']);
  await expect(dash.locator('.dash-strip b')).toHaveText(['0 ₽', '0 ₽', '—', '0', '0', '0']);
  await expect(dash.locator('[role="radio"] b')).toHaveText(['0', '0', '0', '0']);
  await expect(dash.locator('h2')).toHaveText('Часть данных недоступна');
});

test.describe('dashboard locale', () => {
  test.use({locale: 'en-US', timezoneId: 'Asia/Tokyo'});

  test('formats figures and the received time using the selected language', async ({page}) => {
    await page.setViewportSize({width: 390, height: 844});
    await page.clock.setFixedTime(new Date('2026-12-31T12:34:56Z'));
    const dash = await openSummary(page, {
      ...zeroAnalytics,
      users: {total: 1200, new_24h: 1010},
      revenue: {'24h': 1234.56, '7d': 2000, '30d': 3000.25},
    }, {nodes: [{...liveNode, users_online: 1234}]});
    const time = dash.locator('time');
    await expect(time).toHaveAttribute('datetime', '2026-12-31T12:34:56.000Z');
    await expect(time).toHaveText('31.12.2026, 21:34:56');
    await expect(dash.locator('.dash-metric strong')).toHaveText(['1 200', '0', '3 000,25 ₽', '0']);
    await expect(dash.locator('.dash-metric small').first()).toHaveText('+1 010 за 24 часа');
    await expect(dash.locator('.dash-strip b').first()).toHaveText('1 234,56 ₽');
    await expect(dash.locator('.dash-node-users')).toHaveText('1 234 онлайн');

    await page.getByRole('button', {name: 'Выбрать язык', exact: true}).press('Enter');
    await page.getByRole('menuitemradio', {name: 'English', exact: true}).press('Enter');
    await expect(time).toHaveAttribute('datetime', '2026-12-31T12:34:56.000Z');
    await expect(time).toHaveText('31/12/2026, 21:34:56');
    await expect(dash.locator('.dash-metric strong')).toHaveText(['1,200', '0', '3,000.25 ₽', '0']);
    await expect(dash.locator('.dash-metric small').first()).toHaveText('+1,010 in the last 24 hours');
    await expect(dash.locator('.dash-strip b').first()).toHaveText('1,234.56 ₽');
    await expect(dash.locator('.dash-node-users')).toHaveText('1,234 online');
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(391);
  });
});

test.describe('Ukrainian dashboard locale', () => {
  test.use({locale: 'en-US', timezoneId: 'Asia/Tokyo'});

  test('localizes the dashboard and retains the selected server filter', async ({page}) => {
    await page.setViewportSize({width: 390, height: 844});
    const received = new Date('2026-12-31T12:34:56Z');
    await page.clock.setFixedTime(received);
    const dash = await openSummary(page, {
      ...zeroAnalytics,
      users: {total: 1200, new_24h: 1010},
      revenue: {'24h': 1234.56, '7d': 2000, '30d': 3000.25},
    }, {nodes: [
      {...liveNode, name: 'Серверы', users_online: 1234},
      {...liveNode, name: 'West', status: 'offline', users_online: 0},
    ]}, 'en');

    await page.getByRole('button', {name: 'Choose language', exact: true}).press('Enter');
    await page.getByRole('menuitemradio', {name: 'Українська (частково)'}).press('Enter');
    await expect(page.locator('main h1')).toHaveText('Головна');
    await expect(dash.getByRole('region', {name: 'Стан магазину', exact: true})).toContainText('Увага: 1');
    await expect(dash.getByRole('heading', {name: 'Стан платформи', exact: true})).toBeVisible();
    await expect(dash.getByRole('button', {name: 'Платежі Перевірити транзакції', exact: true})).toBeVisible();
    await expect(dash.locator('.dash-checks')).toContainText('Вузли на зв’язку: 1/2');
    await expect(dash.locator('.dash-metric small').first()).toHaveText('+1 010 за 24 години');
    await expect(dash.locator('.dash-strip b').first()).toHaveText('1 234,56 ₽');
    const time = dash.locator('time');
    await expect(time).toHaveAttribute('datetime', received.toISOString());
    await expect(time).toHaveText(received.toLocaleString('uk-UA', {
      dateStyle: 'short', timeStyle: 'medium', timeZone: 'Asia/Tokyo',
    }));
    const nodes = dash.getByRole('region', {name: 'Список серверів', exact: true});
    await expect(nodes.getByText('Серверы', {exact: true})).toBeVisible();
    await expect(dash.locator('.dash-node-users').first()).toHaveText('1 234 онлайн');
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
    await captureDocumentation(page, 'admin/dashboard-uk.png', dash);

    const search = dash.getByRole('searchbox', {name: 'Пошук сервера', exact: true});
    await expect(search).toHaveAttribute('placeholder', 'Пошук за назвою чи країною');
    await search.fill('no matching server');
    const empty = 'Немає серверів за вибраним фільтром';
    await expect(nodes.getByText(empty, {exact: true})).toBeVisible();
    await dash.getByRole('button', {name: 'Очистити пошук', exact: true}).press('Enter');
    await expect(search).toBeFocused();
    await expect(search).toHaveValue('');

    const filter = dash.getByRole('radiogroup', {name: 'Фільтр за станом', exact: true});
    await filter.getByRole('radio', {name: /^Усі/}).press('ArrowLeft');
    const disabled = filter.getByRole('radio', {name: /^Вимкнені/});
    await expect(disabled).toBeFocused();
    await expect(disabled).toBeChecked();
    await expect(nodes.getByText(empty, {exact: true})).toBeVisible();

    await page.getByRole('button', {name: 'Вибрати мову', exact: true}).press('Enter');
    await page.getByRole('menuitemradio', {name: 'Русский', exact: true}).press('Enter');
    await expect(dash.getByRole('radio', {name: /^Отключены/})).toBeChecked();
    await expect(dash.getByText('Нет серверов под выбранный фильтр', {exact: true})).toBeVisible();
  });
});

test('dashboard localizes server controls and diagnostics while filtering by keyboard', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  const dash = await openSummary(page, zeroAnalytics, {
    nodes: [{...liveNode, name: 'Серверы'}],
  }, 'en');
  await expect(dash.getByRole('region', {name: 'Store status', exact: true})).toContainText('Role: admin');
  await expect(dash.getByRole('heading', {name: 'Platform status', exact: true})).toBeVisible();
  await expect(dash.getByRole('heading', {name: 'Quick actions', exact: true})).toBeVisible();
  await expect(dash.getByRole('button', {name: 'Support requests Reply to customers', exact: true})).toBeVisible();
  await expect(dash.locator('.dash-controls-title')).toContainText('1 of 1 online');
  await expect(dash.locator('.dash-checks')).toContainText('Online nodes: 1/1');
  await expect(dash.getByRole('region', {name: 'Server list', exact: true})).toContainText('Серверы');

  const search = dash.getByRole('searchbox', {name: 'Search servers', exact: true});
  await expect(search).toHaveAttribute('placeholder', 'Search by name or country');
  await search.fill('no matching server');
  const clear = dash.getByRole('button', {name: 'Clear search', exact: true});
  await expect(dash.getByText('No servers match the selected filters', {exact: true})).toBeVisible();
  await clear.press('Enter');
  await expect(search).toBeFocused();
  await expect(search).toHaveValue('');

  const disabled = dash.getByRole('radiogroup', {name: 'Filter by status', exact: true})
    .getByRole('radio', {name: /^Disabled/});
  await disabled.press('Space');
  await expect(disabled).toBeChecked();
  await page.getByRole('button', {name: 'Choose language', exact: true}).press('Enter');
  await page.getByRole('menuitemradio', {name: 'Русский', exact: true}).press('Enter');
  await expect(dash.getByRole('radiogroup', {name: 'Фильтр по статусу', exact: true})
    .getByRole('radio', {name: /^Отключены/})).toBeChecked();
  await expect(dash.getByText('Нет серверов под выбранный фильтр', {exact: true})).toBeVisible();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(391);
});

for (const lang of ['ru', 'en', 'uk'] as const) {
  test(`payment reconciliation reports only validated results and prevents duplicate requests (${lang})`, async ({page}) => {
    if (lang !== 'ru') await page.setViewportSize({width: 390, height: 844});
    const copy = {
      ru: ['Действия', 'Сверить платежи', 'Результат сверки не подтверждён', 'Платежей в выборке — 0. Подтверждено — 0.'],
      en: ['Actions', 'Reconcile payments', 'Reconciliation result not confirmed', 'Payments selected — 0. Confirmed — 0.'],
      uk: ['Дії', 'Звірити платежі', 'Результат звірки не підтверджено', 'Платежів у вибірці — 0. Підтверджено — 0.'],
    }[lang];
    const [actionsLabel, operationLabel, errorLabel, resultLabel] = copy;
    const responses = [{}, {checked: 1, confirmed: 2}, {checked: -1, confirmed: 0},
      {checked: 1, confirmed: 0.5}, {checked: 2, confirmed: null}, {checked: '3', confirmed: 0},
      {checked: 2, confirmed: 1, ok: false}, {checked: 0, confirmed: 0}];
    let posts = 0;
    let release!: () => void;
    const pending = new Promise<void>(resolve => { release = resolve; });
    await page.route('**/api/admin/payments/reconcile', async route => {
      const index = posts++;
      expect(route.request().method()).toBe('POST');
      if (index === 0) await pending;
      await route.fulfill({json: responses[index]});
    });
    const dash = await openSummary(page, zeroAnalytics, {nodes: []}, lang);
    const actions = dash.getByRole('button', {name: actionsLabel, exact: true});
    const submit = async () => {
      await actions.click();
      await page.getByRole('menuitem', {name: operationLabel}).click();
    };
    await submit();
    try {
      await expect.poll(() => posts).toBe(1);
      await expect(actions).toBeDisabled();
      await expect(page.locator('[data-reconciliation-result]')).toHaveCount(0);
    } finally { release(); }
    const error = page.getByRole('alert').filter({hasText: errorLabel});
    for (let i = 0; i < responses.length - 1; i++) {
      if (i) await submit();
      await expect(error).toBeVisible();
      await expect(page.locator('[data-reconciliation-result]')).toHaveCount(0);
      expect(posts).toBe(i + 1);
    }
    await submit();
    await expect(page.locator('[data-reconciliation-result]')).toContainText(resultLabel);
    await expect(dash.locator('.dash-metric')).toHaveCount(4);
    await expect(error).toHaveCount(0);
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
    expect(posts).toBe(responses.length);
  });
}

test('payment reconciliation survives a failed refresh and retries only the read', async ({page}) => {
  let posts = 0;
  let reads = 0;
  await page.route('**/api/admin/payments', route => ++reads === 2
    ? route.fulfill({status: 503, json: {detail: 'Refresh unavailable'}})
    : route.fulfill({json: []}));
  await page.route('**/api/admin/payments/reconcile', route => ++posts === 1
    ? route.fulfill({status: 503, json: {detail: 'Service unavailable'}})
    : route.fulfill({json: {checked: 3, confirmed: 1, retried: 1, creation_unknown_recovered: 0}}));
  await openSummary(page, zeroAnalytics, {nodes: []});
  await page.locator('.sidebar nav').getByRole('button', {name: 'Платежи', exact: true}).click();
  const button = page.getByRole('button', {name: 'Сверить платежи', exact: true});
  await button.click();
  await expect(page.getByRole('alert').filter({hasText: 'Результат сверки не подтверждён'})).toBeVisible();
  expect(reads).toBe(1);
  await button.click();
  const summary = page.locator('[data-reconciliation-result]');
  await expect(summary).toContainText('Платежей в выборке — 3. Подтверждено — 1.');
  await expect(page.getByText('Не удалось загрузить раздел')).toBeVisible();
  await expect(page.getByText(/Данные не были изменены/)).toHaveCount(0);
  await page.getByRole('button', {name: 'Повторить загрузку'}).click();
  await expect(button).toBeEnabled();
  expect(posts).toBe(2);
  expect(reads).toBe(3);
  await expect(summary).toBeVisible();
});

test('payment reconciliation cannot overwrite another section or run again during navigation', async ({page}) => {
  let release!: () => void;
  const pending = new Promise<void>(resolve => { release = resolve; });
  let posts = 0;
  let reads = 0;
  await page.route('**/api/admin/payments', route => {
    reads++;
    return route.fulfill({json: []});
  });
  await page.route('**/api/admin/payments/reconcile', async route => {
    posts++;
    await pending;
    await route.fulfill({json: {checked: 2, confirmed: 1}});
  });
  const dash = await openSummary(page, zeroAnalytics, {nodes: []}, 'en');
  await dash.getByRole('button', {name: 'Actions', exact: true}).click();
  await expect(page.getByRole('menuitem')).toHaveText([
    'Reconcile payments', 'Manage servers', 'Job queue', 'Backups', 'Activity log',
  ]);
  await page.getByRole('menuitem', {name: 'Reconcile payments'}).click();
  const button = page.getByRole('button', {name: 'Reconcile payments', exact: true});
  try {
    await expect.poll(() => posts).toBe(1);
    await page.locator('.sidebar nav').getByRole('button', {name: 'Payments', exact: true}).click();
    await expect(button).toBeDisabled();
  } finally { release(); }
  await expect(button).toBeEnabled();
  await expect(page.locator('[data-reconciliation-result]')).toHaveCount(0);
  await expect(page).toHaveURL(/#payments$/);
  expect(reads).toBe(1);
  expect(posts).toBe(1);
});

test('payment reconciliation distinguishes missing permission from an unknown outcome', async ({page}) => {
  await page.route('**/api/admin/payments/reconcile', route => route.fulfill({status: 403, json: {detail: 'Forbidden'}}));
  const dash = await openSummary(page, zeroAnalytics, {nodes: []}, 'en');
  await dash.getByRole('button', {name: 'Actions', exact: true}).click();
  await page.getByRole('menuitem', {name: 'Reconcile payments'}).click();
  await expect(page.getByRole('alert').filter({hasText: 'You do not have permission to reconcile payments.'})).toBeVisible();
  await expect(page.locator('[data-reconciliation-result]')).toHaveCount(0);
});

test('payment fulfilment retry respects eligibility and requires explicit completion', async ({page}) => {
  const failed = {status: 'paid', provider: 'test', amount: 10, currency: 'RUB', fulfillment_status: 'failed', fulfillment_attempts: 1};
  const rows = [{...failed, id: 21, fulfillment_terminal: true}, {...failed, id: 22, status: 'refunded'}, {...failed, id: 23}];
  let posts = 0;
  let reads = 0;
  await page.route('**/api/admin/payments', route => {
    reads++;
    return route.fulfill({json: rows});
  });
  const results = [{ok: false, status: 'failed'}, {ok: true, status: 'pending'}, {}, {ok: true, status: 'completed'}];
  await page.route('**/api/admin/payments/23/retry', route => {
    expect(route.request().method()).toBe('POST');
    const json = results[posts++];
    if (json.status === 'completed') rows[2].fulfillment_status = 'completed';
    return route.fulfill({json});
  });
  await openSummary(page, zeroAnalytics, {nodes: []});
  await page.locator('.sidebar nav').getByRole('button', {name: 'Платежи', exact: true}).click();
  const retry = page.getByRole('button', {name: 'Повторить', exact: true});
  await expect(retry).toHaveCount(1);
  for (let i = 1; i < results.length; i++) {
    await retry.click();
    await expect(page.getByRole('alert').filter({hasText: 'Выдача не подтверждена'})).toBeVisible();
    await expect(page.locator('[data-fulfillment-result]')).toHaveCount(0);
    expect(posts).toBe(i);
    expect(reads).toBe(1);
  }
  await retry.click();
  await expect(page.locator('[data-fulfillment-result]')).toContainText('Выдача по платежу №23 подтверждена.');
  await expect(retry).toHaveCount(0);
  expect(reads).toBe(2);
  expect(posts).toBe(4);
});

test('payment reconciliation cancelled at additional confirmation never replays the operation', async ({page}) => {
  let posts = 0;
  await page.route('**/api/admin/payments/reconcile', route => {
    posts++;
    return route.fulfill({status: 428, json: {detail: 'STEP_UP_REQUIRED'}});
  });
  await page.route('**/api/admin/security/step-up', route => route.fulfill({json: {fresh: false, method: 'totp'}}));
  const dash = await openSummary(page, zeroAnalytics, {nodes: []});
  const actions = dash.getByRole('button', {name: 'Действия', exact: true});
  await actions.focus();
  await actions.press('Enter');
  await page.getByRole('menuitem', {name: 'Сверить платежи'}).press('Enter');
  await expect(page.getByRole('dialog', {name: 'Подтвердите действие'}).getByLabel('Код', {exact: true})).toBeFocused();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('alert').filter({hasText: 'Действие не подтверждено'})).toBeVisible();
  await expect(actions).toBeFocused();
  await expect(page.locator('[data-reconciliation-result]')).toHaveCount(0);
  expect(posts).toBe(1);
});

test('payment reconciliation leaves focus where the operator moved it', async ({page}) => {
  let release!: () => void;
  const pending = new Promise<void>(resolve => { release = resolve; });
  await page.route('**/api/admin/payments/reconcile', async route => {
    await pending;
    return route.fulfill({status: 403, json: {detail: 'Forbidden'}});
  });
  const dash = await openSummary(page, zeroAnalytics, {nodes: []}, 'en');
  const actions = dash.getByRole('button', {name: 'Actions', exact: true});
  const refresh = dash.getByRole('button', {name: 'Refresh', exact: true});
  try {
    await actions.press('Enter');
    await page.getByRole('menuitem', {name: 'Reconcile payments'}).press('Enter');
    await expect(actions).toBeDisabled();
    await refresh.focus();
    await expect(refresh).toBeFocused();
  } finally {
    release();
  }
  await expect(page.getByRole('alert').filter({hasText: 'You do not have permission to reconcile payments.'})).toBeVisible();
  await expect(actions).toBeEnabled();
  await expect(refresh).toBeFocused();
});

test('payment confirmation preserves password spaces and sends once while pending', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  const password = '  test  phrase  ';
  const bodies: unknown[] = [];
  let payments = 0;
  let release!: () => void;
  const pending = new Promise<void>(resolve => { release = resolve; });
  await page.route('**/api/admin/payments/reconcile', route => ++payments === 1
    ? route.fulfill({status: 428, json: {detail: 'STEP_UP_REQUIRED'}})
    : route.fulfill({json: {checked: 1, confirmed: 0}}));
  await page.route('**/api/admin/security/step-up', async route => {
    if (route.request().method() !== 'POST') return route.fulfill({json: {fresh: false, method: 'password'}});
    bodies.push(route.request().postDataJSON());
    await pending;
    return route.fulfill({json: {fresh: true}});
  });
  const dash = await openSummary(page, zeroAnalytics, {nodes: []});
  await dash.getByRole('button', {name: 'Действия', exact: true}).click();
  await page.getByRole('menuitem', {name: 'Сверить платежи'}).click();
  const dialog = page.getByRole('dialog', {name: 'Подтвердите действие'});
  const input = dialog.getByLabel('Пароль', {exact: true});
  const status = dialog.getByRole('status');
  const confirm = dialog.getByRole('button', {name: 'Подтвердить', exact: true});
  const cancel = dialog.getByRole('button', {name: 'Отмена', exact: true});
  await expect(status).toBeEmpty();
  await input.fill(password);
  await confirm.focus();
  await expect(confirm).toBeFocused();
  try {
    await page.keyboard.press('Enter');
    await expect(status).toHaveText('Проверяем подтверждение…');
    await expect(confirm).toBeDisabled();
    await expect(confirm).toBeFocused();
    await page.keyboard.press('Enter');
    await page.keyboard.press('Tab');
    await expect(cancel).toBeFocused();
    await expect(cancel).toBeEnabled();
    await expect.poll(() => bodies.length).toBeGreaterThan(0);
    expect(payments).toBe(1);
  } finally {
    release();
  }
  await expect(page.locator('[data-reconciliation-result]')).toBeVisible();
  expect(bodies).toEqual([{password}]);
  expect(payments).toBe(2);
});

const confirmationCopies = {
  en: {
    actions: 'Actions', reconcile: 'Reconcile payments', title: 'Confirm action',
    code: 'Code', password: 'Password', cancel: 'Cancel',
    codeDescription: /Enter the code from your authenticator app/,
    passwordDescription: /Enter your account password/,
    pending: 'Checking confirmation…', invalidCode: 'Incorrect code', invalidPassword: 'Incorrect password',
    limit: 'Too many incorrect attempts. Wait 10 minutes.', cancelled: 'Action not confirmed',
  },
  uk: {
    actions: 'Дії', reconcile: 'Звірити платежі', title: 'Підтвердьте дію',
    code: 'Код', password: 'Пароль', cancel: 'Скасувати',
    codeDescription: /Введіть код із застосунку двофакторної автентифікації/,
    passwordDescription: /Введіть пароль свого облікового запису/,
    pending: 'Перевіряємо підтвердження…', invalidCode: 'Неправильний код', invalidPassword: 'Неправильний пароль',
    limit: 'Забагато невдалих спроб. Зачекайте 10 хвилин.', cancelled: 'Дію не підтверджено',
  },
} as const;

for (const lang of ['en', 'uk'] as const) for (const method of ['totp', 'password'] as const) {
  const copy = confirmationCopies[lang];
  test(`payment confirmation announces errors and keeps keyboard retry (${lang}, ${method})`, async ({page}) => {
    let payments = 0;
    const confirmations: unknown[] = [];
    let release!: () => void;
    const pending = new Promise<void>(resolve => { release = resolve; });
    await page.route('**/api/admin/payments/reconcile', route => {
      payments++;
      return route.fulfill({status: 428, json: {detail: 'STEP_UP_REQUIRED'}});
    });
    await page.route('**/api/admin/security/step-up', async route => {
      if (route.request().method() === 'POST') {
        confirmations.push(route.request().postDataJSON());
        if (confirmations.length === 2) {
          return route.fulfill({status: 429, json: {detail: 'Слишком много неверных попыток: подождите 10 минут'}});
        }
        await pending;
        return route.fulfill({status: 401, json: {detail: method === 'totp' ? 'Неверный код' : 'Неверный пароль'}});
      }
      return route.fulfill({json: {fresh: false, method}});
    });
    await page.setViewportSize({width: 390, height: 844});
    const dash = await openSummary(page, zeroAnalytics, {nodes: []}, lang === 'uk' ? 'ru' : lang);
    if (lang === 'uk') {
      await page.getByRole('button', {name: 'Выбрать язык'}).press('Enter');
      await page.getByRole('menuitemradio', {name: 'Українська (частково)'}).press('Enter');
      await expect(page.locator('html')).toHaveAttribute('lang', 'uk');
      expect(await page.evaluate(() => localStorage.getItem('rw_lang'))).toBe('uk');
    }
    await dash.getByRole('button', {name: copy.actions, exact: true}).click();
    await page.getByRole('menuitem', {name: copy.reconcile}).click();

    const dialog = page.getByRole('dialog', {name: copy.title});
    await expect(dialog).toHaveAccessibleDescription(
      method === 'totp' ? copy.codeDescription : copy.passwordDescription,
    );
    const input = dialog.getByLabel(method === 'totp' ? copy.code : copy.password, {exact: true});
    await expect(input).toBeFocused();
    await input.fill(method === 'totp' ? '000000' : 'fixture-password');
    try {
      await input.press('Enter');
      await expect(dialog.getByRole('status')).toHaveText(copy.pending);
    } finally {
      release();
    }
    await expect(dialog.getByRole('alert')).toHaveText(method === 'totp' ? copy.invalidCode : copy.invalidPassword);
    await expect(dialog.getByRole('status')).toBeEmpty();
    await expect(input).toHaveValue('');
    await expect(input).toBeFocused();
    await input.fill(method === 'totp' ? '123 456' : 'retry-password');
    await input.press('Enter');
    await expect(dialog.getByRole('alert')).toHaveText(copy.limit);
    await expect(input).toBeFocused();
    await expect(input).toHaveValue('');
    await dialog.getByRole('button', {name: copy.cancel, exact: true}).click();
    await expect(dialog).toHaveCount(0);
    await expect(page.getByRole('alert').filter({hasText: copy.cancelled})).toBeVisible();
    if (lang === 'uk') {
      await page.getByRole('button', {name: 'Вибрати мову'}).press('Enter');
      await page.getByRole('menuitemradio', {name: 'English'}).press('Enter');
      await expect(dash.getByRole('button', {name: 'Actions', exact: true})).toBeVisible();
      await page.getByRole('button', {name: 'Choose language'}).press('Enter');
      await page.getByRole('menuitemradio', {name: 'Русский'}).press('Enter');
      await expect(dash.getByRole('button', {name: 'Действия', exact: true})).toBeVisible();
    }
    expect(payments).toBe(1);
    expect(confirmations).toEqual(method === 'totp'
      ? [{code: '000000'}, {code: '123456'}]
      : [{password: 'fixture-password'}, {password: 'retry-password'}]);
  });
}

test('Ukrainian payments localize table controls, amounts and recovery', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  const waiting = {provider: 'fixture-gateway', amount: 1234.56, currency: 'RUB',
    status: 'pending', fulfillment_status: 'pending', fulfillment_attempts: 0};
  const retryable = {...waiting, id: 42, status: 'paid', fulfillment_status: 'failed',
    fulfillment_attempts: 1, fulfillment_terminal: false};
  const rows = [retryable, ...Array.from({length: 19}, (_, index) => ({...waiting, id: 100 + index})),
    {...waiting, id: 200, status: 'refunded', fulfillment_status: 'completed'}];
  let posts = 0;
  let reads = 0;
  await page.route('**/api/admin/payments', route => {
    reads++;
    return route.fulfill({json: rows});
  });
  await page.route('**/api/admin/payments/42/retry', route => {
    expect(route.request().method()).toBe('POST');
    if (++posts === 1) return route.fulfill({status: 409, json: {detail: 'Order no longer eligible'}});
    retryable.fulfillment_status = 'completed';
    return route.fulfill({json: {ok: true, status: 'completed'}});
  });
  await openSummary(page, zeroAnalytics, {nodes: []}, 'uk');
  await page.evaluate(() => { location.hash = 'payments'; });
  await expect(page.locator('main h1')).toHaveText('Платежі');
  const table = page.getByRole('table', {name: 'Платежі', exact: true});
  await expect(table.getByRole('columnheader')).toHaveText([
    'ID', 'Провайдер', 'Сума', 'Платіж', 'Надання доступу', 'Спроби', 'Дія',
  ]);
  const next = page.getByRole('button', {name: 'Далі', exact: true});
  await next.press('Enter');
  await expect(table.getByRole('cell', {name: 'повернено', exact: true})).toBeVisible();
  expect(reads).toBe(1);

  const search = page.getByRole('textbox', {name: 'Пошук: Платежі', exact: true});
  await search.fill('no matching payment');
  await expect(table.getByText('За вашим запитом нічого не знайдено')).toBeVisible();
  await search.fill('1234.56');
  await expect(table.getByRole('cell', {name: '42', exact: true})).toBeVisible();
  await search.fill('42');
  const row = table.getByRole('row').filter({has: page.getByRole('cell', {name: '42', exact: true})});
  await expect(row.getByRole('cell')).toHaveText(['42', 'fixture-gateway', '1 234,56 RUB', 'сплачено', 'помилка', '1', 'Повторити']);
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);

  const retry = row.getByRole('button', {name: 'Повторити', exact: true});
  await retry.press('Enter');
  const alert = page.getByRole('alert').filter({hasText: 'Повтор недоступний. Оновіть список платежів.'});
  await expect(alert).toBeVisible();
  expect([posts, reads]).toEqual([1, 1]);
  await page.setViewportSize({width: 1100, height: 844});
  await captureDocumentation(page, 'admin/payments-retry-uk.png', page.locator('.content-wrap'));

  await page.getByRole('button', {name: 'Вибрати мову', exact: true}).press('Enter');
  await page.getByRole('menuitemradio', {name: 'English', exact: true}).press('Enter');
  await expect(page.getByRole('textbox', {name: 'Search: Payments', exact: true})).toHaveValue('42');
  await page.getByRole('button', {name: 'Choose language', exact: true}).press('Enter');
  await page.getByRole('menuitemradio', {name: 'Українська (частково)'}).press('Enter');
  await expect(search).toHaveValue('42');

  await retry.press('Enter');
  await expect(page.locator('[data-fulfillment-result]')).toContainText('Надання доступу за платежем №42 підтверджено.');
  await expect(table.getByRole('row').filter({has: page.getByRole('cell', {name: '42', exact: true})})
    .getByRole('cell', {name: 'завершено', exact: true})).toBeVisible();
  await expect(retry).toHaveCount(0);
  expect([posts, reads]).toEqual([2, 2]);
});

test('payment fulfilment blocks competing actions and handles a stale order in English', async ({page}) => {
  let posts = 0;
  let release!: () => void;
  const pending = new Promise<void>(resolve => { release = resolve; });
  const row = {id: 42, status: 'paid', provider: 'test', amount: 10, currency: 'RUB',
    fulfillment_status: 'failed', fulfillment_attempts: 1, fulfillment_terminal: false};
  await page.route('**/api/admin/payments', route => route.fulfill({json: [row]}));
  await page.route('**/api/admin/payments/42/retry', async route => {
    posts++;
    await pending;
    return route.fulfill({status: 409, json: {detail: 'Order no longer eligible'}});
  });
  await openSummary(page, zeroAnalytics, {nodes: []}, 'en');
  await page.locator('.sidebar nav').getByRole('button', {name: 'Payments', exact: true}).click();
  const button = page.getByRole('button', {name: 'Retry', exact: true});
  const reconcile = page.getByRole('button', {name: 'Reconcile payments'});
  await button.click();
  try {
    await expect.poll(() => posts).toBe(1);
    await expect(button).toBeDisabled();
    await expect(reconcile).toBeDisabled();
  } finally { release(); }
  await expect(page.getByRole('alert').filter({hasText: 'Retry unavailable. Refresh the payments list.'})).toBeVisible();
  await expect(page.locator('[data-fulfillment-result]')).toHaveCount(0);
  await expect(reconcile).toBeEnabled();
  expect(posts).toBe(1);
});
