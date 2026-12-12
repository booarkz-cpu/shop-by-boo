import {expect, test, type Page} from '@playwright/test';
import {EXTRA_SECTIONS, SECTION_GROUPS, type SectionGroup} from '../src/sections';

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
