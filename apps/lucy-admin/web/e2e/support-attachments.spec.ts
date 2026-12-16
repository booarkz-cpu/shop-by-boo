import {expect, test, type Page} from '@playwright/test';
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
  await expect(page.getByRole('button', {name: 'Restore uploaded files', exact: true})).toBeFocused();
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
  await retry.scrollIntoViewIfNeeded();
  await expect(retry).toBeVisible();
  await captureDocumentation(page, 'support/retry-page-mobile.png', page.locator('.customer-desk'));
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

async function openReply(page: Page, lang: 'ru' | 'en' = 'ru') {
  const ticket = {id: 42, subject: 'Ответ оператора', user_id: 1, status: 'open'};
  await page.route('**/api/admin/support/tickets', route => route.fulfill({json: [ticket]}));
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/');
  await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
  await page.getByLabel('Пароль', {exact: true}).fill('browser-only-password');
  await page.getByRole('button', {name: 'Войти', exact: true}).click();
  await page.getByRole('button', {name: 'Обращения клиентов', exact: true}).click();
  if (lang === 'en') {
    await page.getByRole('button', {name: 'Выбрать язык', exact: true}).click();
    await page.getByRole('menuitemradio', {name: 'English', exact: true}).click();
  }
  await page.getByRole('row').filter({hasText: ticket.subject}).getByRole('button', {name: lang === 'en' ? 'Open' : 'Открыть'}).click();
  return page.locator('.customer-desk form');
}

const messagesUrl = '**/api/admin/support/tickets/42/messages';
const replyUrl = '**/api/admin/support/tickets/42/reply';
const conversation = {status: 'open', messages: [], next_cursor: null};

for (const state of ['merged', 'unavailable'] as const) {
  test(`form submission is blocked when the conversation is ${state}`, async ({page}) => {
    await page.route(messagesUrl, route => state === 'merged'
      ? route.fulfill({json: {...conversation, merged_into_id: 56}})
      : route.fulfill({status: 503, json: {detail: 'Повторите запрос'}}));
    const replies: unknown[] = [];
    await page.route(replyUrl, route => {
      replies.push(route.request().postDataJSON());
      return route.fulfill({json: {ok: true}});
    });
    const form = await openReply(page);
    const reply = form.getByRole('textbox', {name: 'Ответ', exact: true});
    await reply.fill('Не отправлять');
    await expect(form.getByRole('button', {name: 'Отправить ответ'})).toBeDisabled();
    await form.evaluate(node => (node as HTMLFormElement).requestSubmit());
    await expect(reply).toBeEnabled();
    await expect(reply).toHaveValue('Не отправлять');
    await page.getByRole('button', {name: 'К списку', exact: true}).click();
    expect(replies).toEqual([]);
  });
}

test('loading history and retrying an unconfirmed reply have distinct states', async ({page}) => {
  let loaded!: () => void;
  let rejectReply!: () => void;
  const loading = new Promise<void>(resolve => { loaded = resolve; });
  const firstReply = new Promise<void>(resolve => { rejectReply = resolve; });
  await page.route(messagesUrl, async route => {
    await loading;
    await route.fulfill({json: conversation});
  });
  const attempts: {key: string, body: unknown}[] = [];
  await page.route(replyUrl, async route => {
    attempts.push({key: route.request().headers()['idempotency-key'], body: route.request().postDataJSON()});
    if (attempts.length === 1) {
      await firstReply;
      return route.fulfill({status: 503, json: {detail: 'Try again'}});
    }
    return route.fulfill({json: {ok: true}});
  });
  const form = await openReply(page);
  try {
    await expect(form.getByText('Загрузка переписки…')).toBeVisible();
    await expect(form.getByRole('button', {name: 'Отправить ответ'})).toBeDisabled();
  } finally { loaded(); }
  const reply = form.getByRole('textbox', {name: 'Ответ', exact: true});
  await reply.fill('Сообщение оператора');
  await page.getByRole('button', {name: 'Выбрать язык', exact: true}).click();
  await page.getByRole('menuitemradio', {name: 'English', exact: true}).click();
  const send = form.getByRole('button', {name: 'Send reply', exact: true});
  try {
    await send.click();
    await expect.poll(() => attempts.length).toBe(1);
    await expect(form.getByRole('button', {name: 'Sending…', exact: true})).toBeDisabled();
    await form.evaluate(node => (node as HTMLFormElement).requestSubmit());
  } finally { rejectReply(); }
  await expect(page.locator('.customer-desk').getByRole('alert')).toContainText('Try again');
  await expect(form.getByRole('textbox', {name: 'Reply', exact: true})).toHaveValue('Сообщение оператора');
  await send.click();
  await expect.poll(() => attempts.length).toBe(2);
  expect(attempts[0].key).toBeTruthy();
  expect(attempts[0].body).toEqual({reply: 'Сообщение оператора', attachment_ids: []});
  expect(attempts[1]).toEqual(attempts[0]);
});

test('an English ticket can retry history and identify the merged destination', async ({page}) => {
  let failed = false;
  await page.route(messagesUrl, route => {
    if (!failed) {
      failed = true;
      return route.fulfill({status: 503, json: {detail: 'Try again'}});
    }
    return route.fulfill({json: {...conversation, merged_into_id: 56, messages: [
      {id: 1, role: 'customer', body: 'Решено', created_at: '2026-01-01T10:00:00Z'},
      {id: 2, role: 'admin', body: 'Спасибо', created_at: '2026-01-01T11:00:00Z'},
    ]}});
  });
  const form = await openReply(page, 'en');
  await page.locator('.customer-desk').getByRole('button', {name: 'Retry', exact: true}).click();
  await expect(form.getByText('This ticket was merged into #56. Open it from the list.')).toBeVisible();
  await expect(form.locator('.support-message strong')).toHaveText(['Customer', 'Support']);
  await expect(form.locator('.support-message p')).toHaveText(['Решено', 'Спасибо']);
  await expect(form.getByRole('button', {name: 'Send reply'})).toBeDisabled();
  await form.getByRole('button', {name: 'Back to list'}).click();
  await expect(page.getByRole('row').filter({hasText: 'Ответ оператора'}).getByRole('button', {name: 'Open'})).toBeVisible();
});

test('two customer replies can attach the same file after the first confirmation is lost', async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/cabinet/');
  await page.getByLabel('Электронная почта').fill('customer@example.test');
  await page.getByLabel('Пароль').fill('customer-browser-password');
  await page.locator('form').getByRole('button', {name: 'Войти', exact: true}).click();
  await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: 'Поддержка', exact: true}).click();
  const subject = 'Повторное вложение';
  await page.getByLabel('Тема', {exact: true}).fill(subject);
  await page.getByLabel('Сообщение', {exact: true}).fill('Проверка двух сообщений');
  await page.getByRole('button', {name: 'Отправить', exact: true}).click();
  const ticket = page.locator('article.workspace-record').filter({hasText: subject}).first();
  await ticket.getByRole('button', {name: 'Открыть переписку'}).click();

  const results: {id: number, created: boolean}[] = [];
  await page.route('**/api/me/support/tickets/*/messages', async route => {
    if (route.request().method() !== 'POST') return route.continue();
    // Commit the reply in the test database before simulating a lost acknowledgement.
    const response = await route.fetch();
    results.push(await response.json());
    if (results.length === 1) return route.fulfill({status: 503, json: {detail: 'Повторите отправку'}});
    await route.fulfill({response});
  });
  const reply = ticket.getByRole('textbox');
  const submit = ticket.getByRole('button', {name: 'Отправить сообщение'});
  for (const text of ['Первый ответ', 'Второй ответ']) {
    await reply.fill(text);
    await ticket.locator('input[type=file]').setInputFiles({name: 'log.txt', mimeType: 'text/plain', buffer: Buffer.from('abc')});
    await expect(ticket.getByRole('button', {name: 'Убрать из сообщения log.txt'})).toBeVisible();
    await submit.press('Enter');
    if (text === 'Первый ответ') {
      const retry = ticket.getByRole('button', {name: 'Повторить отправку'});
      await expect(retry).toBeFocused();
      await expect(reply).toHaveValue(text);
      await retry.press('Enter');
    }
    await expect(ticket.getByText('Сообщение отправлено', {exact: true})).toBeFocused();
    const message = ticket.locator('.support-message').filter({hasText: text});
    await expect(message).toHaveCount(1);
    await expect(message.getByRole('button', {name: /log\.txt/})).toBeVisible();
  }
  expect(results.map(x => x.created)).toEqual([true, false, true]);
  expect(results[0].id).toBe(results[1].id);
  expect(results[2].id).not.toBe(results[0].id);
});

test('the operator can attach a recovered file again to the next reply', async ({page}) => {
  const keys: string[] = [];
  const replies: number[][] = [];
  const file = {id: 8, name: 'log.txt', size: 3, sha256: 'ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'};
  const uploads = '**/api/admin/support/tickets/42/attachments';
  await page.route(messagesUrl, route => route.fulfill({json: conversation}));
  await page.route(uploads, route => {
    keys.push(route.request().headers()['idempotency-key']);
    if (keys.length === 1) return route.fulfill({status: 503, json: {detail: 'Ответ потерян'}});
    return route.fulfill({json: {...file, id: keys[1] === keys[0] ? 8 : 9}});
  });
  await page.route(uploads + '/drafts', route => route.fulfill({json: [file]}));
  await page.route(replyUrl, route => {
    replies.push(route.request().postDataJSON().attachment_ids);
    return route.fulfill({json: {ok: true}});
  });
  const form = await openReply(page);
  const reply = form.getByRole('textbox', {name: 'Ответ', exact: true});
  for (const text of ['Первый ответ', 'Второй ответ']) {
    if (text === 'Второй ответ') {
      // The inbox reloads and returns to the list after an accepted reply.
      await page.getByRole('row').filter({hasText: 'Ответ оператора'}).getByRole('button', {name: 'Открыть'}).click();
    }
    await reply.fill(text);
    await form.locator('input[type=file]').setInputFiles({name: file.name, mimeType: 'text/plain', buffer: Buffer.from('abc')});
    if (text === 'Первый ответ') {
      await expect(form.getByRole('alert')).toContainText('Ответ потерян');
      await form.getByRole('button', {name: 'Восстановить загруженные файлы'}).click();
    }
    await expect(form.getByRole('button', {name: 'Убрать из сообщения log.txt'})).toBeVisible();
    await form.getByRole('button', {name: 'Отправить ответ'}).click();
    await expect(form).toBeHidden();
  }
  expect(keys).toHaveLength(2);
  expect(keys.every(Boolean)).toBe(true);
  expect(keys[1]).not.toBe(keys[0]);
  expect(replies).toEqual([[8], [9]]);
});
