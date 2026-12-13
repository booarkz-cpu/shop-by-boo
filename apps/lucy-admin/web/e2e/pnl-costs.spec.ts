import {expect, test} from '@playwright/test';

for (const width of [1440, 390]) {
  test(`external costs persist and roll back in P&L at ${width}px`, async ({page}) => {
    await page.setViewportSize({width, height: 900});
    await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
    await page.goto('/');
    await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
    await page.getByLabel('Пароль', {exact: true}).fill('browser-only-password');
    await page.getByRole('button', {name: 'Войти', exact: true}).click();
    await expect(page.locator('.hub-card').first()).toBeVisible();
    if (width < 600) await page.getByRole('button', {name: 'Открыть меню', exact: true}).click();
    await page.locator('.sidebar nav').getByRole('button', {name: 'Аналитика продаж', exact: true}).click();
    const category = page.getByLabel('Статья расхода', {exact: true});
    await expect(category).toBeVisible();
    await category.selectOption('ci');
    const vendor = `CI-${width}`;
    await page.getByLabel('Поставщик расхода').fill(vendor);
    await page.getByLabel('Сумма расхода, ₽').fill('12.34');
    const summary = page.getByRole('table', {name: 'Расходы по статьям'});
    const ci = summary.getByRole('row').filter({hasText: 'Сборки и тесты (CI)'});
    const before = await ci.locator('td').first().innerText();
    const written = page.waitForResponse(r => r.url().endsWith('/api/admin/pnl/costs') && r.request().method() === 'POST');
    await page.getByRole('button', {name: 'Добавить расход', exact: true}).click();
    const response = await written;
    expect(response.ok()).toBeTruthy();
    const id = (await response.json()).id;
    const row = page.locator(`[data-cost-id="${id}"]`);
    await expect(row).toContainText(vendor);
    await expect(ci.locator('td').first()).toHaveText(((before === '—' ? 0 : Number(before)) + 12.34).toFixed(2));
    expect(await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth)).toBeLessThanOrEqual(1);
    await row.getByRole('button', {name: 'Удалить'}).click();
    await expect(row).toHaveCount(0);
    await expect(ci.locator('td').first()).toHaveText(before);
  });
}
