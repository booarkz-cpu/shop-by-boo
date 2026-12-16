import {expect, test} from '@playwright/test';
import type {Page} from '@playwright/test';

// v28.60.0 (stage 6): the 30 modules, the roles × permissions table and the audit log search.
async function signIn(page: Page, lang: 'ru' | 'en' = 'ru') {
  await page.addInitScript(locale => localStorage.setItem('rw_lang', locale), lang);
  await page.goto('/');
  await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
  await page.getByLabel(lang === 'ru' ? 'Пароль' : 'Password', {exact: true}).fill('browser-only-password');
  await page.getByRole('button', {name: lang === 'ru' ? 'Войти' : 'Sign in', exact: true}).click();
  await expect(page.locator('.hub-card').first()).toBeVisible();
}

test('admin center lists the 30 modules and opens a section from the table', async ({page}) => {
  await signIn(page);
  await page.locator('.sidebar').getByRole('button', {name: /Админ-центр/}).click();
  const center = page.locator('[data-control-center]');
  await expect(center.locator('tbody tr')).toHaveCount(30);
  // v28.69.0: every module of the master task has its section.
  await expect(center.locator('tr[data-status="NOT_STARTED"]')).toHaveCount(0);
  await expect(center.locator('tr[data-module="Node Extensions"]')).toContainText('Расширения Remnawave');
  await expect(center.locator('tr[data-module="Domains"]')).toContainText('Домены и сертификаты');
  await center.locator('tr[data-module="Tariffs"]').getByRole('button', {name: 'Тарифы', exact: true}).click();
  await expect(page.getByRole('heading', {level: 1, name: 'Тарифы'})).toBeVisible();
});

for (const [lang, heading, next, loading, firstPage, finalPage] of [
  ['ru', 'Журнал действий', 'Дальше', 'Загрузка журнала…', 'Страница 1', 'Страница 2'],
  ['en', 'Activity log', 'Next', 'Loading activity log…', 'Page 1', 'Page 2'],
] as const) {
  test(`audit pagination keeps keyboard focus and retries after a failed request (${lang})`, async ({page}) => {
    let attempts = 0;
    let releaseFirstAttempt!: () => void;
    const firstAttempt = new Promise<void>(resolve => { releaseFirstAttempt = resolve; });
    await page.route('**/api/admin/audit?*', async route => {
      const requestedPage = new URL(route.request().url()).searchParams.get('page');
      if (requestedPage === '1') {
        await route.fulfill({json: Array.from({length: 50}, (_, id) => ({id, action: 'demo.first'}))});
      } else if (++attempts === 1) {
        await firstAttempt;
        await route.fulfill({status: 503, json: {detail: 'Temporary test outage'}});
      } else {
        await route.fulfill({json: [{id: 51, action: 'demo.second'}]});
      }
    });

    await signIn(page, lang);
    await page.locator('.sidebar').getByRole('button', {name: heading}).click();
    await page.setViewportSize({width: 390, height: 840});
    const log = page.locator('[data-audit-log]');
    const button = log.getByRole('button', {name: next, exact: true});
    await expect(button).toBeEnabled();
    try {
      await button.focus();
      await page.keyboard.press('Enter');
      await expect.poll(() => attempts).toBe(1);
      await expect(button).toBeFocused();
      await expect(button).toBeDisabled();
      await expect(log.getByRole('status')).toHaveText(loading);
      await page.keyboard.press('Enter');
    } finally {
      releaseFirstAttempt();
    }

    await expect(log.getByRole('alert')).toBeVisible();
    expect(attempts).toBe(1);
    await expect(log.getByRole('status')).toHaveText(firstPage);
    await expect(button).toBeFocused();
    await page.keyboard.press('Enter');
    await expect(log.getByRole('status')).toHaveText(finalPage);
    await expect(log.getByText('demo.second')).toBeVisible();
    await expect(log.getByRole('alert')).toHaveCount(0);
    await expect(button).toBeFocused();
    await expect(button).toBeDisabled();
    expect(attempts).toBe(2);
  });
}

test('roles table and audit log search are in «Безопасность»', async ({page}) => {
  await signIn(page);
  await page.locator('.sidebar').getByRole('button', {name: /Роли и администраторы/}).click();
  const roles = page.locator('[data-roles-matrix]');
  await expect(roles.getByRole('columnheader', {name: 'operator'})).toBeVisible();
  await expect(roles.getByText('Администраторы и роли')).toBeVisible();

  await page.locator('.sidebar').getByRole('button', {name: /Журнал действий/}).click();
  const log = page.locator('[data-audit-log]');
  await expect(log.getByRole('textbox', {name: 'Администратор'})).toBeVisible();
  await log.getByRole('textbox', {name: 'Действие начинается с'}).fill('такого-действия-нет.');
  await log.getByRole('button', {name: 'Найти'}).click();
  await expect(log.getByText('Ничего не найдено.')).toBeVisible();
});
