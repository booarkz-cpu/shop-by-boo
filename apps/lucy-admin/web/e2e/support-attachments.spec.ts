import {expect, test} from '@playwright/test';

test('admin can send a recovered draft only after removing excess files', async ({page}) => {
  const ticket = {id: 42, subject: 'Проверка вложений', user_id: 1, status: 'open'};
  const files = Array.from({length: 4}, (_, i) => ({id: i + 1, name: String(i + 1) + '.txt', size: 12}));
  const replies: unknown[] = [];
  const tickets = '**/api/admin/support/tickets';
  await page.route(tickets, route => route.fulfill({json: [ticket]}));
  await page.route(tickets + '/42/messages', route => route.fulfill({json: {messages: [], next_cursor: null, status: 'open'}}));
  await page.route(tickets + '/42/attachments/drafts', route => route.fulfill({json: files}));
  await page.route('**/api/admin/support/attachments/1', route => route.fulfill({json: {ok: true}}));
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
  await page.getByRole('button', {name: 'Убрать из сообщения'}).first().click();
  await expect(submit).toBeEnabled();
  await submit.click();
  await expect.poll(() => replies).toEqual([{reply: 'Проверено', attachment_ids: [2, 3, 4]}]);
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
  await reply.fill('Черновик ответа');
  const more = page.getByRole('button', {name: 'Загрузить следующие сообщения'});
  await more.click();
  await expect(page.getByText('Страница 2', {exact: true}).first()).toBeVisible();
  await more.click();
  await page.getByRole('button', {name: 'Повторить загрузку'}).click();
  await expect(page.locator('.support-message p')).toHaveText(['Страница 1', 'Страница 2', 'Страница 3']);
  await expect(reply).toHaveValue('Черновик ответа');
  expect(cursors).toEqual([null, '1', '2', '2']);
});
