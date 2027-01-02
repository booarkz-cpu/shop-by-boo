import {captureDocumentation} from './documentation-capture';
import {expect, test} from '@playwright/test';

// v28.112.0: «Серверы → Пул автовыбора». The panel is answered by a stub shaped like services/backend/app/rw_autoselect.py
// (tests/test_rw_autoselect.py runs the same flow against a model of the Remnawave panel).
const DE = '00000001-0000-4000-8000-000000000000', CZ = '00000002-0000-4000-8000-000000000000', OFF = '00000004-0000-4000-8000-000000000000';
const host = (uuid: string, name: string, country: string, extra: object = {}) => ({uuid, name, address: `${country.toLowerCase()}1.example.com`, country,
  in_pool: false, hidden: false, disabled: false, online: true, users_online: 3, nodes: [`${country.toLowerCase()}-1`], ...extra});

function view(state: any) {
  const hosts = [host(DE, 'Германия №1', 'DE'), host(CZ, 'Чехия №1', 'CZ', {online: false, users_online: 0}), host(OFF, 'Выключенный', 'NL', {disabled: true, online: null, users_online: null})]
    .map((h) => ({...h, in_pool: state.hosts.includes(h.uuid), hidden: state.enabled && state.hide_nodes && state.hosts.includes(h.uuid)}));
  const pool = hosts.filter((h) => h.in_pool);
  const published = hosts.map(h => ({...h, distributed: state.enabled && h.in_pool && !h.disabled,
    inbound_in_pool: state.enabled && h.in_pool, node_tiles: h.nodes.map(name => ({name, visible: !h.hidden && !h.disabled}))}));
  return {enabled: state.enabled, name: state.name, algorithm: state.algorithm, hide_nodes: state.hide_nodes, applied_at: state.enabled ? '2026-11-10T20:00:00+00:00' : null,
    checked_at: '2026-11-10T20:00:05+00:00',
    algorithms: {leastPing: 'По задержке — узел с наименьшим временем ответа', leastLoad: 'По нагрузке — узел с самым стабильным ответом за последние замеры',
      roundRobin: 'По кругу — узлы по очереди', random: 'Случайно — любой доступный узел'},
    tile_host: state.enabled && state.hide_nodes ? DE : null,
    tile: {exists: state.enabled, name: state.enabled ? state.name : null, visible: state.enabled, formats_excluded: []},
    stats: {hosts_total: 2, in_subscription: hosts.filter((h) => !h.disabled && !h.hidden).length, distributed: published.filter(h => h.distributed).length, pool_total: pool.length, pool_served: pool.length,
      pool_online: pool.filter((h) => h.online).length, pool_offline: pool.filter((h) => h.online === false).length, pool_unknown: 0,
      excluded: 2 - pool.length, missing: []},
    json_at_base: false, hosts:published};
}

test('auto-selection pool: choose nodes, switch on, hide, refresh, reset the template, remove', async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/');
  await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
  await page.getByLabel('Пароль', {exact: true}).fill('browser-only-password');
  await page.getByRole('button', {name: 'Войти', exact: true}).click();
  await expect(page.locator('.hub-card').first()).toBeVisible();

  const state: any = {enabled: false, name: '⚡ Автовыбор', algorithm: 'leastPing', hide_nodes: false, hosts: []};
  const sent: any[] = [];
  let refreshed = 0;
  await page.route('**/api/admin/rw/autoselect', (r: any) => {
    const method = r.request().method();
    if (method === 'PUT') { const body = r.request().postDataJSON(); sent.push(body); Object.assign(state, body, {enabled: true}); }
    if (method === 'DELETE') Object.assign(state, {enabled: false, hide_nodes: state.hide_nodes});
    return r.fulfill({json: view(state)});
  });
  await page.route('**/api/admin/rw/autoselect/refresh', (r: any) => { refreshed += 1; return r.fulfill({json: view(state)}); });
  let resets = 0;
  await page.route('**/api/admin/rw/autoselect/reset-template', (r: any) => {
    resets += 1;
    return r.fulfill({json: {...view(state), template_changed: resets === 1}});
  });
  page.on('dialog', (d: any) => d.accept());

  await page.locator('.sidebar').getByRole('button', {name: /Пул автовыбора/}).click();
  const root = page.locator('[data-autoselect]');
  await expect(root.getByText('Плитки нет')).toBeVisible();
  await expect(root.locator('[data-stat="subscription"]')).toContainText('Видны в подписке: 2/2');
  // Real state per node; a disabled host cannot be chosen; the panel setting is reported, not hidden.
  await expect(root.locator(`[data-host="${CZ}"]`)).toContainText('не на связи');
  await expect(root.getByLabel('В пуле: Выключенный', {exact: true})).toBeDisabled();
  await expect(root.getByText('Формат Xray JSON не основной')).toBeVisible();
  const start = root.getByRole('button', {name: 'Включить leastPing'});
  await expect(start).toBeDisabled();  // nothing chosen yet

  await root.getByRole('button', {name: 'Выбрать все', exact: true}).click();
  await root.getByLabel('Алгоритм', {exact: true}).selectOption('leastLoad');
  await root.getByLabel('Имя плитки', {exact: true}).fill('🚀 Быстрый');
  await expect(root.getByText('В Clash, Mihomo, sing-box и Base64 плитка не показывается')).toBeVisible();
  await root.getByRole('button', {name: 'Включить leastLoad'}).click();
  await expect(root.getByText('Плитка включена')).toBeVisible();
  expect(sent[0]).toEqual({name: '🚀 Быстрый', algorithm: 'leastLoad', hide_nodes: false, hosts: [DE, CZ]});
  await expect(root.locator('[data-stat="pool"]')).toContainText('В пуле: 2/2');
  await expect(root.locator('[data-stat="pool"]')).toContainText('на связи 1, не на связи 1');

  await root.getByLabel('Скрыть узлы пула из списка приложения', {exact: true}).check();
  await expect(root.getByText('плитка получает адрес первого узла на связи с панелью')).toBeVisible();  // the honest limit of other formats
  await root.getByRole('button', {name: 'Сохранить и обновить пул'}).click();
  await expect(root.locator('[data-stat="subscription"]')).toContainText('Видны в подписке: 0/2');
  await expect(root.locator('[data-stat="distributed"]')).toContainText('2/2');
  const germany = root.locator(`[data-host="${DE}"]`);
  await expect(germany.locator('[data-node-tile]')).toContainText('Открытая плитка — нет');
  await expect(germany.locator('[data-inbound]')).toHaveText('да');
  await expect(germany.locator('[data-distributed]')).toHaveText('Через пул — да');
  expect(sent[1].hide_nodes).toBe(true);
  await expect(root.locator('[data-stat="tile-host"]')).toContainText('Германия №1');

  await root.getByRole('button', {name: 'Обновить пул', exact: true}).click();
  await expect.poll(() => refreshed).toBe(1);
  // «Сбросить шаблон»: the answer says whether the template had to be written again.
  await root.getByRole('button', {name: 'Сбросить шаблон', exact: true}).click();
  await expect(page.getByText('Шаблон пула записан заново')).toBeVisible();
  await root.getByRole('button', {name: 'Сбросить шаблон', exact: true}).click();
  await expect(page.getByText('Шаблон пула уже совпадал с сохранённым выбором')).toBeVisible();
  expect(resets).toBe(2);
  await root.getByRole('button', {name: 'Убрать плитку', exact: true}).click();
  await expect(root.getByText('Плитки нет')).toBeVisible();
  await expect(root.getByRole('button', {name: 'Убрать плитку', exact: true})).toHaveCount(0);
  await expect(root.locator('[data-stat="tile-host"]')).toHaveCount(0);
  await expect(germany.getByRole('checkbox')).toBeChecked();
  await expect(germany.locator('[data-node-tile]')).toContainText('Открытая плитка — да');
  await expect(germany.locator('[data-inbound]')).toHaveText('нет');
  await expect(germany.locator('[data-distributed]')).toHaveText('Через пул — нет');
  await expect(root.locator('[data-stat="distributed"]')).toContainText('0/2');
});

test('auto-selection waits for server confirmation and keeps the last confirmed state after a failed save', async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/');
  await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
  await page.getByLabel('Пароль', {exact: true}).fill('browser-only-password');
  await page.getByRole('button', {name: 'Войти', exact: true}).click();
  await expect(page.locator('.hub-card').first()).toBeVisible();

  const state = {enabled: false, name: '⚡ Автовыбор', algorithm: 'leastPing', hide_nodes: false, hosts: [] as string[]};
  let reads = 0;
  let writes = 0;
  let readsBeforeFailure = 0;
  let rejectFirstSave!: () => void;
  const firstSave = new Promise<void>((resolve) => { rejectFirstSave = resolve; });
  await page.route('**/api/admin/rw/autoselect', async (route) => {
    if (route.request().method() === 'GET') {
      reads += 1;
      await route.fulfill({json: view(state)});
      return;
    }
    expect(route.request().method()).toBe('PUT');
    expect(route.request().postDataJSON().hosts).toEqual([DE]);
    writes += 1;
    if (writes === 1) {
      readsBeforeFailure = reads;
      await firstSave;
      await route.fulfill({status: 503, json: {detail: 'Тестовый отказ сохранения'}});
      return;
    }
    Object.assign(state, route.request().postDataJSON(), {enabled: true});
    await route.fulfill({json: view(state)});
  });

  await page.locator('.sidebar').getByRole('button', {name: /Пул автовыбора/}).click();
  const panel = page.locator('[data-autoselect]');
  const germany = panel.getByRole('checkbox', {name: 'В пуле: Германия №1', exact: true});
  const enable = panel.getByRole('button', {name: 'Включить leastPing', exact: true});
  await expect(panel.getByText('Плитки нет', {exact: true})).toBeVisible();
  await germany.press('Space');
  await expect(germany).toBeChecked();
  await enable.press('Enter');
  try {
    await expect.poll(() => writes).toBe(1);
    await expect(panel.getByRole('button', {name: 'Выполняется…', exact: true})).toBeDisabled();
    await expect(panel.getByText('Плитки нет', {exact: true})).toBeVisible();
    await expect(panel.getByText('Плитка включена', {exact: true})).toHaveCount(0);
  } finally {
    rejectFirstSave();
  }

  await expect(page.getByRole('alert').filter({hasText: 'Тестовый отказ сохранения'})).toBeVisible();
  await expect.poll(() => reads).toBeGreaterThan(readsBeforeFailure);
  await expect(panel.getByText('Плитки нет', {exact: true})).toBeVisible();
  await expect(germany).not.toBeChecked();
  await expect(enable).toBeDisabled();

  await germany.press('Space');
  await enable.press('Enter');
  await expect(panel.getByText('Плитка включена', {exact: true})).toBeVisible();
  expect(writes).toBe(2);
});

test('auto-selection node table localizes controls and distinguishes zero from unavailable counts', async ({page}) => {
  await page.setViewportSize({width:390,height:844});
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'en'));
  const base = view({enabled: false, name: 'Auto', algorithm: 'leastPing', hide_nodes: false, hosts: []});
  const fixture = {...base, stats: {...base.stats, distributed: null},
    hosts: base.hosts.map(row => ({...row, distributed: null, inbound_in_pool: null,
      users_online: row.uuid === DE ? null : row.users_online}))};
  const methods: string[] = [];
  await page.route('**/api/admin/rw/autoselect', route => {
    methods.push(route.request().method());
    return route.fulfill({json:fixture});
  });
  await page.goto('/');
  await page.locator('input[type="email"]').fill('browser@example.test');
  await page.locator('input[type="password"]').fill('browser-only-password');
  await page.locator('form button[type="submit"]').click();
  await expect(page.locator('.hub-card').first()).toBeVisible();
  await page.evaluate(() => { location.hash = '#autoselect'; });

  const pool = page.locator('[data-autoselect]');
  const germany = pool.locator(`[data-host="${DE}"]`);
  const czechia = pool.locator(`[data-host="${CZ}"]`);
  const settings = pool.getByRole('region', {name:'Tile settings', exact:true});
  await expect(settings.getByRole('heading', {name:'Tile', exact:true})).toBeVisible();
  await settings.getByRole('textbox', {name:'Tile name', exact:true}).fill('Fast route');
  await settings.getByRole('combobox', {name:'Algorithm', exact:true}).selectOption({label:'Round robin — use nodes in turn (roundRobin)'});
  await settings.getByRole('checkbox', {name:'Hide pool nodes from the app list', exact:true}).check();
  await expect(settings.getByText('The client will see only the tile.', {exact:false})).toBeVisible();
  await expect(pool.getByRole('columnheader', {name:'Connected clients', exact:true})).toBeVisible();
  await expect(germany.getByRole('cell').nth(3)).toHaveText('—');
  await expect(czechia.getByRole('cell').nth(3)).toHaveText('0');
  await expect(germany.getByRole('cell').nth(2)).toHaveText('Connected');
  await expect(czechia.getByRole('cell').nth(2)).toHaveText('Disconnected');
  await expect(germany.locator('[data-node-tile]')).toHaveText('de-1 · Visible tile — yes');
  await expect(pool.locator('[data-stat="distributed"]')).toContainText('Distributed via Xray JSON No data');
  await expect(germany.locator('[data-distributed]')).toHaveText('Via pool — No data');
  await expect(germany.locator('[data-inbound]')).toHaveText('No data');
  await expect(pool.locator(`[data-host="${OFF}"]`).getByRole('cell').nth(4)).toContainText('disabled');
  const pick = germany.getByRole('checkbox', {name:'In pool: Германия №1', exact:true});
  await pick.focus();
  await pick.press('Space');
  await expect(pick).toBeChecked();
  await expect(pick).toBeFocused();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(391);

  await page.getByRole('button', {name:'Choose language'}).click();
  await page.getByRole('menuitemradio', {name:'Українська (частково)'}).press('Enter');
  const ukrainianSettings = pool.getByRole('region', {name:'Налаштування плитки', exact:true});
  await expect(ukrainianSettings.getByRole('textbox', {name:'Назва плитки', exact:true})).toHaveValue('Fast route');
  await expect(ukrainianSettings.getByRole('combobox', {name:'Алгоритм', exact:true})).toHaveValue('roundRobin');
  await expect(ukrainianSettings.getByRole('option', {name:'По колу — вузли по черзі (roundRobin)', exact:true})).toBeAttached();
  await expect(ukrainianSettings.getByRole('checkbox', {name:'Приховати вузли пулу зі списку застосунку', exact:true})).toBeChecked();
  const ukrainianTable = pool.getByRole('table', {name:'Вузли пулу', exact:true});
  await expect(ukrainianTable.getByRole('columnheader')).toHaveText([
    'У пулі', 'Вузол', 'Стан', 'Клієнтів', 'У списку клієнта', 'Вхідне підключення в пулі',
  ]);
  const ukrainianPick = germany.getByRole('checkbox', {name:'У пулі: Германия №1', exact:true});
  await expect(ukrainianPick).toBeChecked();
  await ukrainianPick.press('Space');
  await expect(ukrainianPick).not.toBeChecked();
  await ukrainianPick.press('Space');
  await expect(ukrainianPick).toBeChecked();
  await expect(ukrainianPick).toBeFocused();
  await expect(germany.getByRole('cell').nth(3)).toHaveText('—');
  await expect(czechia.getByRole('cell').nth(3)).toHaveText('0');
  await expect(germany.locator('[data-distributed]')).toHaveText('Через пул — даних немає');
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(391);
  await page.setViewportSize({width: 1280, height: 900});
  await captureDocumentation(page, 'admin/autoselect-nodes-uk.png', pool.getByRole('region', {name:'Вузли пулу', exact:true}));
  await page.setViewportSize({width: 390, height: 844});

  await page.getByRole('button', {name:'Вибрати мову', exact:true}).click();
  await page.getByRole('menuitemradio', {name:/Russian|Русский/}).click();
  const russianSettings = pool.getByRole('region', {name:'Настройки плитки', exact:true});
  await expect(russianSettings.getByRole('textbox', {name:'Имя плитки', exact:true})).toHaveValue('Fast route');
  await expect(russianSettings.getByRole('combobox', {name:'Алгоритм', exact:true})).toHaveValue('roundRobin');
  await expect(russianSettings.getByRole('checkbox', {name:'Скрыть узлы пула из списка приложения', exact:true})).toBeChecked();
  await expect(pool.getByRole('columnheader', {name:'Клиентов', exact:true})).toBeVisible();
  await expect(germany.getByRole('checkbox', {name:'В пуле: Германия №1', exact:true})).toBeChecked();
  await expect(germany.locator('[data-distributed]')).toHaveText('Через пул — нет данных');
  await expect(germany.getByRole('cell').nth(3)).toHaveText('—');
  expect(methods.length).toBeGreaterThan(0);
  expect(new Set(methods)).toEqual(new Set(['GET']));
});

test('auto-selection summarizes distribution and confirms changes in Ukrainian', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'uk'));
  const base = view({enabled: true, name: 'Auto', algorithm: 'leastPing', hide_nodes: true, hosts: [DE]});
  const fixture = {...base, stats: {...base.stats, in_subscription: 1200, hosts_total: 1250,
    distributed: 0, pool_online: 0, pool_unknown: 1, missing: [CZ]}, hosts: base.hosts.map(row =>
    row.uuid === DE ? {...row, online: null} : row)};
  const reads: string[] = [];
  let available = false;
  await page.route('**/api/admin/rw/autoselect', route => {
    reads.push(route.request().method());
    return available ? route.fulfill({json: fixture}) :
      route.fulfill({status: 503, json: {detail: 'Fixture panel offline'}});
  });
  const mutations: string[] = [];
  await page.route(/\/api\/admin\/rw\/autoselect\/(refresh|reset-template)$/, route => {
    mutations.push(route.request().method());
    return route.fulfill({status: 409, json: {detail: 'Fixture mutation unexpected'}});
  });
  await page.goto('/');
  await page.locator('input[type="email"]').fill('browser@example.test');
  await page.locator('input[type="password"]').fill('browser-only-password');
  await page.locator('form button[type="submit"]').click();
  await expect(page.locator('.hub-card').first()).toBeVisible();
  await page.evaluate(() => { location.hash = '#autoselect'; });

  const pool = page.locator('[data-autoselect]');
  const offline = pool.getByRole('status').filter({hasText: 'Немає зв’язку з панеллю'});
  await expect(offline).toContainText('Fixture panel offline');
  available = true;
  await pool.getByRole('button', {name:'Повторити', exact:true}).press('Enter');
  const summary = pool.getByRole('region', {name:'Пул автовибору', exact:true});
  await expect(summary.locator('[data-stat="subscription"]')).toContainText('Видно в підписці: 1 200/1 250');
  await expect(summary.locator('[data-stat="distributed"]')).toContainText('0/1 250');
  await expect(summary.locator('[data-stat="pool"]')).toContainText('даних немає: 1');
  await expect(summary.locator('[data-stat="tile-host"]')).toContainText('Германия №1');
  await expect(summary.locator('[data-stat="tile-host"]')).toContainText('Немає даних про зв’язок із панеллю');
  await expect(summary.getByText('Видалено з панелі: 1', {exact:true})).toBeVisible();
  await expect(summary.getByText('Xray JSON не є основним форматом', {exact:true})).toBeVisible();
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(391);

  for (const [action, question] of [
    ['Скинути шаблон', 'Скинути шаблон пулу?'],
    ['Прибрати плитку', 'Прибрати плитку «Автовибір»?'],
  ]) {
    const confirmation = page.waitForEvent('dialog').then(async dialog => {
      const text = dialog.message();
      await dialog.dismiss();
      return text;
    });
    const button = pool.getByRole('button', {name:action, exact:true});
    await button.press('Enter');
    expect(await confirmation).toContain(question);
    await expect(button).toBeFocused();
  }
  expect(new Set(reads)).toEqual(new Set(['GET']));
  expect(mutations).toEqual([]);

  await page.setViewportSize({width: 1280, height: 900});
  await captureDocumentation(page, 'admin/autoselect-summary-uk.png', summary);
});

test.describe('auto-selection timestamps', () => {
  test.use({timezoneId: 'Asia/Tokyo'});

  test('use the interface language and the browser time zone', async ({page}) => {
    await page.addInitScript(() => localStorage.setItem('rw_lang', 'en'));
    const fixture = {...view({enabled: true, name: 'Auto', algorithm: 'leastPing', hide_nodes: false, hosts: [DE]}),
      applied_at: '2026-11-18T20:00:00', checked_at: '2026-11-19T01:00:05+05:00'};
    await page.route('**/api/admin/rw/autoselect', route => route.fulfill({json: fixture}));
    await page.goto('/');
    await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
    await page.locator('input[type="password"]').fill('browser-only-password');
    await page.locator('form button[type="submit"]').click();

    await expect(page.locator('.hub-card').first()).toBeVisible();
    await page.evaluate(() => { location.hash = '#autoselect'; });

    const summary = page.locator('[data-autoselect] .intel-warnings li').first();
    const applied = summary.locator('time[datetime="2026-11-18T20:00:00.000Z"]');
    const checked = summary.locator('time[datetime="2026-11-18T20:00:05.000Z"]');
    await expect(summary).toContainText('Tile enabled');
    await expect(summary).toContainText('Applied 19/11/2026, 05:00:00.');
    await expect(summary).toContainText('Panel data as of 19/11/2026, 05:00:05.');
    await expect(applied).toHaveText('19/11/2026, 05:00:00');
    await expect(checked).toHaveText('19/11/2026, 05:00:05');

    await page.getByRole('button', {name: 'Choose language'}).click();
    await page.getByRole('menuitemradio', {name:'Українська (частково)'}).press('Enter');
    await expect(summary).toContainText('Застосовано 19.11.26, 05:00:00.');
    await expect(summary).toContainText('Дані панелі станом на 19.11.26, 05:00:05.');
    await expect(applied).toHaveText('19.11.26, 05:00:00');
    await expect(checked).toHaveText('19.11.26, 05:00:05');
    await page.getByRole('button', {name:'Вибрати мову', exact:true}).click();
    await page.getByRole('menuitemradio', {name: /Russian|Русский/}).click();
    await expect(summary).toContainText('Применено 19.11.2026, 05:00:00.');
    await expect(summary).toContainText('Данные панели на 19.11.2026, 05:00:05.');
    await expect(applied).toHaveText('19.11.2026, 05:00:00');
    await expect(checked).toHaveText('19.11.2026, 05:00:05');
  });
});

const adminRecoveryCases = [
  {lang: 'ru', stored: true, title: 'Раздел не удалось открыть', retry: 'Попробовать снова', reload: 'Перезагрузить панель', pool: 'Узлы пула'},
  {lang: 'en', stored: true, title: 'The page could not open', retry: 'Try again', reload: 'Reload the admin panel', pool: 'Pool nodes'},
  {lang: 'en', stored: false, title: 'The page could not open', retry: 'Try again', reload: 'Reload the admin panel', pool: 'Pool nodes'},
] as const;

for (const {lang, stored, title, retry, reload, pool} of adminRecoveryCases) {
  test(`admin render recovery supports keyboard in ${lang} with language storage ${stored ? 'available' : 'unavailable'}`, async ({page}) => {
    await page.setViewportSize({width: 390, height: 844});
    await page.addInitScript(({lang, stored}) => {
      if (stored) {
        localStorage.setItem('rw_lang', lang);
        Object.defineProperty(navigator, 'language', {value: lang === 'ru' ? 'en-US' : 'ru-RU'});
        return;
      }
      Object.defineProperty(navigator, 'language', {value: 'en-US'});
      const getItem = Storage.prototype.getItem;
      Storage.prototype.getItem = function (key) {
        if (key === 'rw_lang') throw new DOMException('Fixture storage unavailable', 'SecurityError');
        return getItem.call(this, key);
      };
    }, {lang, stored});

    const fixture = view({enabled: false, name: 'Auto', algorithm: 'leastPing', hide_nodes: false, hosts: []});
    let failing = true;
    const methods: string[] = [];
    await page.route('**/api/admin/rw/autoselect', route => {
      methods.push(route.request().method());
      return route.fulfill({json: failing ? {...fixture, stats: null} : fixture});
    });
    await page.goto('/');
    await page.locator('input[type="email"]').fill('browser@example.test');
    await page.locator('input[type="password"]').fill('browser-only-password');
    await page.locator('form button[type="submit"]').click();
    await expect(page.locator('.hub-card').first()).toBeVisible();
    await page.evaluate(() => { location.hash = '#autoselect'; });

    const recovery = page.getByRole('region', {name: title, exact: true});
    const heading = recovery.getByRole('heading', {name: title, level: 2});
    await expect(recovery).toHaveAttribute('lang', lang);
    await expect(heading).toBeFocused();
    await expect(recovery).not.toContainText('in_subscription');
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
    await page.keyboard.press('Tab');
    await expect(recovery.getByRole('button', {name: retry, exact: true})).toBeFocused();
    await page.keyboard.press('Tab');
    await expect(recovery.getByRole('button', {name: reload, exact: true})).toBeFocused();
    await page.keyboard.press('Shift+Tab');
    failing = false;
    await page.keyboard.press('Enter');
    await expect(page.getByRole('region', {name: pool, exact: true})).toBeVisible();
    await expect(recovery).toHaveCount(0);
    expect(methods.length).toBeGreaterThanOrEqual(2);
    expect(new Set(methods)).toEqual(new Set(['GET']));
  });
}

test('admin start-up recovery retries with the browser language when storage is denied', async ({page}) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'language', {value: 'en-US'});
    const getItem = Storage.prototype.getItem;
    Storage.prototype.getItem = function (key) {
      if (key === 'rw_theme' || key === 'rw_lang') {
        throw new DOMException('Fixture storage unavailable', 'SecurityError');
      }
      return getItem.call(this, key);
    };
    window.addEventListener('restore-fixture-storage', () => { Storage.prototype.getItem = getItem; }, {once: true});
  });
  await page.goto('/');
  const recovery = page.getByRole('main', {name: 'The admin panel could not open'});
  await expect(recovery).toHaveAttribute('lang', 'en');
  await expect(recovery.getByRole('heading', {level: 1})).toBeFocused();
  await expect(recovery).not.toContainText('Fixture storage unavailable');
  await page.keyboard.press('Tab');
  await expect(recovery.getByRole('button', {name: 'Try again', exact: true})).toBeFocused();
  await page.evaluate(() => window.dispatchEvent(new Event('restore-fixture-storage')));
  await page.keyboard.press('Enter');
  await expect(page.locator('input[type="email"]')).toBeVisible();
  await expect(recovery).toHaveCount(0);
});
