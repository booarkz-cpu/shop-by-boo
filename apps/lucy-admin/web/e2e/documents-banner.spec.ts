import {test, expect, type Page} from '@playwright/test';

// A valid PNG generated in the test (same helper as bot-banners.spec.ts).
import {deflateSync} from 'zlib';

function png(width: number, height: number): Buffer {
  const crc = (buf: Buffer) => { let c = ~0; for (const b of buf) { c ^= b; for (let k = 0; k < 8; k++) c = (c >>> 1) ^ (0xedb88320 & -(c & 1)); } return ~c >>> 0; };
  const chunk = (type: string, data: Buffer) => { const len = Buffer.alloc(4); len.writeUInt32BE(data.length); const td = Buffer.concat([Buffer.from(type), data]); const c = Buffer.alloc(4); c.writeUInt32BE(crc(td)); return Buffer.concat([len, td, c]); };
  const ihdr = Buffer.alloc(13); ihdr.writeUInt32BE(width, 0); ihdr.writeUInt32BE(height, 4); ihdr[8] = 8; ihdr[9] = 2;
  const raw = Buffer.alloc((width * 3 + 1) * height, 0x80); for (let y = 0; y < height; y++) raw[y * (width * 3 + 1)] = 0;
  return Buffer.concat([Buffer.from([137, 80, 78, 71, 13, 10, 26, 10]), chunk('IHDR', ihdr), chunk('IDAT', deflateSync(raw)), chunk('IEND', Buffer.alloc(0))]);
}

async function openDocuments(page: Page) {
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/');
  await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
  await page.getByLabel('Пароль', {exact: true}).fill('browser-only-password');
  await page.getByRole('button', {name: 'Войти', exact: true}).click();
  await Promise.all([
    page.waitForResponse((r) => r.url().endsWith('/api/admin/info-pages') && r.request().method() === 'GET'),
    page.getByRole('button', {name: 'Документы', exact: true}).click(),
  ]);
}

test('administrator sets the text and the banner of a document and both appear everywhere', async ({page}) => {
  await openDocuments(page);
  await page.getByRole('tab', {name: /Политика конфиденциальности/}).click();
  await expect(page.getByRole('tab', {name: /Политика конфиденциальности/})).toHaveAttribute('aria-selected', 'true');
  const text = page.getByLabel('Текст', {exact: true});
  await text.fill('## Данные\n- Храним только **email**');
  await expect(text).toHaveValue('## Данные\n- Храним только **email**');
  // v28.77.0: saving reloads the list; the banner buttons are busy until that reload ends.
  const [put] = await Promise.all([
    page.waitForResponse((r) => r.url().endsWith('/api/admin/info-pages/privacy') && r.request().method() === 'PUT' && r.ok()),
    page.waitForResponse((r) => r.url().endsWith('/api/admin/info-pages') && r.request().method() === 'GET'),
    page.getByRole('button', {name: 'Сохранить', exact: true}).click(),
  ]);
  expect(put.request().postData()).toContain('Храним только **email**');
  const banner = page.locator('[data-doc-banner="privacy"]');
  await expect(banner.getByRole('img', {name: 'Баннер: Политика конфиденциальности'})).toHaveAttribute('src', /\/api\/bot\/banners\/default\/privacy\.jpg$/);
  await Promise.all([
    page.waitForResponse((r) => r.url().endsWith('/api/admin/bot/banners/privacy') && r.request().method() === 'POST' && r.ok()),
    page.waitForResponse((r) => r.url().endsWith('/api/admin/info-pages') && r.request().method() === 'GET'),
    banner.getByLabel('Загрузить своё изображение', {exact: true}).setInputFiles({name: 'privacy.png', mimeType: 'image/png', buffer: png(640, 320)}),
  ]);
  const doc = await page.evaluate(async () => (await (await fetch('/api/public/info-pages/privacy?lang=ru', {cache: 'no-store'})).json()));
  expect(doc.body).toContain('Храним только **email**');
  expect(doc.banner).toMatch(/\/media\/bot-banner-privacy-[0-9a-f]+\.jpg$/);
  // The Mini App and the cabinet read the same banner key.
  const cfg = await page.evaluate(async () => (await (await fetch('/api/app-config', {cache: 'no-store'})).json()));
  expect(cfg.banners.privacy).toBe(doc.banner);
  await Promise.all([
    page.waitForResponse((r) => r.url().endsWith('/api/admin/bot/banners/privacy') && r.request().method() === 'DELETE' && r.ok()),
    banner.getByRole('button', {name: 'Вернуть стандартный', exact: true}).click(),
  ]);
  const reset = await page.evaluate(async () => (await (await fetch('/api/public/info-pages/privacy?lang=ru', {cache: 'no-store'})).json()));
  expect(reset.banner).toMatch(/\/api\/bot\/banners\/default\/privacy\.jpg$/);
});


// Let the real server complete the refresh, then deliver that response after the next edit.
async function delayRefresh(page: Page) {
  let arrived!: () => void;
  let release!: () => void;
  const waiting = new Promise<void>(resolve => { arrived = resolve; });
  const held = new Promise<void>(resolve => { release = resolve; });
  await page.route('**/api/admin/info-pages', async route => {
    const response = await route.fetch();
    arrived();
    await held;
    await route.fulfill({response});
  }, {times: 1});
  return {waiting, release};
}

test('saving one document keeps the next document and its new translation open', async ({page}) => {
  await openDocuments(page);
  await page.getByRole('tab', {name: /Политика конфиденциальности/}).click();
  await page.getByLabel('Текст', {exact: true}).fill('Сохранённая политика');
  const refresh = await delayRefresh(page);
  await page.getByRole('button', {name: 'Сохранить', exact: true}).click();
  await refresh.waiting;
  const rules = page.getByRole('tab', {name: /Правила/});
  await rules.click();
  await page.getByRole('tab', {name: /English/}).click();
  const text = page.getByLabel('Текст', {exact: true});
  await text.fill('Unsaved rules translation');
  refresh.release();
  await expect(page.getByRole('button', {name: 'Сохранить', exact: true})).toBeEnabled();
  await expect(rules).toHaveAttribute('aria-selected', 'true');
  await expect(page.getByRole('heading', {name: /Правила.*rules/})).toBeVisible();
  await expect(text).toHaveValue('Unsaved rules translation');
});

test('editing a document banner preserves its unsaved text and refreshes banner controls', async ({page}) => {
  await openDocuments(page);
  await page.getByRole('tab', {name: /Политика конфиденциальности/}).click();
  const text = page.getByLabel('Текст', {exact: true});
  await text.fill('Черновик перед сменой баннера');
  const banner = page.locator('[data-doc-banner="privacy"]');
  await banner.getByRole('button', {name: 'Скрыть баннер'}).click();
  await expect(banner.getByRole('button', {name: 'Показывать баннер'})).toBeEnabled();
  await expect(text).toHaveValue('Черновик перед сменой баннера');
  await banner.getByRole('button', {name: 'Показывать баннер'}).click();
  await expect(banner.getByRole('button', {name: 'Скрыть баннер'})).toBeEnabled();
});

test('a later edit survives the save response and can be discarded explicitly', async ({page}) => {
  await openDocuments(page);
  await page.getByRole('tab', {name: /Правила/}).click();
  const text = page.getByLabel('Текст', {exact: true});
  await text.fill('Сохранённая версия правил');
  const refresh = await delayRefresh(page);
  await page.getByRole('button', {name: 'Сохранить', exact: true}).click();
  await refresh.waiting;
  await text.fill('Следующая редакция правил');
  refresh.release();
  await expect(page.getByRole('button', {name: 'Сохранить', exact: true})).toBeEnabled();
  await expect(text).toHaveValue('Следующая редакция правил');
  await page.getByRole('button', {name: 'Отменить изменения'}).click();
  await expect(text).toHaveValue('Сохранённая версия правил');
});

test('reselecting the open document keeps the active language and unsaved draft', async ({page}) => {
  await openDocuments(page);
  const rules = page.getByRole('tab', {name: /Правила/});
  await rules.click();
  const english = page.getByRole('tab', {name: /English/});
  await english.click();
  const text = page.getByLabel('Текст', {exact: true});
  await text.fill('Pending English revision');
  await rules.click();
  await expect(english).toHaveAttribute('aria-selected', 'true');
  await expect(text).toHaveValue('Pending English revision');
});
