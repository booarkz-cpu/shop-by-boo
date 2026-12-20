import {test, expect} from '@playwright/test';

const endpoint = '/api/admin/push-style';

for (const language of [
  {
    code: 'ru', password: 'Пароль', signIn: 'Войти',
    brand: 'Название в уведомлениях', save: 'Сохранить', saved: 'Стиль push-уведомлений сохранён',
    reset: 'Стандартный стиль', pending: 'Восстанавливаем…',
    confirm: 'Вернуть стандартный стиль push-уведомлений?',
    failed: 'Не удалось восстановить стандартный стиль', restored: 'Стандартный стиль восстановлен',
  },
  {
    code: 'en', password: 'Password', signIn: 'Sign in',
    brand: 'Name shown in notifications', save: 'Save', saved: 'Push notification style saved',
    reset: 'Restore default style', pending: 'Restoring…',
    confirm: 'Restore the default push notification style?',
    failed: 'Could not restore the default style', restored: 'Default style restored',
  },
]) {
  test(`push style reset waits for confirmation from the server (${language.code})`, async ({page}) => {
    const errors: string[] = [];
    page.on('pageerror', (error) => errors.push(error.message));
    await page.addInitScript((code) => localStorage.setItem('rw_lang', code), language.code);
    await page.goto('/#pushStyle');
    await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
    await page.getByLabel(language.password, {exact: true}).fill('browser-only-password');
    await page.getByRole('button', {name: language.signIn, exact: true}).click();

    const editor = page.locator('[data-push-style]');
    const brand = editor.getByRole('textbox', {name: language.brand, exact: true});
    const save = editor.getByRole('button', {name: language.save, exact: true});
    const reset = editor.getByRole('button', {name: language.reset, exact: true});
    const initial = await brand.inputValue();
    const custom = `Corgi test style (${language.code})`;
    const draft = `${custom} draft`;
    await brand.fill(custom);
    await Promise.all([
      page.waitForResponse((response) =>
        new URL(response.url()).pathname === endpoint && response.request().method() === 'GET' && response.ok(),
      ),
      save.click(),
    ]);
    await expect(page.getByRole('alert').filter({hasText: language.saved})).toBeVisible();
    await expect(brand).toHaveValue(custom);
    await brand.fill(draft);

    let deleteRequests = 0;
    let releaseResponse!: () => void;
    const heldResponse = new Promise<void>((resolve) => { releaseResponse = resolve; });
    await page.route(`**${endpoint}`, async (route) => {
      if (route.request().method() !== 'DELETE' || ++deleteRequests > 1) return route.continue();
      await heldResponse;
      await route.fulfill({status: 503, json: {detail: 'HTTP 503'}});
    });

    page.once('dialog', (dialog) => dialog.dismiss());
    await reset.click();
    await expect(reset).toBeEnabled();
    expect(deleteRequests).toBe(0);

    const pendingRequest = page.waitForRequest((request) =>
      new URL(request.url()).pathname === endpoint && request.method() === 'DELETE',
    );
    const confirmation = page.waitForEvent('dialog');
    const keyboardReset = reset.press('Enter');
    const dialog = await confirmation;
    expect(dialog.message()).toBe(language.confirm);
    await dialog.accept();
    await keyboardReset;
    await pendingRequest;
    try {
      await expect(editor.getByRole('button', {name: language.pending, exact: true})).toBeDisabled();
      await expect(save).toBeDisabled();
      await expect(page.getByText(language.restored, {exact: true})).toHaveCount(0);
      await expect(brand).toHaveValue(draft);
    } finally {
      releaseResponse();
    }

    await expect(page.getByRole('alert').filter({hasText: language.failed})).toContainText('HTTP 503');
    await expect(reset).toBeEnabled();
    await expect(save).toBeEnabled();
    await expect(brand).toHaveValue(draft);
    expect((await (await page.request.get(endpoint)).json()).style.brand).toBe(custom);

    page.once('dialog', (dialog) => dialog.accept());
    await reset.click();
    await expect(page.getByRole('alert').filter({hasText: language.restored})).toBeVisible();
    await expect(brand).toHaveValue(initial);
    expect((await (await page.request.get(endpoint)).json()).style.brand).toBe(initial);
    expect(deleteRequests).toBe(2);
    expect(errors).toEqual([]);
  });
}
