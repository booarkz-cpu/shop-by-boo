import {expect, test, type Page} from '@playwright/test';

// v28.125.0: «Журнал действий» → «Целостность журнала». The backend is a stub shaped like services/backend/app/audit_seal.py
// (tests/test_audit_seal.py checks the seals on a real table).
const base = {sealed_records: 180, seals: 3, sealed_upto: 180, last_seal_at: '2026-11-12T09:50:00+00:00', unsealed_records: 2, verified_at: null, broken: [], intact: false, every_minutes: 10};

test('audit journal integrity: sealed, checked, a broken range is shown', async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/');
  await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
  await page.getByLabel('Пароль', {exact: true}).fill('browser-only-password');
  await page.getByRole('button', {name: 'Войти', exact: true}).click();
  await expect(page.locator('.hub-card').first()).toBeVisible();

  let checks = 0;
  await page.route('**/api/admin/audit-seal', (r: any) => r.fulfill({json: base}));
  await page.route('**/api/admin/audit-seal/verify', (r: any) => {
    checks += 1;
    return r.fulfill({json: checks === 1
      ? {...base, verified_at: '2026-11-12T10:00:00+00:00', intact: true}
      : {...base, verified_at: '2026-11-12T10:05:00+00:00', broken: [{from: 61, to: 120, sealed: 60, found: 59, sealed_at: '2026-11-12T09:40:00+00:00'}]}});
  });

  await page.locator('.sidebar').getByRole('button', {name: /Журнал действий/}).click();
  const root = page.locator('[data-audit-seal]');
  await expect(root.locator('[data-seal-summary]')).toHaveText('Ещё не проверялось');
  await expect(root.locator('[data-seal-count]')).toHaveText('180 (по № 180)');
  await expect(root.locator('[data-seal-pending]')).toHaveText('2');
  // The limits are on the page, not only in the documentation.
  await expect(root.getByText('Записи, сделанные после последней печати, ещё не защищены.', {exact: false})).toBeVisible();

  const button = root.getByRole('button', {name: 'Проверить журнал', exact: true});
  await button.click();
  await expect(root.locator('[data-seal-summary]')).toHaveText('Журнал цел');

  await button.click();
  await expect(root.locator('[data-seal-summary]')).toHaveText('Нарушено диапазонов: 1');
  const broken = root.locator('[data-seal-broken="61-120"]');
  await expect(broken).toContainText('61–120');
  await expect(broken.getByRole('cell', {name: '60', exact: true})).toBeVisible();
  await expect(broken.getByRole('cell', {name: '59', exact: true})).toBeVisible();
  // The journal itself is still on the page below.
  await expect(page.locator('[data-audit-log]')).toBeVisible();
});

async function signInForAuditSearch(page: Page, lang: 'ru' | 'en' = 'ru') {
  await page.addInitScript(language => localStorage.setItem('rw_lang', language), lang);
  await page.goto('/');
  await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
  await page.getByLabel(lang === 'en' ? 'Password' : 'Пароль', {exact: true}).fill('browser-only-password');
  await page.getByRole('button', {name: lang === 'en' ? 'Sign in' : 'Войти', exact: true}).click();
  await expect(page.locator('.hub-card').first()).toBeVisible();
}

function auditRow(id: number, target: string) {
  return {id, created_at: '2026-11-12T09:00:00Z', actor: 'browser@example.test', action: 'plan.update', target};
}

test('audit search paginates the submitted filters while the draft changes', async ({page}) => {
  await signInForAuditSearch(page);
  const calls: [string | null, string | null][] = [];
  await page.route(/\/api\/admin\/audit\?/, route => {
    const query = new URL(route.request().url()).searchParams;
    calls.push([query.get('target'), query.get('page')]);
    if (query.get('target') !== 'saved') return route.fulfill({json: []});
    return route.fulfill({json: query.get('page') === '1'
      ? Array.from({length: 50}, (_, index) => auditRow(index + 1, 'saved'))
      : [auditRow(51, 'saved page two')]});
  });

  await page.locator('.sidebar').getByRole('button', {name: /Журнал действий/}).click();
  const log = page.locator('[data-audit-log]');
  await expect(log.getByText('Ничего не найдено.')).toBeVisible();
  const target = log.getByLabel('Цель', {exact: true});
  await target.fill('saved');
  await target.press('Enter');
  const next = log.getByRole('button', {name: 'Дальше', exact: true});
  await expect(next).toBeEnabled();
  await target.fill('unsent');
  await next.press('Enter');
  await expect(log.getByRole('cell', {name: 'saved page two'})).toBeVisible();
  await expect(log.getByText('Страница 2')).toBeVisible();
  await expect(target).toHaveValue('unsent');
  expect(calls.filter(([target]) => target !== null)).toEqual([['saved', '1'], ['saved', '2']]);
});

test('audit search keeps the latest results when an old response arrives last', async ({page}) => {
  await signInForAuditSearch(page);
  let releaseOldResponse!: () => void;
  const oldResponseHeld = new Promise<void>(resolve => { releaseOldResponse = resolve; });
  await page.route(/\/api\/admin\/audit\?/, async route => {
    const target = new URL(route.request().url()).searchParams.get('target');
    if (target === 'slow') await oldResponseHeld;
    await route.fulfill({json: target ? [auditRow(1, target)] : []});
  });

  await page.locator('.sidebar').getByRole('button', {name: /Журнал действий/}).click();
  const log = page.locator('[data-audit-log]');
  await expect(log.getByText('Ничего не найдено.')).toBeVisible();
  const target = log.getByLabel('Цель', {exact: true});
  await target.fill('slow');
  const oldRequest = page.waitForRequest(request => request.url().includes('target=slow'));
  await target.press('Enter');
  await oldRequest;
  try {
    await target.fill('latest');
    await target.press('Enter');
    await expect(log.getByRole('cell', {name: 'latest', exact: true})).toBeVisible();
  } finally {
    releaseOldResponse();
  }
  await page.waitForLoadState('networkidle');
  await expect(log.getByRole('cell', {name: 'latest', exact: true})).toBeVisible();
  await expect(log.getByRole('cell', {name: 'slow', exact: true})).toHaveCount(0);
});
test('audit journal localizes asynchronous search and pagination in English', async ({page}) => {
  await signInForAuditSearch(page, 'en');
  await page.route(/\/api\/admin\/audit\?/, route => {
    const query = new URL(route.request().url()).searchParams;
    if (query.get('target') !== 'Действие') return route.fulfill({json: []});
    return route.fulfill({json: query.get('page') === '1'
      ? Array.from({length: 50}, (_, index) => auditRow(index + 1, 'Действие'))
      : [{...auditRow(51, 'Действие'), result: 'ok'}]});
  });
  await page.locator('.sidebar').getByRole('button', {name: /Activity log/}).click();
  const log = page.locator('[data-audit-log]');
  await expect(log.getByRole('heading', {name: 'Activity log'})).toBeVisible();
  await expect(log.getByText('No results found.')).toBeVisible();
  await expect(log.getByText('Change the search filters or clear the fields.')).toBeVisible();
  await expect(log.getByLabel('Administrator', {exact: true})).toHaveAttribute('placeholder', 'Email or part of it');
  await expect(log.getByLabel('Action starts with', {exact: true})).toHaveAttribute('placeholder', 'For example, payment.');
  await expect(log.getByLabel('From date', {exact: true})).toBeVisible();
  await expect(log.getByLabel('Before date', {exact: true})).toBeVisible();
  await expect(log.getByRole('button', {name: 'Search', exact: true})).toBeVisible();
  await expect(log.getByRole('status')).toHaveText('Page 1');
  const target = log.getByLabel('Target', {exact: true});
  await expect(target).toHaveAttribute('placeholder', 'ID or key');
  await target.fill('Действие');
  await target.press('Enter');
  const next = log.getByRole('button', {name: 'Next', exact: true});
  await expect(next).toBeEnabled();
  await next.press('Enter');
  await expect(log.getByRole('status')).toHaveText('Page 2');
  await expect(log.getByRole('cell', {name: 'Действие', exact: true})).toBeVisible();
  await expect(log.getByRole('cell', {name: 'done', exact: true})).toBeVisible();
  await expect(log.getByRole('button', {name: 'Back', exact: true})).toBeEnabled();
});

test('audit search submits a normalized filter once and permits retry after failure', async ({page}) => {
  await signInForAuditSearch(page);
  let attempts = 0;
  let release!: () => void;
  const held = new Promise<void>(resolve => { release = resolve; });
  await page.route(/\/api\/admin\/audit\?/, async route => {
    const target = new URL(route.request().url()).searchParams.get('target');
    if (!target) return route.fulfill({json: []});
    if (++attempts === 1) {
      await held;
      return route.fulfill({status: 503, json: {detail: 'Temporary outage'}});
    }
    await route.fulfill({json: [auditRow(1, target)]});
  });

  await page.locator('.sidebar').getByRole('button', {name: /Журнал действий/}).click();
  const log = page.locator('[data-audit-log]');
  await expect(log.getByText('Ничего не найдено.')).toBeVisible();
  const input = log.getByLabel('Цель', {exact: true});
  const search = log.getByRole('button', {name: 'Найти', exact: true});
  await input.fill('saved');
  try {
    await input.press('Enter');
    await expect.poll(() => attempts).toBe(1);
    await input.fill(' saved ');
    await input.press('Enter');
    await search.press('Enter');
    await expect(search).toBeDisabled();
    await expect(search).toBeFocused();
  } finally {
    release();
  }
  await expect(log.getByRole('alert')).toBeVisible();
  await expect(input).toHaveValue(' saved ');
  expect(attempts).toBe(1);
  await expect(search).toBeEnabled();
  await page.keyboard.press('Enter');
  await expect(log.getByRole('cell', {name: 'saved', exact: true})).toBeVisible();
  await expect(log.getByRole('alert')).toHaveCount(0);
  expect(attempts).toBe(2);
});
