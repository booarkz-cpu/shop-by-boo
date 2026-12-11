import {expect, test} from '@playwright/test';
import {captureDocumentation} from './documentation-capture';

test('admin can send a recovered draft only after removing excess files', async ({page}) => {
  const ticket = {id: 42, subject: 'Решено', user_id: 1, status: 'open'};
  const files = Array.from({length: 4}, (_, i) => ({id: i + 1, name: String(i + 1) + '.txt', size: 12}));
  const replies: unknown[] = [];
  const tickets = '**/api/admin/support/tickets';
  await page.route(tickets, route => route.fulfill({json: [ticket]}));
  await page.route(tickets + '/42/messages', route => route.fulfill({json: {messages: [], next_cursor: null, status: 'open'}}));
  await page.route(tickets + '/42/attachments/drafts', route => route.fulfill({json: files}));
  await page.route('**/api/admin/support/attachments/3', route => route.fulfill({json: {ok: true}}));
  await page.route(tickets + '/42/reply', route => {
    replies.push(route.request().postDataJSON());
    return route.fulfill({json: {ok: true}});
  });
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/');
  await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
  await page.getByLabel('Пароль', {exact: true}).fill('browser-only-password');
  await page.getByRole('button', {name: 'Войти', exact: true}).click();
  await page.getByRole('button', {name: 'Обращения клиентов', exact: true}).click();
  await page.getByRole('row').filter({hasText: ticket.subject}).getByRole('button', {name: 'Открыть'}).click();
  const reply = page.getByRole('textbox', {name: 'Ответ', exact: true});
  await reply.fill('Проверено');
  await page.getByRole('button', {name: 'Восстановить загруженные файлы'}).click();
  await expect(page.getByRole('alert').filter({hasText: 'Удалите лишние файлы'})).toBeVisible();
  const submit = page.getByRole('button', {name: 'Отправить ответ'});
  await expect(submit).toBeDisabled();
  await reply.evaluate(input => input.closest('form')!.requestSubmit());
  await expect(page.getByRole('button', {name: 'Убрать из сообщения 3.txt', exact: true})).toBeVisible();
  await page.getByRole('button', {name: 'Выбрать язык', exact: true}).click();
  await page.getByRole('menuitemradio', {name: 'English', exact: true}).click();
  await expect(page.getByRole('heading', {name: '#42 · Решено'})).toBeVisible();
  await expect(page.getByRole('button', {name: 'Draft reply with AI'})).toBeVisible();
  await expect(page.getByText('Merge or split ticket', {exact: true})).toBeVisible();
  await expect(page.getByRole('textbox', {name: 'Reply', exact: true})).toHaveValue('Проверено');
  const remove = page.getByRole('button', {name: 'Remove from message 3.txt', exact: true});
  await remove.focus();
  await expect(remove).toBeFocused();
  await captureDocumentation(page, 'support/attachment-keyboard.png');
  await page.keyboard.press('Enter');
  const send = page.getByRole('button', {name: 'Send reply', exact: true});
  await expect(send).toBeEnabled();
  await send.click();
  await expect.poll(() => replies).toEqual([{reply: 'Проверено', attachment_ids: [1, 2, 4]}]);
});

test('retrying a later support page preserves messages and the unsent reply', async ({page}) => {
  const ticket = {id: 42, subject: 'Проверка истории', user_id: 1, status: 'open'};
  const cursors: (string | null)[] = [];
  let failed = false;
  await page.route('**/api/admin/support/tickets', route => route.fulfill({json: [ticket]}));
  await page.route('**/api/admin/support/tickets/42/messages*', route => {
    const after = new URL(route.request().url()).searchParams.get('after');
    cursors.push(after);
    if (after === '2' && !failed) {
      failed = true;
      return route.fulfill({status: 503, json: {detail: 'Повторите запрос'}});
    }
    const id = after === null ? 1 : Number(after) + 1;
    return route.fulfill({json: {status: 'open', next_cursor: id === 3 ? null : id,
      messages: [{id, role: 'customer', body: 'Страница ' + id, created_at: '2026-01-01T10:00:00Z'}]}});
  });
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/');
  await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
  await page.getByLabel('Пароль', {exact: true}).fill('browser-only-password');
  await page.getByRole('button', {name: 'Войти', exact: true}).click();
  await page.getByRole('button', {name: 'Обращения клиентов', exact: true}).click();
  await page.getByRole('row').filter({hasText: ticket.subject}).getByRole('button', {name: 'Открыть'}).click();
  const reply = page.getByRole('textbox', {name: 'Ответ', exact: true});
  const timestamp = page.locator('.support-message small').first();
  const expectedTime = (locale: string) => page.evaluate(lang => new Date('2026-01-01T10:00:00Z').toLocaleString(lang), locale);
  await expect(timestamp).toHaveText(await expectedTime('ru'));
  await page.getByRole('button', {name: 'Выбрать язык', exact: true}).click();
  await page.getByRole('menuitemradio', {name: 'English', exact: true}).click();
  await expect(timestamp).toHaveText(await expectedTime('en'));
  await page.getByRole('button', {name: 'Choose language', exact: true}).click();
  await page.getByRole('menuitemradio', {name: 'Русский', exact: true}).click();
  await reply.fill('Черновик ответа');
  const more = page.getByRole('button', {name: 'Загрузить следующие сообщения'});
  await more.click();
  await expect(page.getByText('Страница 2', {exact: true}).first()).toBeVisible();
  await more.click();
  const retry = page.getByRole('button', {name: 'Повторить загрузку'});
  await page.setViewportSize({width: 390, height: 844});
  await page.evaluate(() => document.fonts.ready.then(() => undefined));
  await page.locator('.customer-desk').evaluate(desk => desk.scrollIntoView({block: 'start', behavior: 'instant'}));
  await expect(retry).toBeVisible();
  await captureDocumentation(page, 'support/retry-page-mobile.png');
  await retry.click();
  await expect(page.locator('.support-message p')).toHaveText(['Страница 1', 'Страница 2', 'Страница 3']);
  await expect(reply).toHaveValue('Черновик ответа');
  expect(cursors).toEqual([null, '1', '2', '2']);
});

for (const action of ['edit', 'switch'] as const) {
  test(`a delayed suggested reply cannot overwrite the operator after ${action}`, async ({page}) => {
    const tickets = [41, 42].map(id => ({id, subject: 'Тест ' + id, user_id: id, status: 'open'}));
    await page.route('**/api/admin/support/tickets', route => route.fulfill({json: tickets}));
    await page.route('**/api/admin/support/tickets/*/messages', route =>
      route.fulfill({json: {messages: [], next_cursor: null, status: 'open'}}));
    let release!: () => void;
    const pending = new Promise<void>(resolve => { release = resolve; });
    let requests = 0;
    await page.route('**/api/admin/support/tickets/*/draft', async route => {
      const first = ++requests === 1;
      if (first) await pending;
      await route.fulfill({json: {source: action === 'switch' ? 'knowledge' : 'llm', matched: ['Решено'], draft: first ? 'Старый вариант' : 'Новый вариант'}});
    });
    await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
    await page.goto('/');
    await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
    await page.getByLabel('Пароль', {exact: true}).fill('browser-only-password');
    await page.getByRole('button', {name: 'Войти', exact: true}).click();
    await page.getByRole('button', {name: 'Обращения клиентов', exact: true}).click();
    const open = (id: number) => page.getByRole('row').filter({hasText: 'Тест ' + id})
      .getByRole('button', {name: 'Открыть'}).click();
    await open(41);
    const generate = page.getByRole('button', {name: 'Черновик ответа (ИИ)', exact: true});
    await generate.click();
    await expect.poll(() => requests).toBe(1);
    const reply = page.getByRole('textbox', {name: 'Ответ', exact: true});
    const delivered = page.waitForResponse(response => response.url().endsWith('/tickets/41/draft'));
    try {
      if (action === 'switch') {
        await page.getByRole('button', {name: 'К списку', exact: true}).click();
        await open(42);
      }
      await reply.fill('Ответ оператора');
    } finally {
      release();
    }
    await (await delivered).finished();
    await page.evaluate(() => new Promise<void>(resolve => requestAnimationFrame(() => requestAnimationFrame(() => resolve()))));
    await expect(reply).toHaveValue('Ответ оператора');
    await generate.click();
    await expect(reply).toHaveValue('Новый вариант');
    await page.getByRole('button', {name: 'Выбрать язык', exact: true}).click();
    await page.getByRole('menuitemradio', {name: 'English', exact: true}).click();
    const note = action === 'switch' ? 'Knowledge base draft: «Решено»' : 'AI draft — review before sending';
    await expect(page.locator('.customer-desk .toolbar .muted')).toHaveText(note);
    await expect(page.getByRole('textbox', {name: 'Reply', exact: true})).toHaveValue('Новый вариант');
  });
}
