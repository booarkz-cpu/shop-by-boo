import {expect, test} from '@playwright/test';

test('customer pages use the last successful search while a new query is edited or fails', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  const requests: Array<[string, string]> = [];
  await page.route(url => url.pathname === '/api/admin/v41/crm/users', async route => {
    const params = new URL(route.request().url()).searchParams;
    const query = params.get('q') ?? '';
    const number = params.get('page') ?? '1';
    requests.push([query, number]);
    if (query === 'beta') {
      await route.fulfill({status: 503, json: {detail: 'Поиск временно недоступен'}});
      return;
    }
    const rows = Array.from({length: number === '1' ? 50 : 2}, (_, i) => ({
      id: Number(number) * 100 + i, username: `${query || 'initial'}-${number}-${i}`,
    }));
    await route.fulfill({json: rows});
  });
  await page.goto('/');
  await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
  await page.getByLabel('Пароль', {exact: true}).fill('browser-only-password');
  await page.getByRole('button', {name: 'Войти', exact: true}).click();
  await page.getByRole('link', {name: /Клиенты магазина/}).click();
  const desk = page.locator('.customer-desk');
  const search = desk.getByRole('textbox').first();
  await search.fill('alpha');
  await search.press('Enter');
  await expect(desk.getByText('alpha-1-0', {exact: true})).toBeVisible();

  await search.fill('beta');
  const next = desk.getByRole('button', {name: 'Далее', exact: true});
  await next.focus();
  await page.keyboard.press('Enter');
  await expect(desk.getByText('alpha-2-0', {exact: true})).toBeVisible();
  expect(requests.at(-1)).toEqual(['alpha', '2']);
  await expect(next).toBeFocused();

  await search.press('Enter');
  await expect(desk.getByRole('alert')).toContainText('Поиск временно недоступен');
  await expect(desk.getByText('alpha-2-0', {exact: true})).toBeVisible();

  const back = desk.getByRole('button', {name: 'Назад', exact: true});
  await back.focus();
  await page.keyboard.press('Enter');
  await expect(desk.getByText('alpha-1-0', {exact: true})).toBeVisible();
  expect(requests.at(-1)).toEqual(['alpha', '1']);
  await expect(back).toBeFocused();

  await page.getByRole('button', {name: 'Выбрать язык'}).click();
  await page.getByRole('menuitemradio', {name: 'English'}).click();
  await expect(desk.getByRole('textbox', {name: 'Customer search'})).toHaveValue('beta');
  const pages = desk.getByRole('navigation', {name: 'Customer pages'});
  await expect(pages).toContainText('Page 1 · alpha');
  await expect(pages.getByRole('button', {name: 'Next', exact: true})).toBeVisible();
});
