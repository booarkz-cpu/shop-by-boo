import {expect, test, type Locator, type Page} from '@playwright/test';
import {miniAppOrigin, signedLaunch} from './miniapp-launch';
import {captureDocumentation} from "./documentation-capture";
import {expectScrollToRespectMotionPreference} from "./reduced-motion";

async function signIn(page: Page) {
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/cabinet/');
  await page.getByLabel('Электронная почта').fill('customer@example.test');
  await page.getByLabel('Пароль').fill('customer-browser-password');
  await page.locator('form').getByRole('button', {name: 'Войти', exact: true}).click();
  await expect(page.getByRole('region', {name: 'Статус подписки'})).toBeVisible();
}

test('customer overview shows subscription state, wallet tiles and the unified navigation', async ({page}) => {
  await signIn(page);
  await expect(page.getByText('Подписка не подключена')).toBeVisible();
  await expect(page.getByRole('region', {name: 'Статус подписки'}).getByText('Нет подписки')).toBeVisible();
  await expect(page.getByRole('button', {name: /Кошелёк/}).first()).toBeVisible();
  await expect(page.getByRole('navigation', {name: 'Основные разделы'})).toBeHidden();
  await page.getByRole('region', {name: 'Статус подписки'}).getByRole('button', {name: 'Выбрать тариф'}).click();
  await expect(page.getByRole('heading', {name: 'Тарифы', level: 2})).toBeVisible();
  await expect(page.getByLabel('Для какой подписки')).toBeVisible();
});

test('light cabinet keeps secondary text readable with a bright brand accent', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.addInitScript(() => {
    localStorage.setItem('rw_lang', 'ru');
    localStorage.setItem('rw_cabinet_theme', 'dark');
  });
  await page.route('**/api/app-config*', async route => {
    const response = await route.fetch();
    const config = await response.json();
    config.theme.vars['--cfg-accent'] = '#39ff88';
    config.theme.vars['--cfg-surface'] = '#0e1522';
    await route.fulfill({response, json: config});
  });
  await page.goto('/cabinet/');
  const submit = page.locator('form').getByRole('button', {name: 'Войти', exact: true});
  await expect(submit).toHaveCSS('background-color', 'rgb(57, 255, 136)');
  const formCard = page.locator('.form-card').filter({has: submit});
  await expect(formCard).toHaveCSS('background-color', 'rgb(14, 21, 34)');
  await page.getByRole('button', {name: 'Сменить тему'}).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await expect(formCard).toHaveCSS('background-color', 'rgb(255, 255, 255)');
  await expect(submit).toHaveCSS('background-color', 'rgb(57, 255, 136)');

  async function textContrast(element: Locator, surface: string) {
    return element.evaluate((node, selector) => {
      const foreground = getComputedStyle(node).color;
      const background = getComputedStyle(node.closest(selector)!).backgroundColor;
      const channels = (color: string) => color.match(/[0-9.]+/g)!.map(Number);
      function luminance(rgb: number[], opacity = 1) {
        const [r, g, b] = rgb.slice(0, 3).map(value => {
          const v = value * opacity / 255;
          return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
        });
        return r * 0.2126 + g * 0.7152 + b * 0.0722;
      }
      const colors = channels(background);
      const foregroundLum = luminance(channels(foreground));
      // Use the darkest possible backdrop for the translucent light navigation bar.
      const backgroundLum = luminance(colors, colors[3]);
      return (Math.max(foregroundLum, backgroundLum) + 0.05) / (Math.min(foregroundLum, backgroundLum) + 0.05);
    }, surface);
  }

  await expect.soft.poll(() => textContrast(page.getByRole('button', {name: 'Забыли пароль?'}), '.form-card')).toBeGreaterThanOrEqual(4.5);
  await page.getByLabel('Электронная почта').fill('customer@example.test');
  await page.getByLabel('Пароль').fill('customer-browser-password');
  await submit.click();
  const nav = page.getByRole('navigation', {name: 'Основные разделы'});
  const selected = nav.locator('button[aria-current="page"]');
  await expect(selected).toBeVisible();
  const sections = await nav.getByRole('button').all();
  expect(sections.length).toBeGreaterThan(1);
  for (const section of sections) {
    await expect.soft.poll(() => textContrast(section, '.bottom-nav')).toBeGreaterThanOrEqual(4.5);
  }
  await page.getByRole('button', {name: 'Сменить тему'}).click();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'dark');
  await expect(selected).toHaveCSS('color', 'rgb(57, 255, 136)');
});

test('the subscription target label fits the checkout at all cabinet languages and widths', async ({page}) => {
  await signIn(page);
  await page.getByRole('region', {name: 'Статус подписки'}).getByRole('button', {name: 'Выбрать тариф'}).click();
  const target = page.locator('.checkout-options select').first();
  await expect(target).toHaveValue('current');

  for (const locale of ['ru', 'en', 'uk'] as const) {
    await expect(page.locator('html')).toHaveAttribute('lang', locale);
    for (const width of [1280, 900, 390]) {
      await page.setViewportSize({width, height: 844});
      await expect(target).toBeVisible();
      const spare = await target.evaluate((select: HTMLSelectElement) => {
        const style = getComputedStyle(select);
        const context = document.createElement('canvas').getContext('2d')!;
        context.font = style.font;
        const textWidth = context.measureText(select.selectedOptions[0].label).width;
        return select.clientWidth - parseFloat(style.paddingLeft) - parseFloat(style.paddingRight) - textWidth;
      });
      expect.soft(spare, `selected label at ${locale} / ${width}px`).toBeGreaterThanOrEqual(0);
      expect.soft(await page.evaluate(() => document.documentElement.scrollWidth), `page at ${locale} / ${width}px`).toBeLessThanOrEqual(width);
    }
    if (locale !== 'uk') await page.locator('.lang-btn').click();
  }
});

async function openSubscriptionConnection(page: Page) {
  const subscriptionUrl = 'https://subscription.example.test/demo';
  await page.route('**/api/me/connection-info', route => route.fulfill({json: {subscription_url: subscriptionUrl}}));
  await signIn(page);
  await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: /Подключение/}).click();
  await expect(page.getByLabel('Ссылка подписки')).toHaveValue(subscriptionUrl);
  return subscriptionUrl;
}

test('copying a subscription link without clipboard access offers manual copying in all cabinet languages', async ({page}) => {
  await page.addInitScript(() => Object.defineProperty(navigator, 'clipboard', {value: undefined}));
  const subscriptionUrl = await openSubscriptionConnection(page);

  for (const [locale, action, field, message] of [
    ['ru', 'Копировать ссылку', 'Ссылка подписки', 'Не удалось скопировать ссылку. Скопируйте её вручную в разделе «Подключение».'],
    ['en', 'Copy link', 'Subscription link', 'Could not copy the link. Copy it manually in Connection.'],
    ['uk', 'Копіювати посилання', 'Посилання підписки', 'Не вдалося скопіювати посилання. Скопіюйте його вручну в розділі «Підключення».'],
  ]) {
    await expect(page.locator('html')).toHaveAttribute('lang', locale);
    await page.getByRole('button', {name: action, exact: true}).click();
    await expect(page.locator('.toast')).toHaveText(message);
    await expect(page.locator('.toast')).toHaveAttribute('role', 'alert');
    const manualLink = page.getByLabel(field);
    await manualLink.focus();
    await expect(manualLink).toHaveValue(subscriptionUrl);
    expect(await manualLink.evaluate((input: HTMLInputElement) => [input.selectionStart, input.selectionEnd]))
      .toEqual([0, subscriptionUrl.length]);
    if (locale !== 'uk') await page.locator('.lang-btn').click();
  }
});

test('copying a subscription link confirms only a successful clipboard write', async ({page}) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'clipboard', {value: {
      writeText: async () => { throw new DOMException('Denied by fixture', 'NotAllowedError'); },
    }, configurable: true});
  });
  const subscriptionUrl = await openSubscriptionConnection(page);
  const copy = page.getByRole('button', {name: 'Копировать ссылку', exact: true});
  await copy.click();
  await expect(page.locator('.toast')).toHaveAttribute('role', 'alert');
  await expect(copy).toBeVisible();
  await page.evaluate(() => {
    Object.defineProperty(navigator, 'clipboard', {value: {
      writeText: async (value: string) => { document.documentElement.dataset.clipboardTestValue = value; },
    }});
  });
  await copy.click();
  await expect(page.locator('.toast')).toHaveAttribute('role', 'status');
  await expect(page.locator('.toast')).toHaveText('Скопировано');
  await expect(page.locator('html')).toHaveAttribute('data-clipboard-test-value', subscriptionUrl);
});

test('unavailable clipboard explains QR and download recovery for connection keys', async ({page}) => {
  await page.addInitScript(() => Object.defineProperty(navigator, 'clipboard', {value: undefined}));
  await page.route('**/api/me/dashboard', async route => {
    const response = await route.fetch();
    const dashboard = await response.json();
    await route.fulfill({response, json: {...dashboard, subscription: {id: 21, name: 'Тестовая подписка'}}});
  });
  await page.route('**/api/me/subscription/keys', route => route.fulfill({json: {
    keys: [{name: 'Тестовый сервер', protocol: 'Demo', link: 'https://keys.example.test/demo'}], wireguard: true,
  }}));
  await page.route('**/api/me/wg-config', route => route.fulfill({json: {
    name: 'Тестовый файл', filename: 'demo.conf', config: '# fixture only',
  }}));
  const png = 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jRVoAAAAASUVORK5CYII=';
  await page.route('**/api/me/subscription/keys/0/qr', route => route.fulfill({json: {png}}));
  await page.route('**/api/me/wg-config/qr', route => route.fulfill({json: {name: 'Тестовый файл', png}}));
  await page.route('**/api/me/masque', route => route.fulfill({json: {
    available: true, items: [{subscription_id: 21, name: 'Тестовый MASQUE', url: 'https://masque.example.test/demo'}],
  }}));
  await openSubscriptionConnection(page);
  await page.setViewportSize({width: 390, height: 844});
  const keys = page.getByRole('region', {name: 'Ключи подключения'});
  await keys.getByRole('button', {name: 'Копировать', exact: true}).first().click();
  await expect(keys.getByRole('alert')).toHaveText('Не удалось скопировать. Используйте QR-код.');
  await expect(keys.getByRole('button', {name: 'QR', exact: true})).toBeVisible();

  await keys.getByRole('button', {name: 'Получить конфиг WireGuard'}).click();
  await expect(keys.getByRole('alert')).toHaveCount(0);
  // The earlier alert clears before the config arrives. Target the row that owns the download.
  const configActions = keys.locator('.btn-row').filter({has: page.getByRole('button', {name: 'Скачать .conf'})});
  await configActions.getByRole('button', {name: 'Копировать', exact: true}).click();
  await expect(keys.getByRole('alert')).toHaveText('Не удалось скопировать. Скачайте файл .conf или используйте QR-код.');
  await expect(keys.getByRole('button', {name: 'Скачать .conf'})).toBeVisible();

  const masque = page.getByRole('region', {name: 'MASQUE'});
  await masque.getByRole('button', {name: 'Копировать ссылку MASQUE: Тестовый MASQUE'}).click();
  await expect(masque.getByRole('alert')).toHaveText('Не удалось скопировать. Используйте QR-код.');
  await expect(masque.getByRole('button', {name: 'QR-код MASQUE: Тестовый MASQUE'})).toBeVisible();
  for (const [locale, copyError, download, hide, imageName] of [
    ['en', 'Could not copy. Use the QR code.', 'Download .conf', 'Hide QR code', 'QR code'],
    ['uk', 'Не вдалося скопіювати. Скористайтеся QR-кодом.', 'Завантажити .conf', 'Сховати QR-код', 'QR-код'],
  ] as const) {
    await page.locator('.lang-btn').click();
    await expect(page.locator('html')).toHaveAttribute('lang', locale);
    await expect(masque.getByRole('alert')).toHaveText(copyError);
    const serverQr = keys.getByRole('listitem').getByRole('button', {name: 'QR', exact: true});
    const configQr = keys.locator('.btn-row').filter({has: page.getByRole('button', {name: download})})
      .getByRole('button', {name: 'QR', exact: true});
    for (const [opener, title] of [[serverQr, 'Тестовый сервер'], [configQr, 'Тестовый файл']] as const) {
      await opener.press('Enter');
      const hideQr = keys.getByRole('button', {name: hide});
      await expect(keys.getByRole('img', {name: `${imageName}: ${title}`})).toBeVisible();
      await expect(hideQr).toBeFocused();
      await page.keyboard.press('Enter');
      await expect(hideQr).toHaveCount(0);
      await expect(opener).toBeFocused();
    }
  }
});

test('unavailable clipboard keeps the company invitation available for manual copy', async ({page}) => {
  await page.addInitScript(() => Object.defineProperty(navigator, 'clipboard', {value: undefined}));
  await page.route('**/api/app-config*', async route => {
    const response = await route.fetch();
    const config = await response.json();
    if (!config.navigation.some((item: {kind: string}) => item.kind === 'company')) {
      config.navigation.push({slug: 'company', kind: 'company', title: 'Компания', icon: 'users'});
    }
    await route.fulfill({response, json: config});
  });
  const invitation = 'https://invitation.example.test/demo';
  await page.route('**/api/me/company', route => route.fulfill({json: {
    member: true, role: 'admin', joined: true, invite_link: invitation,
    company: {name: 'Тестовая компания', active: true, seats_used: 1, seats: 2, device_pool: 2},
  }}));
  await signIn(page);
  await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: 'Компания', exact: true}).click();
  await expect(page.getByText(invitation, {exact: true})).toBeVisible();
  await page.getByRole('button', {name: 'Скопировать', exact: true}).click();
  await expect(page.locator('.toast')).toHaveAttribute('role', 'alert');
  await expect(page.locator('.toast')).toHaveText('Не удалось скопировать приглашение. Скопируйте видимую ссылку вручную.');
  await expect(page.getByText(invitation, {exact: true})).toBeVisible();
});

test('mobile cabinet has a bottom tab bar, a drawer and no horizontal scroll', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await signIn(page);
  const tabs = page.getByRole('navigation', {name: 'Основные разделы'});
  await expect(tabs).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
  await tabs.getByRole('button', {name: /Подключение/}).click();
  await expect(page.getByRole('heading', {name: 'Подключение', level: 2})).toBeVisible();
  await expect(page.getByRole('list', {name: 'Шаги подключения'}).getByRole('listitem')).toHaveCount(3);
  await page.getByRole('tab', {name: 'iOS'}).click();
  await expect(page.getByRole('tab', {name: 'iOS'})).toHaveAttribute('aria-selected', 'true');
  await expect(page.locator('.platform-guide')).toContainText('установите Streisand');
  await expect(page.locator('.toast')).toHaveCount(0);
  await captureDocumentation(page, 'cabinet/ios-connection.png');
  for (const [locale, text] of [
    ['en', 'install Streisand'],
    ['uk', 'установіть Streisand'],
    ['ru', 'установите Streisand'],
  ]) {
    await page.locator('.lang-btn').click();
    await expect(page.locator('html')).toHaveAttribute('lang', locale);
    await expect(page.getByRole('tab', {name: 'iOS'})).toHaveAttribute('aria-selected', 'true');
    await expect(page.locator('.platform-guide')).toContainText(text);
  }

  await tabs.getByRole('button', {name: /Ещё/}).click();
  await expect(page.locator('.user-sidebar')).toHaveClass(/drawer-open/);
  await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: /Платежи/}).click();
  await expect(page.locator('.user-sidebar')).not.toHaveClass(/drawer-open/);
  await expect(page.getByRole('heading', {name: 'История платежей'})).toBeVisible();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390);
});

test('account push preference survives a lost reply, reload and a rejected save', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await signIn(page);
  const path = '/api/me/push/preferences';
  const writes: boolean[] = [];
  let inboxReads = 0;
  page.on('request', req => {
    if (new URL(req.url()).pathname === '/api/me/notifications') inboxReads++;
  });
  const initial = await page.request.get(path);
  expect(initial.ok()).toBe(true);
  const {enabled} = await initial.json();
  expect(typeof enabled).toBe('boolean');
  await page.route('**' + path, async route => {
    const req = route.request();
    if (req.method() !== 'PUT') return route.continue();
    writes.push(req.postDataJSON().enabled);
    if (writes.length === 2) return route.fulfill({status: 503, json: {detail: 'private error text'}});
    if (writes.length > 2) return route.continue();
    // Commit the change on the fixture server, then drop the response.
    const response = await route.fetch();
    expect(response.ok()).toBe(true);
    return route.abort('failed');
  });
  await page.getByRole('navigation', {name: 'Основные разделы'}).getByRole('button', {name: /Ещё/}).click();
  await page.locator('nav.side-nav').getByRole('button', {name: 'Уведомления', exact: true}).click();
  const panel = page.locator('.workspace-section');
  const toggle = panel.getByRole('switch');
  await expect(toggle).toHaveAccessibleName('Push-уведомления аккаунта');
  await expect(toggle).toHaveAttribute('aria-checked', String(enabled));
  await toggle.press('Space');
  await expect(toggle).toHaveAttribute('aria-checked', String(!enabled));
  await expect(toggle).toBeFocused();
  expect(writes).toEqual([!enabled]);
  await page.reload();
  await expect(toggle).toHaveAttribute('aria-checked', String(!enabled));
  await page.locator('.lang-btn').click();
  await expect(toggle).toHaveAccessibleName('Account push notifications');
  const reads = inboxReads;
  await toggle.press('Enter');
  await expect(panel.getByRole('alert')).toHaveText('Could not change the setting. Try again.');
  await expect(toggle).toHaveAttribute('aria-checked', String(!enabled));
  await expect(toggle).toBeFocused();
  await page.locator('.lang-btn').click();
  await expect(toggle).toHaveAccessibleName('Push-сповіщення облікового запису');
  await expect(panel.getByRole('alert')).toHaveText('Не вдалося змінити налаштування. Спробуйте ще раз.');
  await expect(panel).not.toContainText('private error text');
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
  await toggle.click();
  await expect(toggle).toHaveAttribute('aria-checked', String(enabled));
  await expect(panel.getByRole('alert')).toHaveCount(0);
  expect(writes).toEqual([!enabled, enabled, enabled]);
  expect(inboxReads).toBe(reads);
  expect(await (await page.request.get(path)).json()).toEqual({enabled});
});

test('a change from another session updates the open push switch without reloading the inbox', async ({page, browser}) => {
  const sync = page.waitForResponse(r => r.url().endsWith('/api/me/sync') && r.status() === 200);
  await signIn(page);
  await sync;
  await page.locator('nav.side-nav').getByRole('button', {name: 'Уведомления', exact: true}).click();
  const toggle = page.getByRole('switch', {name: 'Push-уведомления аккаунта'});
  await expect(toggle).toHaveAttribute('aria-checked', /^(true|false)$/);
  const initial = await toggle.isChecked();
  const other = await browser.newPage({baseURL: new URL(page.url()).origin});
  let reads = 0;
  page.on('request', req => {
    if (new URL(req.url()).pathname === '/api/me/notifications') reads++;
  });
  try {
    await signIn(other);
    await other.locator('nav.side-nav').getByRole('button', {name: 'Уведомления', exact: true}).click();
    const remote = other.getByRole('switch', {name: 'Push-уведомления аккаунта'});
    await expect(remote).toBeChecked({checked: initial});
    await remote.click();
    await expect(remote).toBeChecked({checked: !initial});
    await expect(toggle).toBeChecked({checked: !initial, timeout: 10000});
    await toggle.click();
    await expect(remote).toBeChecked({checked: initial, timeout: 10000});
    expect(reads).toBe(0);
  } finally {
    await other.close();
  }
});

test('marking a notification preserves keyboard focus and the selected language', async ({page}) => {
  let writes = 0;
  let reads = 0;
  await page.route('**/api/me/notifications', route => {
    reads++;
    return route.fulfill({json: [{id: 42, title: 'Fixture notification', body: 'Keep this message', read: false,
      created_at: '2026-10-01T10:00:00Z'}]});
  });
  await page.route('**/api/me/notifications/42/read', route => {
    expect(route.request().method()).toBe('POST');
    writes++;
    return route.fulfill({json: {ok: true}});
  });
  // Keep the independent push setting pending while the inbox announces success.
  let finishPreference!: () => void;
  const preference = new Promise<void>(resolve => { finishPreference = resolve; });
  await page.route('**/api/me/push/preferences', async route => {
    await preference;
    await route.fulfill({json: {enabled: true}});
  });
  await signIn(page);
  await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: /Уведомления/}).click();
  const article = page.getByRole('article', {name: 'Fixture notification'});
  await expect(article).toHaveClass(/unread/);
  const initialReads = reads;
  await page.locator('.lang-btn').click();
  await expect(page.locator('html')).toHaveAttribute('lang', 'en');
  const action = article.getByRole('button', {name: 'Mark as read', exact: true});
  await action.focus();
  await action.press('Enter');

  await expect(article).toBeFocused();
  await expect(article).not.toHaveClass(/unread/);
  await expect(article.getByRole('button')).toHaveCount(0);
  const loading = page.getByRole('status').filter({hasText: 'Loading push setting…'});
  try {
    await expect(loading).toBeVisible();
    const receipt = page.locator('.workspace-section').getByRole('status').filter({hasText: /^Notification marked as read\.$/});
    await expect(receipt).toBeVisible();
  } finally {
    finishPreference();
  }
  await expect(loading).toHaveCount(0);
  await expect(article).toBeFocused();
  await expect(article.getByText('Keep this message')).toBeVisible();
  expect(writes).toBe(1);
  expect(reads).toBe(initialReads);
});

test('older notifications survive a failed page and keep read state and focus', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  const cursors: (string | null)[] = [];
  const marked: string[] = [];
  const row = (id: number, read = false) => ({
    id, title: `Notification ${id}`, body: 'Сумма', read, created_at: '2026-10-01T10:00:00Z',
  });
  await signIn(page);
  await page.route('**/api/me/notifications**', route => {
    const url = new URL(route.request().url());
    if (route.request().method() === 'POST') {
      marked.push(url.pathname);
      return route.fulfill({json: {ok: true}});
    }
    const cursor = url.searchParams.get('before_id');
    cursors.push(cursor);
    if (!cursor) return route.fulfill({json: Array.from({length: 100}, (_, i) => row(102 - i, i !== 0))});
    if (cursors.length === 2) return route.fulfill({status: 503, json: {detail: 'Temporary outage'}});
    return route.fulfill({json: [row(2), row(1, true)]});
  });
  await page.getByRole('navigation', {name: 'Основные разделы'}).getByRole('button', {name: /Ещё/}).click();
  await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: /Уведомления/}).click();
  const panel = page.locator('.workspace-section');
  const first = panel.getByRole('article', {name: 'Notification 102', exact: true});
  await first.getByRole('button').press('Enter');
  await expect(first).not.toHaveClass(/unread/);
  const more = panel.getByRole('button', {name: 'Показать более ранние уведомления'});
  await expect(more).toBeVisible();
  await more.press('Enter');
  await expect(panel.getByRole('alert')).toHaveText('Не удалось загрузить более ранние уведомления.');
  await expect(panel.getByRole('article')).toHaveCount(100);
  await page.locator('.lang-btn').click();
  await expect(panel.getByRole('alert')).toHaveText('Could not load older notifications.');
  await panel.getByRole('button', {name: 'Show older notifications'}).press('Enter');
  const older = panel.getByRole('article', {name: 'Notification 2', exact: true});
  await expect(older).toBeFocused();
  await expect(older.getByText('Сумма', {exact: true})).toBeVisible();
  await expect(panel.getByRole('article')).toHaveCount(102);
  await expect(first.getByRole('button')).toHaveCount(0);
  await expect(panel.getByRole('alert')).toHaveCount(0);
  await expect(panel.getByRole('button', {name: 'Show older notifications'})).toHaveCount(0);
  await page.locator('.lang-btn').click();
  await older.getByRole('button', {name: 'Позначити прочитаним'}).press('Enter');
  await expect(older).not.toHaveClass(/unread/);
  await expect(older).toBeFocused();
  expect(cursors).toEqual([null, '3', '3']);
  expect(marked).toEqual(['/api/me/notifications/102/read', '/api/me/notifications/2/read']);
});

test('mobile payments retain history and retry a failed receipt lookup', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  let reads = 0;
  await page.route('**/api/me/receipts', route => {
    reads++;
    return reads === 1
      ? route.fulfill({status: 503, json: {detail: 'Temporary outage'}})
      : route.fulfill({json: [{payment_id: 1, kind: 'income', amount: '149.00', name: 'Тестовая подписка', created_at: '2026-10-26T20:00:00Z'}]});
  });
  await signIn(page);
  await page.getByRole('navigation', {name: 'Основные разделы'}).getByRole('button', {name: /Ещё/}).click();
  await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: /Платежи/}).click();
  const history = page.getByRole('heading', {name: 'История платежей'});
  await expect(history).toBeVisible();
  await expect(page.getByRole('alert').filter({hasText: 'Не удалось загрузить чеки.'})).toBeVisible();
  const retry = page.getByRole('button', {name: 'Повторить загрузку', exact: true});
  await retry.focus();
  await expect(retry).toBeFocused();
  const payments = page.locator('.workspace-section').filter({has: history});
  await captureDocumentation(page, 'cabinet/receipts-retry.png', payments);
  await retry.press('Enter');
  await expect(page.getByText('Тестовая подписка', {exact: true})).toBeVisible();
  await expect(history).toBeVisible();
  await expect(retry).toHaveCount(0);
  await expect(page.getByRole('region', {name: 'Чеки', exact: true})).toBeFocused();
  expect(reads).toBe(2);
  await captureDocumentation(page, 'cabinet/receipts-recovered.png', payments);
});

test('a customer without partner access sees one heading and the explanation', async ({page}) => {
  await page.route('**/api/me/partner', route => route.fulfill({status: 404, json: {detail: 'Not found'}}));
  await signIn(page);
  await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: /Партнёрский кабинет/}).click();
  await expect(page.getByRole('heading', {name: 'Партнёрский кабинет', exact: true})).toHaveCount(1);
  await expect(page.getByRole('status').filter({hasText: 'Обратитесь к оператору магазина.'})).toBeVisible();
  await expect(page.getByRole('button', {name: 'Запросить выплату'})).toHaveCount(0);
  await captureDocumentation(page, 'cabinet/partner-unavailable.png');
});

test('partner can recover the balance with the keyboard after a confirmed withdrawal', async ({page}) => {
  let reads = 0;
  let submissions = 0;
  await page.route('**/api/me/partner', route => {
    reads++;
    if (reads === 2) return route.fulfill({status: 503, json: {detail: 'Temporary outage'}});
    return route.fulfill({json: {
      name: 'Демо', balance: reads === 1 ? '100.00' : '75.00', currency: 'RUB',
      commission_percent: 5, enabled: true, link: 'https://example.test/partner', commissions: [], withdrawals: [],
    }});
  });
  await page.route('**/api/me/partner/withdrawals', route => {
    expect(route.request().method()).toBe('POST');
    submissions++;
    return route.fulfill({status: 201, json: {id: 1}});
  });
  await signIn(page);
  await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: /Партнёрский кабинет/}).click();
  const region = page.getByRole('region', {name: 'Партнёрский кабинет', exact: true});
  await region.getByLabel('Сумма', {exact: true}).fill('25');
  await region.getByLabel('Реквизиты').fill('Демо');
  await region.getByRole('button', {name: 'Запросить выплату'}).click();
  await expect(region.getByRole('alert')).toHaveText('Не удалось загрузить партнёрский кабинет.');
  await expect(region.getByRole('status')).toContainText('Заявка сохранена');
  await expect(region.getByText(/100\.00 RUB/)).toHaveCount(0);
  await expect(region.getByRole('button', {name: 'Запросить выплату'})).toHaveCount(0);
  await captureDocumentation(page, 'cabinet/partner-balance-retry.png', region);
  await region.getByRole('button', {name: 'Повторить загрузку'}).press('Enter');
  await expect(region.getByText(/75\.00 RUB/)).toBeVisible();
  await expect(region).toBeFocused();
  expect(submissions).toBe(1);
  expect(reads).toBe(3);
});

test('partner history follows the selected language and preserves issued references', async ({page}) => {
  await page.route('**/api/me/partner', route => route.fulfill({json: {
    name: 'Сумма', balance: '75.00', currency: 'RUB', commission_percent: 5, enabled: true,
    link: 'https://example.test/partner',
    commissions: [{id: 1, amount: '5.00', currency: 'RUB', percent: 5, created_at: '2026-12-01T10:00:00Z', status: 'reversed'}],
    withdrawals: [{id: 2, amount: '25.00', currency: 'RUB', status: 'paid', reference: 'Реквизиты'}],
  }}));
  await signIn(page);
  await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: /Партнёрский кабинет/}).click();
  for (const [locale, title, reversed, paid] of [
    ['ru', 'Партнёрский кабинет', 'Отменено возвратом', 'Выплачена'],
    ['en', 'Partner dashboard', 'Reversed by refund', 'Paid'],
    ['uk', 'Партнерський кабінет', 'Скасовано через повернення коштів', 'Виплачено'],
  ]) {
    if (locale !== 'ru') await page.locator('.lang-btn').click();
    await expect(page.locator('html')).toHaveAttribute('lang', locale);
    const region = page.getByRole('region', {name: title, exact: true});
    await expect(region.getByRole('heading', {name: 'Сумма', exact: true})).toBeVisible();
    await expect(region.getByRole('cell', {name: reversed, exact: true})).toBeVisible();
    await expect(region.getByRole('cell', {name: paid, exact: true})).toBeVisible();
    await expect(region.getByRole('cell', {name: 'Реквизиты', exact: true})).toBeVisible();
  }
});

test('referral graph updates its accessible name and member labels when the language changes', async ({page}) => {
  await page.route('**/api/me/referral/network', route => route.fulfill({json: {
    nodes: [{id: 'root', parent: null, level: 0}, {id: 'child', parent: 'root', level: 1}],
    level_counts: [{level: 1, count: 1}], truncated: true,
  }}));
  await signIn(page);
  await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: /Реферальная программа/}).click();
  for (const [locale, title, child] of [
    ['ru', 'Обезличенный граф реферальной сети', 'Участник 1'],
    ['en', 'Anonymous referral network graph', 'Member 1'],
    ['uk', 'Знеособлений граф реферальної мережі', 'Учасник 1'],
  ]) {
    if (locale !== 'ru') await page.locator('.lang-btn').click();
    await expect(page.locator('html')).toHaveAttribute('lang', locale);
    const graph = page.getByRole('img', {name: title, exact: true});
    await expect(graph).toBeVisible();
    await expect(graph.getByText(child, {exact: true})).toBeVisible();
  }
});

test('profile can be renamed from the security section', async ({page}) => {
  await signIn(page);
  await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: /Безопасность/}).click();
  const profile = page.getByRole('region', {name: 'Профиль'});
  await expect(profile.getByText('customer@example.test')).toBeVisible();
  await profile.getByRole('button', {name: 'Изменить имя'}).click();
  await profile.getByLabel('Имя в кабинете').fill('Browser Customer');
  await captureDocumentation(page, 'cabinet/profile-form.png', profile);
  await profile.getByRole('button', {name: 'Сохранить'}).click();
  await expect(profile.getByText('Профиль сохранён')).toBeVisible();
  await expect(profile.getByText('Browser Customer')).toBeVisible();
  await captureDocumentation(page, 'cabinet/profile-saved.png', profile);
});

test("acceptance: a customer renews the selected subscription and sees the updated expiration", async ({page}) => {
  const subscription = {
    id: 21,
    name: "Тестовая подписка",
    expires_at: new Date(Date.now() + 10 * 86_400_000).toISOString(),
  };
  const renewal = {plan_id: 7, subscription_id: subscription.id};
  let writes = 0;
  await page.route("**/api/me/dashboard", async (route) => {
    const response = await route.fetch();
    const dashboard = await response.json();
    await route.fulfill({response, json: {...dashboard, subscription}});
  });
  await page.route("**/api/me/subscriptions", (route) =>
    route.fulfill({json: [{...subscription, plan: "Месяц"}]}));
  await page.route("**/api/plans", (route) =>
    route.fulfill({json: [{id: renewal.plan_id, name: "Месяц", price: 199, duration_days: 30}]}));
  await page.route("**/api/me/wallet/spend", async (route) => {
    expect(route.request().method()).toBe("POST");
    expect(route.request().postDataJSON()).toMatchObject(renewal);
    expect(route.request().postDataJSON()).not.toHaveProperty("new_subscription");
    writes++;
    subscription.expires_at = new Date(Date.parse(subscription.expires_at) + 30 * 86_400_000).toISOString();
    await route.fulfill({json: {ok: true}});
  });

  await signIn(page);
  const status = page.getByRole("region", {name: "Статус подписки"});
  await expect(status.getByText(subscription.name)).toBeVisible();
  await expect(status.getByText("10 дней", {exact: true})).toBeVisible();
  await status.getByRole("button", {name: "Продлить подписку"}).click();
  const target = page.getByLabel("Для какой подписки");
  await expect(target).toHaveValue("current");
  const plan = page.getByRole("article", {name: "Месяц", exact: true});
  await expect(plan).toBeVisible();
  await page.evaluate(() => window.scrollTo(0, 0));
  await expect(page.getByText("Добро пожаловать", {exact: true})).toBeHidden();
  await captureDocumentation(page, "cabinet/renewal-selection.png");
  await plan.getByRole("button", {name: "С баланса"}).click();
  await expect(page.getByText("Оплачено с баланса", {exact: true})).toBeVisible();
  expect(writes).toBe(1);
  await page.getByRole("navigation", {name: "Разделы кабинета"}).getByRole("button", {name: /Обзор/}).click();
  await expect(status.getByText(subscription.name)).toBeVisible();
  await expect(status.getByText("40 дней", {exact: true})).toBeVisible();
  const expiration = status.locator(".sub-stat small").first();
  const expiresAt = new Date(subscription.expires_at);
  await expect(expiration).toContainText(expiresAt.toLocaleDateString("ru"));
  await captureDocumentation(page, "cabinet/renewal-result.png", status);
  for (const locale of ["en", "uk"] as const) {
    await page.locator(".lang-btn").click();
    await expect(page.locator("html")).toHaveAttribute("lang", locale);
    await expect(expiration).toContainText(expiresAt.toLocaleDateString(locale));
  }
});

for (const [lang, label, duration] of [
  ['ru', 'До конца акции', '2 дн. 5 ч 7 мин'],
  ['en', 'Ends in', '2 days 5 hr 7 min'],
  ['uk', 'До кінця акції', '2 дн. 5 год 7 хв'],
] as const) {
  test(`Telegram Mini App localizes the offer countdown in ${lang}`, async ({page}) => {
    await page.setViewportSize({width: 390, height: 844});
    const now = Date.now();
    await page.clock.setFixedTime(now);
    const ends = new Date(now + (2 * 86400 + 5 * 3600 + 7 * 60) * 1000).toISOString();
    await page.route('**/api/app-config*', async route => {
      const response = await route.fetch();
      const config = await response.json();
      await route.fulfill({response, json: {...config, promos: [
        {id: 'offer', title: 'Fixture offer', ends_at: ends},
        {id: 'expired', title: 'Expired offer', ends_at: '2020-01-01T00:00:00Z'},
      ]}});
    });
    await page.addInitScript(({lang, initData}) => {
      localStorage.setItem('rw_lang', lang);
      (window as any).Telegram = {WebApp: {initData}};
    }, {lang, initData: signedLaunch()});
    const login = page.waitForResponse(miniAppOrigin + '/api/auth/telegram');
    await page.goto(miniAppOrigin + '/cabinet/');
    expect((await login).status()).toBe(200);
    await expect(page.locator('html')).toHaveAttribute('lang', lang);
    const offer = page.getByRole('article').filter({hasText: 'Fixture offer'});
    await expect(offer.locator('.promo-timer')).toHaveText(`${label}: ${duration}`);
    await expect(page.getByText('Expired offer')).toHaveCount(0);
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
  });
}

for (const [lang, group, summary, offline] of [
  ['en', 'All servers', 'Online 0 of 1', 'Offline'],
  ['uk', 'Усі сервери', 'Онлайн 0 з 1', 'Офлайн'],
] as const) {
  test(`Telegram Mini App localizes server status in ${lang}`, async ({page}) => {
    await page.setViewportSize({width: 390, height: 844});
    await page.route('**/api/app-config*', async route => {
      const response = await route.fetch();
      const config = await response.json();
      await route.fulfill({response, json: {...config, servers: {categories: [], show_load: true}}});
    });
    await page.route('**/api/me/servers', route => route.fulfill({json: {
      ok: true, online: 0, total: 1, nodes: [{name: 'Fixture server', country: 'DE', status: 'offline'}],
    }}));
    await page.addInitScript(({lang, initData}) => {
      localStorage.setItem('rw_lang', lang);
      (window as any).Telegram = {WebApp: {initData}};
    }, {lang, initData: signedLaunch()});
    const login = page.waitForResponse(miniAppOrigin + '/api/auth/telegram');
    await page.goto(miniAppOrigin + '/cabinet/');
    expect((await login).status()).toBe(200);
    await expect(page.locator('html')).toHaveAttribute('lang', lang);
    const catalog = page.locator('.server-catalog');
    await expect(catalog.getByRole('heading', {name: `${group} · 1`})).toBeVisible();
    await expect(catalog.getByText(summary, {exact: true})).toBeVisible();
    const server = catalog.getByRole('article').filter({hasText: 'Fixture server'});
    await expect(server.getByText(offline, {exact: true})).toBeVisible();
    await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
  });
}

test('Telegram Mini App keeps keyboard focus during Ukrainian offer consent and allows a retry', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.route('**/api/app-config*', async route => {
    const response = await route.fetch();
    const config = await response.json();
    await route.fulfill({response, json: {...config, consent: {
      enabled: true, required_for_payment: true, version: 'fixture-v2', text: 'Погоджуюся з умовами', page_slug: 'offer',
    }}});
  });
  let fail!: () => void;
  const pending = new Promise<void>(resolve => { fail = resolve; });
  const submissions: unknown[] = [];
  await page.route('**/api/me/consent', async route => {
    if (route.request().method() === 'GET') return route.fulfill({json: {accepted: false}});
    submissions.push(route.request().postDataJSON());
    if (submissions.length === 1) {
      await pending;
      return route.fulfill({status: 503, json: {detail: 'Збереження тимчасово недоступне'}});
    }
    return route.fulfill({json: {accepted: true}});
  });
  await page.addInitScript(initData => {
    localStorage.setItem('rw_lang', 'uk');
    (window as any).Telegram = {WebApp: {initData}};
  }, signedLaunch());
  const login = page.waitForResponse(miniAppOrigin + '/api/auth/telegram');
  await page.goto(miniAppOrigin + '/cabinet/');
  expect((await login).status()).toBe(200);
  await expect(page.locator('html')).toHaveAttribute('lang', 'uk');
  await page.evaluate(() => { location.hash = 'plans'; });
  const consent = page.getByRole('region', {name: 'Умови використання'});
  const agree = consent.getByRole('button', {name: 'Приймаю'});
  try {
    await expect(consent.getByRole('link', {name: 'Прочитати умови'})).toHaveAttribute('href', '#page/offer');
    await expect(agree).toBeDisabled();
    await consent.getByRole('checkbox', {name: 'Погоджуюся з умовами'}).press('Space');
    await agree.press('Enter');
    await expect(consent.getByRole('status')).toHaveText('Зберігаємо згоду…');
    await expect(agree).toBeFocused();
    await page.keyboard.press('Enter');
    await expect.poll(() => submissions.length).toBe(1);
  } finally { fail(); }
  await expect(consent.getByRole('alert')).toHaveText('Збереження тимчасово недоступне');
  await expect(agree).toBeFocused();
  await expect(agree).toBeEnabled();
  await page.keyboard.press('Enter');
  await expect(consent).toHaveCount(0);
  expect(submissions).toEqual([
    {version: 'fixture-v2', source: 'miniapp'}, {version: 'fixture-v2', source: 'miniapp'},
  ]);
});

test('Telegram Mini App integration drives theme, haptics, BackButton and MainButton', async ({page}) => {
  await page.route('**/api/public/config', async route => {
    const response = await route.fetch();
    const config = await response.json();
    await route.fulfill({response, json: {
      ...config,
      fields: [{key: 'contact_info', label: 'Контактная информация', value: 'Сведения о магазине'}],
      miniapp: {...config.miniapp, buttons: [
        {id: 'contact-info', type: 'field', title: 'Показать контакты', field_key: 'contact_info'},
      ]},
    }});
  });
  await page.addInitScript((initData) => {
    localStorage.setItem('rw_lang', 'ru');
    const calls: string[] = [];
    (window as any).__tgCalls = calls;
    const button = (name: string) => {
      const handlers: (() => void)[] = [];
      return {
        handlers,
        text: '',
        visible: false,
        show() { this.visible = true; calls.push(`${name}.show`); },
        hide() { this.visible = false; calls.push(`${name}.hide`); },
        onClick(cb: () => void) { handlers.push(cb); },
        offClick(cb: () => void) { const i = handlers.indexOf(cb); if (i >= 0) handlers.splice(i, 1); },
        setParams(p: any) { if (p.text) this.text = p.text; if (p.is_visible) this.visible = true; calls.push(`${name}.setParams:${p.text}`); },
        showProgress() {}, hideProgress() {},
      };
    };
    (window as any).Telegram = {WebApp: {
      initData, version: '8.0', platform: 'ios', colorScheme: 'light',
      themeParams: {button_color: '#2481cc'}, viewportStableHeight: 700,
      safeAreaInset: {top: 0, bottom: 20}, contentSafeAreaInset: {top: 0, bottom: 0},
      isVersionAtLeast: () => true,
      ready: () => calls.push('ready'), expand: () => calls.push('expand'),
      disableVerticalSwipes: () => calls.push('disableVerticalSwipes'),
      setHeaderColor: (c: string) => calls.push(`header:${c}`), setBackgroundColor: (c: string) => calls.push(`bg:${c}`),
      setBottomBarColor: () => undefined, onEvent: () => undefined, offEvent: () => undefined,
      enableClosingConfirmation: () => calls.push('closing:on'), disableClosingConfirmation: () => calls.push('closing:off'),
      HapticFeedback: {
        impactOccurred: (s: string) => calls.push(`impact:${s}`),
        notificationOccurred: (s: string) => calls.push(`notify:${s}`),
        selectionChanged: () => calls.push('selection'),
      },
      BackButton: button('back'), MainButton: button('main'),
    }};
  }, signedLaunch());
  await page.setViewportSize({width: 390, height: 844});
  const dashboard = page.waitForResponse(miniAppOrigin + '/api/me/dashboard');
  const login = page.waitForResponse(miniAppOrigin + '/api/auth/telegram');
  await page.goto(miniAppOrigin + '/cabinet/');
  const response = await login;
  expect(response.status()).toBe(200);
  const account = await response.json();
  expect(account).toMatchObject({telegram_id: 71009, username: 'miniapp_browser'});
  expect((await (await dashboard).json()).user).toMatchObject({id: account.id, username: account.username});
  expect((await page.context().cookies(miniAppOrigin)).some(c => c.name === 'rw_user' && c.httpOnly)).toBe(true);
  await expect(page.getByRole('region', {name: 'Статус подписки'})).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
  await expect(page.locator('html')).toHaveAttribute('data-surface', 'miniapp');
  await expectScrollToRespectMotionPreference(page,
    page.getByRole('button', {name: 'Показать контакты'}),
    page.locator('#field-contact_info'));
  const calls = () => page.evaluate(() => (window as any).__tgCalls as string[]);
  await expect.poll(calls).toEqual(expect.arrayContaining(['ready', 'expand', 'disableVerticalSwipes', 'header:#ffffff', 'main.setParams:Выбрать тариф']));
  expect(await page.evaluate(() => (window as any).Telegram.WebApp.BackButton.visible)).toBe(false);

  await page.getByRole('navigation', {name: 'Основные разделы'}).getByRole('button', {name: /Подключение/}).click();
  await expect.poll(calls).toEqual(expect.arrayContaining(['impact:light', 'selection', 'back.show']));
  // Native BackButton returns to the previous section.
  await page.evaluate(() => (window as any).Telegram.WebApp.BackButton.handlers.forEach((cb: () => void) => cb()));
  await expect(page.getByRole('region', {name: 'Статус подписки'})).toBeVisible();
  await expect.poll(() => page.evaluate(() => (window as any).Telegram.WebApp.BackButton.visible)).toBe(false);
  // MainButton opens the tariff list on a fresh account.
  await page.evaluate(() => (window as any).Telegram.WebApp.MainButton.handlers.forEach((cb: () => void) => cb()));
  await expect(page.getByRole('heading', {name: 'Тарифы', level: 2})).toBeVisible();

  // Wait for the navigation effect to record the tab before tearing down the document.
  await expect(page).toHaveURL(/#plans$/);
  await page.context().clearCookies();
  const again = page.waitForResponse(miniAppOrigin + '/api/auth/telegram');
  await page.reload();
  expect(await (await again).json()).toEqual(account);
  await expect(page.getByRole('heading', {name: 'Тарифы', level: 2})).toBeVisible();
  await expect(page.locator('html')).toHaveAttribute('data-surface', 'miniapp');
  await expect.poll(calls).toContain('ready');
  await expect.poll(() => page.evaluate(() => {
    const back = (window as any).Telegram.WebApp.BackButton;
    return {visible: back.visible, handlers: back.handlers.length};
  })).toEqual({visible: true, handlers: 1});
  await page.evaluate(() => (window as any).Telegram.WebApp.BackButton.handlers[0]());
  await expect(page.getByRole('region', {name: 'Статус подписки'})).toBeVisible();
  await expect.poll(() => page.evaluate(() => {
    const app = (window as any).Telegram.WebApp;
    return {backVisible: app.BackButton.visible, mainHandlers: app.MainButton.handlers.length};
  })).toEqual({backVisible: false, mainHandlers: 1});
});


test('passkey sign-in failure is announced and leaves the password form usable', async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  let allowReply!: () => void;
  const reply = new Promise<void>(resolve => { allowReply = resolve; });
  let attempts = 0;
  await page.route('**/api/auth/passkeys/login/options', async route => {
    attempts++;
    await reply;
    await route.fulfill({status: 503, json: {detail: 'Не удалось войти с ключом доступа.'}});
  });
  await page.goto('/cabinet/');
  const password = page.getByLabel('Пароль', {exact: true});
  await password.fill('fixture-kept-password');
  const passkey = page.getByRole('button', {name: 'Войти с ключом доступа', exact: true});
  await passkey.click();
  await expect(passkey).toBeDisabled();
  allowReply();
  await expect(page.locator('.toast')).toHaveAttribute('role', 'alert');
  await expect(page.locator('.toast')).toHaveText('Не удалось войти с ключом доступа.');
  await expect(passkey).toBeEnabled();
  await expect(password).toHaveValue('fixture-kept-password');
  expect(attempts).toBe(1);
});

test('unsupported passkey sign-in offers a localized browser requirement', async ({page}) => {
  await page.addInitScript(() => {
    localStorage.setItem('rw_lang', 'ru');
    Object.defineProperty(window, 'PublicKeyCredential', {value: undefined});
  });
  await page.goto('/cabinet/');
  for (const [locale, action, error] of [
    ['ru', 'Войти с ключом доступа', 'Ключи доступа требуют HTTPS и браузер с поддержкой WebAuthn.'],
    ['en', 'Sign in with a passkey', 'Passkeys require HTTPS and a browser that supports WebAuthn.'],
    ['uk', 'Увійти з ключем доступу', 'Для ключів доступу потрібні HTTPS і браузер з підтримкою WebAuthn.'],
  ]) {
    await expect(page.locator('html')).toHaveAttribute('lang', locale);
    const passkey = page.getByRole('button', {name: action, exact: true});
    await passkey.click();
    await expect(page.locator('.toast')).toHaveAttribute('role', 'alert');
    await expect(page.locator('.toast')).toHaveText(error);
    await expect(passkey).toBeEnabled();
    if (locale !== 'uk') await page.locator('.lang-btn').click();
  }
});

test('authentication tabs expose their panel and support keyboard selection without losing input', async ({page}) => {
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/cabinet/');
  const tabs = page.getByRole('tablist', {name: 'Вход и регистрация'});
  const login = tabs.getByRole('tab', {name: 'Вход', exact: true});
  const register = tabs.getByRole('tab', {name: 'Регистрация', exact: true});
  const email = page.getByLabel('Электронная почта');
  await email.fill('keyboard@example.test');
  await login.focus();
  await page.keyboard.press('ArrowRight');
  await expect(register).toBeFocused();
  await expect(register).toHaveAttribute('aria-selected', 'true');
  await expect(register).toHaveAttribute('tabindex', '0');
  await expect(login).toHaveAttribute('tabindex', '-1');
  const panel = page.getByRole('tabpanel', {name: 'Регистрация', exact: true});
  await expect(panel).toHaveAttribute('id', await register.getAttribute('aria-controls') as string);
  await expect(panel.getByLabel('Имя пользователя')).toBeVisible();
  await expect(email).toHaveValue('keyboard@example.test');
  await page.keyboard.press('Home');
  await expect(login).toBeFocused();
  await expect(page.getByRole('tabpanel', {name: 'Вход', exact: true})).toBeVisible();
  await page.keyboard.press('End');
  await expect(register).toBeFocused();
  await page.keyboard.press('ArrowRight');
  await expect(login).toBeFocused();
  await page.keyboard.press('ArrowLeft');
  await expect(register).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.getByLabel('Имя пользователя')).toBeFocused();
  await expect(email).toHaveValue('keyboard@example.test');
});

test('a late legacy menu cannot erase a configured family deep link', async ({page}) => {
  await signIn(page);
  await page.route('**/api/app-config*', async route => {
    const response = await route.fetch();
    const config = await response.json();
    config.navigation.push({slug: 'family', kind: 'family', title: 'Семья', icon: 'heart'});
    await route.fulfill({response, json: config});
  });
  await page.route('**/api/public/cabinet-menu', async route => {
    // Let the richer app config arrive before the older response, which lacks family.
    await page.waitForFunction(() => localStorage.getItem('rw_app_config_v1')?.includes('"kind":"family"'));
    await route.fulfill({json: [{slug: 'overview', kind: 'overview', title: 'Обзор'}]});
  });
  await page.goto('/cabinet/?source=invite#family');
  const nav = page.getByRole('navigation', {name: 'Разделы кабинета'});
  await expect(nav.getByRole('button', {name: 'Семья', exact: true})).toHaveAttribute('aria-current', 'page');
  await expect(page.getByRole('heading', {name: 'Семейная подписка'})).toBeVisible();
  await expect(page).toHaveURL(/#family$/);
});

test('family invitation survives a failed keyboard submission and a language switch', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await signIn(page);
  await page.route('**/api/app-config*', async route => {
    const response = await route.fetch();
    const config = await response.json();
    if (!config.navigation.some((item: {slug: string}) => item.slug === 'family')) {
      config.navigation.push({slug: 'family', kind: 'family', title: 'Семья', icon: 'heart'});
    }
    await route.fulfill({response, json: config});
  });
  const requests: string[] = [];
  let releaseFailure!: () => void;
  const held = new Promise<void>(resolve => { releaseFailure = resolve; });
  await page.route('**/api/me/family', route => route.fulfill({json: {owned: [], member_of: []}}));
  await page.route('**/api/me/family/join', async route => {
    requests.push(route.request().postDataJSON().code);
    if (requests.length === 1) {
      await held;
      await route.fulfill({status: 404, json: {detail: 'Приглашение не найдено или устарело'}});
    } else {
      await route.fulfill({json: {ok: true, member_id: 7}});
    }
  });
  await page.goto('/cabinet/?family=AbC12345#family');
  const field = page.getByLabel('Код приглашения', {exact: true});
  await expect(field).toHaveValue('AbC12345');
  const join = page.getByRole('button', {name: 'Присоединиться', exact: true});
  await join.focus();
  await page.keyboard.press('Enter');
  try {
    await expect(join).toHaveAttribute('aria-disabled', 'true');
    await page.keyboard.press('Enter');
    await expect.poll(() => requests.length).toBe(1);
  } finally {
    releaseFailure();
  }
  const toast = page.locator('.toast');
  await expect(toast).toHaveAttribute('role', 'alert');
  await expect(toast).toHaveText('Приглашение не найдено или устарело');
  await expect(join).toBeFocused();
  await expect(field).toHaveValue('AbC12345');

  await page.locator('.lang-btn').click();
  await expect(page.getByLabel('Invitation code', {exact: true})).toHaveValue('AbC12345');
  await expect(toast).toHaveText('The invitation was not found or has expired.');
  await page.locator('.lang-btn').click();
  const translatedField = page.getByLabel('Код запрошення', {exact: true});
  await expect(translatedField).toHaveValue('AbC12345');
  await expect(toast).toHaveText('Запрошення не знайдено або термін його дії минув.');
  const retry = page.getByRole('button', {name: 'Приєднатися', exact: true});
  await retry.focus();
  await page.keyboard.press('Enter');
  await expect(translatedField).toHaveValue('');
  expect(requests).toEqual(['AbC12345', 'AbC12345']);
  await expect(toast).toHaveAttribute('role', 'status');
  await expect(toast).toHaveText('Ви приєдналися до сім’ї. Ключ VPN з’явиться в розділі «Підключення».');
});

test('the public menu still opens custom sections without app-config', async ({page}) => {
  await page.route('**/api/app-config*', route => route.abort());
  await page.route('**/api/public/cabinet-menu', route => route.fulfill({
    json: {items: [{slug: 'guide', kind: 'custom', title: 'Памятка', body: 'Условия подключения'}]},
  }));
  await signIn(page);
  const nav = page.getByRole('navigation', {name: 'Разделы кабинета'});
  await nav.getByRole('button', {name: 'Памятка'}).click();
  await expect(page.getByText('Условия подключения', {exact: true})).toBeVisible();
  await expect(page).toHaveURL(/#guide$/);
  await expect(nav.getByRole('button', {name: 'Устройства', exact: true})).toHaveCount(1);
});

// Match content inside each panel, not just the navigation label or its banner.
const cabinetSections = [
  ['overview', 'Обзор', 'МОЯ ПОДПИСКА'],
  ['plans', 'Тарифы', 'Выберите тариф и способ оплаты'],
  ['trial', 'Пробный период', 'Пробный период ·'],
  ['connection', 'Подключение', 'Ссылка подписки'],
  ['surveys', 'Опросы', 'Ответы отправляются один раз'],
  ['giveaways', 'Конкурсы и призы', 'Участие бесплатно'],
  ['support', 'Поддержка', 'Новое обращение'],
  ['status', 'Состояние сервиса', 'Онлайн'],
  ['info', 'Информация', 'Документы пока не опубликованы'],
  ['family', 'Семья', 'Семейная подписка'],
  ['company', 'Компания', 'Если работодатель подключил'],
  ['custom', 'Памятка', 'Условия подключения'],
  ['devices', 'Устройства', 'Мои устройства'],
  ['partner', 'Партнёрский кабинет', 'Партнёрский кабинет не подключён'],
  ['servers', 'Серверы', 'Статус узлов'],
  ['wallet', 'Кошелёк', 'Баланс'],
  ['subscription', 'Моя подписка', 'Мои подписки'],
  ['payments', 'Платежи', 'Оплата и выдача VPN'],
  ['gifts', 'Подарки', 'Активировать подарок'],
  ['referral', 'Реферальная программа', 'Приглашайте друзей'],
  ['notifications', 'Уведомления', 'Уведомлений пока нет'],
  ['security', 'Безопасность', 'Изменить'],
] as const;

for (const width of [1440, 390]) {
  test(`all cabinet sections render their content at ${width}px`, async ({page}) => {
    test.setTimeout(90_000);
    const errors: string[] = [];
    page.on('pageerror', error => errors.push(error.message));
    await page.setViewportSize({width, height: width === 390 ? 844 : 900});
    // Only the optional menu entries are supplied. Panels use the fixture server.
    await page.route('**/api/app-config*', async route => {
      const response = await route.fetch();
      const config = await response.json();
      for (const [kind, title] of cabinetSections) {
        if (['family', 'company', 'custom'].includes(kind) && !config.navigation.some((n: {kind: string}) => n.kind === kind)) {
          config.navigation.push({slug: kind, kind, title, icon: 'users', body: kind === 'custom' ? 'Условия подключения' : ''});
        }
      }
      await route.fulfill({response, json: config});
    });
    await signIn(page);
    const nav = page.locator('nav.side-nav');
    const panel = page.locator('main.user-main > .panel');
    await expect(nav.locator('button')).toHaveCount(cabinetSections.length);
    for (const [slug, label, content] of cabinetSections) {
      await test.step(slug, async () => {
        if (width === 390) await page.getByRole('navigation', {name: 'Основные разделы'}).getByRole('button', {name: /Ещё/}).click();
        // Earlier scenarios can deliver a campaign to this customer.
        const inbox = slug === 'notifications' ? page.waitForResponse('**/api/me/notifications') : null;
        await nav.getByRole('button', {name: label, exact: true}).click();
        await expect(page).toHaveURL(url => url.hash === '#' + slug);
        await expect(nav.locator('[aria-current=page]')).toHaveText(label);
        await expect(panel).toBeVisible();
        const messages = inbox ? await (await inbox).json() : [];
        if (messages.length) {
          const titles = panel.locator('article.workspace-record strong');
          await expect(titles).toHaveText(messages.map((message: {title: string}) => message.title));
        } else {
          await expect(panel).toContainText(content, {useInnerText: true, ignoreCase: true});
        }
        await expect(panel).not.toContainText(/Раздел не открылся|Раздел не найден|Application error/);
        expect.soft(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), slug).toBeLessThanOrEqual(1);
      });
    }
    expect(errors).toEqual([]);
  });
}

test('one delayed WireGuard request stays accessible when the cabinet language changes', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.route('**/api/me/connection-info', route => route.fulfill({json: {subscription_url: 'https://subscription.example.test/demo'}}));
  await page.route('**/api/me/dashboard', async route => {
    const response = await route.fetch();
    const dashboard = await response.json();
    await route.fulfill({response, json: {...dashboard, subscription: {id: 21, name: 'Тестовая подписка'}}});
  });
  await page.route('**/api/me/subscription/keys', route => route.fulfill({json: {keys: [], wireguard: true}}));
  let requests = 0;
  let finishRequest!: () => void;
  const response = new Promise<void>(resolve => { finishRequest = resolve; });
  await page.route('**/api/me/wg-config', async route => {
    requests++;
    await response;
    await route.fulfill({json: {name: 'Fixture device', filename: 'fixture.conf', config: '# fixture only'}});
  });

  await signIn(page);
  await page.getByRole('navigation', {name: 'Основные разделы'}).getByRole('button', {name: /Подключение/}).click();
  const keys = page.locator('section.form-card').filter({has: page.getByRole('heading', {name: 'WireGuard', exact: true})});
  const waitMessage = keys.getByRole('status');

  try {
    await keys.getByRole('button', {name: 'Получить конфиг WireGuard'}).dblclick();
    await expect.poll(() => requests).toBe(1);
    for (const [locale, text, label] of [
      ['ru', 'Загрузка…', 'Получить конфиг WireGuard'],
      ['en', 'Loading…', 'Get WireGuard configuration'],
      ['uk', 'Завантаження…', 'Отримати конфігурацію WireGuard'],
    ]) {
      await expect(page.locator('html')).toHaveAttribute('lang', locale);
      await expect(waitMessage).toHaveText(text);
      const button = keys.getByRole('button', {name: label});
      await expect(button).toBeDisabled();
      await expect(button).toHaveAttribute('aria-busy', 'true');
      if (locale !== 'uk') await page.locator('.lang-btn').click();
    }
  } finally {
    finishRequest();
  }
  await expect(keys.getByRole('button', {name: 'Завантажити .conf'})).toBeVisible();
  await expect(waitMessage).toHaveCount(0);
  expect(requests).toBe(1);
});

test('saved cart reviews the updated amount before paying from the balance', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  const revision = '2030-01-01T10:00:00';
  let amount = '125.00';
  let completed = false;
  const confirmations: unknown[] = [];
  await page.route('**/api/me/cart', route => route.fulfill({json: {
    cart: completed ? null : {amount: '100.00', price_review: {amount, revision, currency: 'RUB'}},
  }}));
  await page.route('**/api/me/cart/confirm-price', route => {
    confirmations.push(route.request().postDataJSON());
    if (confirmations.length === 1) {
      amount = '150.00';
      return route.fulfill({status: 409, json: {
        detail: {code: 'cart_price_changed', message: 'Цена покупки изменилась. Подтвердите её заново.'},
      }});
    }
    completed = true;
    return route.fulfill({json: {ok: true, payment_id: 1, status: 'paid', fulfillment_status: 'pending'}});
  });

  await signIn(page);
  await expect(page.getByRole('region', {name: 'Отложенная корзина'})).toContainText('125.00 RUB');
  await page.locator('.lang-btn').click();
  await expect(page.getByRole('region', {name: 'Saved cart'})).toContainText('125.00 RUB');
  await page.locator('.lang-btn').click();
  const cart = page.getByRole('region', {name: 'Збережений кошик'});
  const confirm = cart.getByRole('button', {name: 'Підтвердити оплату з балансу'});
  await expect(cart).toContainText('100.00 RUB');
  await confirm.press('Enter');
  await expect(cart.getByRole('alert')).toHaveText('Ціна покупки змінилася. Підтвердьте її ще раз.');
  await expect(cart).toContainText('150.00 RUB');
  await confirm.press('Enter');
  await expect(confirm).toHaveCount(0);
  await expect(cart).toContainText('Доступ до VPN очікує на видачу.');
  await expect(cart.getByRole('button', {name: 'Відкрити платіж №1 в історії'})).toBeVisible();
  await expect(cart.getByRole('alert')).toHaveCount(0);
  const {user} = await (await page.request.get('/api/me/dashboard')).json();
  expect(confirmations).toEqual([
    {revision, amount: '125.00', account_id: user.id},
    {revision, amount: '150.00', account_id: user.id},
  ]);
});

test('saved cart restores its older payment in history only for the same account', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  const revision = '2030-01-01T10:00:00.123456';
  const amount = '150.00';
  let confirmations = 0;
  const historyTargets: (string | null)[] = [];
  const lookups: Record<string, string>[] = [];
  await page.route('**/api/me/cart', route => route.fulfill({json: {
    cart: confirmations ? null : {amount: '100.00', price_review: {amount, revision, currency: 'RUB'}},
  }}));
  await page.route('**/api/me/cart/confirm-price', route => {
    confirmations += 1;
    return route.abort('failed');
  });
  await page.route('**/api/me/billing-center*', route => {
    const target = new URL(route.request().url()).searchParams.get('payment_id');
    historyTargets.push(target);
    const ids = Array.from({length: 50}, (_, i) => 92 - i);
    if (target === '42') ids.push(42);
    return route.fulfill({json: {
      payments: ids.map(id => ({id, amount, currency: 'RUB', status: 'paid', fulfillment_status: 'completed'})),
      imported_payments: [{id: 42, description: 'Старая операция'}],
    }});
  });
  await page.route(/\/api\/me\/cart\/receipt\?/, route => {
    expect(route.request().method()).toBe('GET');
    lookups.push(Object.fromEntries(new URL(route.request().url()).searchParams));
    return route.fulfill({json: {receipt: {ok: true, payment_id: 42, status: 'paid', fulfillment_status: 'processing'}}});
  });
  await signIn(page);
  const {user} = await (await page.request.get('/api/me/dashboard')).json();
  const cart = page.getByRole('region', {name: 'Отложенная корзина'});
  await cart.getByRole('button', {name: 'Подтвердить оплату с баланса'}).press('Enter');
  await expect(cart.getByRole('alert')).toHaveText('Не удалось получить результат оплаты.');
  await page.reload();
  await expect(cart.getByRole('status')).toHaveText('Оплачено с баланса');
  await expect(cart.getByRole('button', {name: /Подтвердить|Повторить/})).toHaveCount(0);
  await expect(cart).toContainText('Доступ к VPN оформляется.');
  await cart.getByRole('button', {name: 'Открыть платёж №42 в истории'}).press('Enter');
  const target = page.getByRole('row').filter({has: page.getByRole('cell', {name: '42', exact: true})});
  await expect(target).toBeFocused();
  await expect(target).toHaveAttribute('aria-current', 'true');
  await expect(target).toContainText('Выдан');
  await expect(page.locator('tr[aria-current="true"]')).toHaveCount(1);
  await expect(cart).toHaveCount(0);

  historyTargets.length = 0;
  await page.reload();
  await expect(target).toBeFocused();
  await expect(target).toHaveAttribute('aria-current', 'true');
  expect(historyTargets).toContain('42');

  // Model another authenticated account in the same tab, without carrying over the original selection.
  let accountId = user.id + 1;
  await page.route('**/api/me/dashboard', async route => {
    const response = await route.fetch();
    const dashboard = await response.json();
    await route.fulfill({response, json: {...dashboard, user: {...dashboard.user, id: accountId}}});
  });
  for (const id of [user.id + 1, user.id]) {
    accountId = id;
    historyTargets.length = 0;
    await page.reload();
    await expect(page.getByRole('heading', {name: 'История платежей'})).toBeVisible();
    await expect(target).toHaveCount(0);
    await expect(page.locator('tr[aria-current="true"]')).toHaveCount(0);
    expect(historyTargets).toEqual([null]);
  }
  expect(confirmations).toBe(1);
  expect(lookups).toEqual([{revision, amount, account_id: String(user.id)}]);
});

test('payment history retries a restored selection without losing receipts or repeating a debit', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await signIn(page);
  const {user} = await (await page.request.get('/api/me/dashboard')).json();
  const targets: (string | null)[] = [];
  let receiptReads = 0;
  let debits = 0;
  await page.route('**/api/me/cart/confirm-price', route => {
    debits++;
    return route.abort();
  });
  await page.route('**/api/me/receipts', route => {
    receiptReads++;
    return route.fulfill({json: [{name: 'Receipt 42', amount: '150.00', kind: 'income', created_at: '2026-10-26T20:00:00Z'}]});
  });
  await page.route('**/api/me/billing-center*', route => {
    expect(route.request().method()).toBe('GET');
    targets.push(new URL(route.request().url()).searchParams.get('payment_id'));
    if (targets.length === 1) return route.fulfill({status: 503, json: {detail: 'Temporary outage'}});
    if (targets.length === 2) return route.fulfill({json: {payments: {}}});
    return route.fulfill({json: {payments: [43, 42].map(id => ({
      id, amount: '150.00', currency: 'RUB', status: 'paid', fulfillment_status: 'completed',
    }))}});
  });
  await page.evaluate(accountId => {
    sessionStorage.setItem('corgi_payment_history_target', JSON.stringify({accountId, id: 42}));
    history.replaceState(null, '', '#payments');
  }, user.id);
  await page.reload();
  const scope = page.locator('.workspace-section');
  const alert = scope.getByRole('alert');
  await expect(alert).toContainText('Не удалось загрузить историю платежей.');
  await expect(scope.getByText('Receipt 42', {exact: true})).toBeVisible();
  await expect(scope.getByText('Операций пока нет')).toHaveCount(0);
  await expect(scope.locator('tr[aria-current]')).toHaveCount(0);
  await page.locator('.lang-btn').click();
  await expect(alert).toContainText('Could not load payment history.');
  await scope.getByRole('button', {name: 'Retry', exact: true}).press('Enter');
  await expect(scope.getByRole('button', {name: 'Retry', exact: true})).toBeFocused();
  await expect.poll(() => targets.length).toBe(2);
  await page.locator('.lang-btn').click();
  await expect(alert).toContainText('Не вдалося завантажити історію платежів.');
  await scope.getByRole('button', {name: 'Повторити завантаження'}).press('Enter');
  await expect(scope.locator('tr[aria-current="true"]')).toBeFocused();
  await expect(scope.locator('tr[aria-current="true"] td').first()).toHaveText('42');
  await expect(alert).toHaveCount(0);
  await expect(scope.getByText('Receipt 42', {exact: true})).toBeVisible();
  await expect(scope.getByRole('columnheader', {name: 'Оплата', exact: true})).toBeVisible();
  await expect(scope.locator('tr[aria-current="true"]')).toContainText('Сплачено');
  await expect(scope.locator('tr[aria-current="true"]')).toContainText('Доступ надано');
  await page.locator('.lang-btn').click();
  await page.locator('.lang-btn').click();
  await expect(scope.getByRole('columnheader', {name: 'Payment', exact: true})).toBeVisible();
  await expect(scope.locator('tr[aria-current="true"]')).toContainText('Paid');
  await expect(scope.locator('tr[aria-current="true"]')).toContainText('Access granted');
  await expect(scope.getByRole('link', {name: 'Receipt #42 · PDF'})).toHaveAttribute('href', /payments\/42\/invoice$/);
  expect(targets).toEqual(['42', '42', '42']);
  expect(receiptReads).toBe(1);
  expect(debits).toBe(0);
});

test('payment history ignores an out-of-range stored selection before the first request', async ({page}) => {
  await signIn(page);
  const {user} = await (await page.request.get('/api/me/dashboard')).json();
  const targets: (string | null)[] = [];
  await page.route('**/api/me/billing-center*', route => {
    const target = new URL(route.request().url()).searchParams.get('payment_id');
    targets.push(target);
    return target ? route.fulfill({status: 422, json: {detail: 'Invalid payment'}})
      : route.fulfill({json: {payments: []}});
  });
  await page.evaluate(accountId => {
    sessionStorage.setItem('corgi_payment_history_target', JSON.stringify({accountId, id: 2147483648}));
    history.replaceState(null, '', '#payments');
  }, user.id);
  await page.reload();
  await expect.poll(() => targets.length).toBe(1);
  expect(targets).toEqual([null]);
  await expect(page.getByText('Операций пока нет')).toBeVisible();
  await expect(page.locator('.workspace-section').getByRole('alert')).toHaveCount(0);
});

test('saved cart reports a provisioning failure and never selects an unrelated payment', async ({page}) => {
  const review = {revision: '2030-01-02T10:00:00.123456', amount: '150.00', currency: 'RUB'};
  let confirmations = 0;
  await page.route('**/api/me/cart', route => route.fulfill({json: {
    cart: confirmations ? null : {amount: '100.00', price_review: review},
  }}));
  await page.route('**/api/me/cart/confirm-price', route => {
    confirmations++;
    return route.fulfill({json: {ok: true, payment_id: 17, status: 'paid', fulfillment_status: 'failed'}});
  });
  await page.route('**/api/me/billing-center?payment_id=17', route => route.fulfill({json: {
    payments: [{id: 117, amount: '150.00', currency: 'RUB', status: 'paid', fulfillment_status: 'completed'}],
  }}));
  await signIn(page);
  await page.locator('.lang-btn').click();
  const cart = page.getByRole('region', {name: 'Saved cart'});
  await cart.getByRole('button').click();
  await expect(cart.getByRole('status')).toHaveText('Paid from balance');
  await expect(cart).toContainText('VPN access could not be granted. Do not pay again. Contact support.');
  await cart.getByRole('button', {name: 'View payment #17 in history'}).click();
  await expect(page.getByText('Payment #17 is not in your recent transactions.', {exact: true})).toBeFocused();
  await expect(page.locator('tr[aria-current="true"]')).toHaveCount(0);
  expect(confirmations).toBe(1);
});

test('saved cart updates pending access through bounded receipt reads without another debit', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  const revision = '2030-01-03T10:00:00.123456';
  const amount = '150.00';
  let confirmations = 0;
  let checks = 0;
  await page.route('**/api/me/cart', route => route.fulfill({json: {
    cart: confirmations ? null : {amount: '100.00', price_review: {amount, revision, currency: 'RUB'}},
  }}));
  await page.route('**/api/me/cart/confirm-price', route => {
    confirmations += 1;
    return route.fulfill({json: {ok: true, payment_id: 42, status: 'paid', fulfillment_status: 'pending'}});
  });
  await signIn(page);
  const {user} = await (await page.request.get('/api/me/dashboard')).json();
  await page.route(/\/api\/me\/cart\/receipt\?/, route => {
    expect(route.request().method()).toBe('GET');
    expect(Object.fromEntries(new URL(route.request().url()).searchParams))
      .toEqual({revision, amount, account_id: String(user.id)});
    checks += 1;
    if (checks === 1) return route.fulfill({status: 502, json: {detail: 'Temporary test failure'}});
    return route.fulfill({json: {receipt: {ok: true, payment_id: checks === 2 ? 43 : 42,
      fulfillment_status: checks === 3 ? 'processing' : 'completed'}}});
  });
  await page.clock.install();
  const cart = page.getByRole('region', {name: 'Отложенная корзина'});
  await cart.getByRole('button', {name: 'Подтвердить оплату с баланса'}).press('Enter');
  await expect(cart).toContainText('Доступ к VPN ожидает выдачи.');
  for (const expected of [1, 2, 3, 4]) {
    const read = page.waitForResponse(/\/api\/me\/cart\/receipt\?/);
    await page.clock.fastForward(5100);
    await (await read).finished();
    expect(checks).toBe(expected);
    await expect(cart.getByRole('status')).toHaveText('Оплачено с баланса');
    await expect(cart).toContainText(expected < 3 ? 'Доступ к VPN ожидает выдачи.'
      : expected === 3 ? 'Доступ к VPN оформляется.' : 'Доступ к VPN выдан.');
    await expect(cart.getByRole('alert')).toHaveCount(0);
  }
  await page.clock.fastForward(35000);
  expect(checks).toBe(4);
  expect(confirmations).toBe(1);
});

test('wallet shortfall asks in the active language and cancellation never starts a top-up', async ({page}) => {
  const requests: string[] = [];
  const prompts: string[] = [];
  await page.route('**/api/plans', route =>
    route.fulfill({json: [{id: 7, name: 'Monthly', price: 199, duration_days: 30}]}));
  await page.route('**/api/me/wallet/spend', route => {
    requests.push('spend');
    return route.fulfill({status: 402, json: {detail: 'Недостаточно средств на балансе'}});
  });
  await page.route(/\/api\/(me\/cart|me\/wallet\/topup|payments\/create)$/, route => {
    if (route.request().method() === 'GET') return route.fallback();
    requests.push(route.request().url());
    return route.abort();
  });
  page.on('dialog', async dialog => {
    prompts.push(dialog.message());
    await dialog.dismiss();
  });
  await signIn(page);
  await page.getByRole('region', {name: 'Статус подписки'}).getByRole('button', {name: 'Выбрать тариф'}).click();
  const plan = page.getByRole('article', {name: 'Monthly', exact: true});
  for (const [locale, label, prompt, error] of [
    ['ru', 'С баланса', 'Не хватает средств. Пополнить баланс минимум на 50 ₽ и автоматически завершить покупку?', 'Недостаточно средств на балансе'],
    ['en', 'Pay from balance', 'Insufficient balance. Top up by at least 50 ₽ and complete the purchase automatically?', 'Insufficient balance'],
    ['uk', 'З балансу', 'Недостатньо коштів. Поповнити баланс щонайменше на 50 ₽ й автоматично завершити покупку?', 'Недостатньо коштів на балансі'],
  ]) {
    if (locale !== 'ru') await page.locator('.lang-btn').click();
    await expect(page.locator('html')).toHaveAttribute('lang', locale);
    const pay = plan.getByRole('button', {name: label, exact: true});
    await pay.click();
    await expect.poll(() => prompts.length).toBe(1);
    expect(prompts.pop()).toBe(prompt);
    await expect(page.getByText(error, {exact: true})).toBeVisible();
    await expect(pay).toBeEnabled();
    expect(requests.splice(0)).toEqual(['spend']);
  }
});

test('wallet checkout only requests the quoted top-up and handles a concurrent balance change', async ({page}) => {
  const amounts: number[] = [];
  const quotes = [
    {bought: false, topup: '50.00'},
    {bought: true, topup: '0.00'},
    {bought: false, topup: '0.00'},
    {bought: false, topup: '-1.00'},
  ];
  await page.route('**/api/plans', route =>
    route.fulfill({json: [{id: 7, name: 'Monthly', price: 199, duration_days: 30}]}));
  await page.route('**/api/me/wallet/spend', route =>
    route.fulfill({status: 402, json: {detail: 'Недостаточно средств на балансе'}}));
  let reviewRequired = false;
  let confirmations = 0;
  await page.route('**/api/me/cart/confirm-price', route => {
    confirmations++;
    return route.abort();
  });
  await page.route('**/api/me/cart', route => {
    if (route.request().method() === 'GET') return route.fulfill({json: {
      cart: reviewRequired ? {amount: '199.00', price_review: {
        amount: '220.00', currency: 'RUB', revision: '2030-01-03T10:00:00.123456',
      }} : null,
    }});
    expect(route.request().method()).toBe('POST');
    expect(route.request().postDataJSON()).toMatchObject({plan_id: 7});
    const quote = quotes.shift()!;
    reviewRequired = !quote.bought && quote.topup === '0.00';
    return route.fulfill({json: quote});
  });
  await page.route('**/api/me/wallet/topup', route => {
    amounts.push(route.request().postDataJSON().amount);
    return route.fulfill({json: {ok: true}});
  });
  page.on('dialog', dialog => dialog.accept());
  await signIn(page);
  await page.getByRole('region', {name: 'Статус подписки'}).getByRole('button', {name: 'Выбрать тариф'}).click();
  await page.locator('.lang-btn').click();
  const pay = page.getByRole('article', {name: 'Monthly', exact: true}).getByRole('button', {name: 'Pay from balance'});
  await pay.click();
  await expect(page.getByText('Top up by 50.00 ₽ to complete the purchase automatically.', {exact: true})).toBeVisible();
  expect(amounts).toEqual([50]);
  await pay.click();
  await expect(page.getByText('Paid from balance', {exact: true})).toBeVisible();
  await pay.click();
  await expect(page.getByText('The cart was saved. Review the amount before paying.', {exact: true})).toBeVisible();
  const review = page.getByRole('region', {name: 'Saved cart'});
  await expect(review).toContainText('220.00 RUB');
  await expect(review.getByRole('button')).toBeEnabled();
  expect(confirmations).toBe(0);
  expect(amounts).toEqual([50]);
  await pay.click();
  await expect(page.getByRole('alert').filter({hasText: 'Purchase incomplete. Check your balance before trying again.'})).toBeVisible();
  expect(quotes).toHaveLength(0);
  expect(amounts).toEqual([50]);
});

test('two owners merge, unlink only the saved Telegram and replace the primary email', async ({page}) => {
  test.setTimeout(60_000);
  const saved = 'saved@example.test';
  const primary = 'primary@example.test';
  const password = 'primary-browser-password';
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));

  async function login(email: string, value: string) {
    await page.context().clearCookies();
    await page.goto('/cabinet/');
    await page.getByLabel('Электронная почта').fill(email);
    await page.getByLabel('Пароль', {exact:true}).fill(value);
    await page.locator('form').getByRole('button', {name:'Войти', exact:true}).click();
  }
  async function security(tab: Page = page) {
    await expect(tab.getByRole('region', {name:'Статус подписки'})).toBeVisible();
    const menu = tab.getByRole('button', {name:'Открыть меню'});
    if (await menu.isVisible()) await menu.click();
    await tab.locator('nav.side-nav').getByRole('button', {name:/Безопасность/}).click();
  }
  await login(saved, 'saved-browser-password');
  await security();
  await page.getByText('1. Создать код в исходном аккаунте').click();
  await page.getByLabel('Текущий пароль исходного аккаунта').fill('saved-browser-password');
  await page.getByRole('button', {name:'Создать одноразовый код'}).click();
  const code = await page.getByLabel('Одноразовый код').inputValue();

  await login(primary, password);
  await security();
  await page.getByLabel('Код исходного аккаунта').fill(code);
  await page.getByRole('button', {name:'Показать план переноса'}).click();
  const merge = page.locator('.account-merge');
  const language = page.locator('.lang-btn');
  await expect(merge.locator('.account-merge-effects')).toBeVisible();
  const originalViewport = page.viewportSize();
  await page.setViewportSize({width: 390, height: 844});
  await language.click();
  await expect(merge.getByRole('checkbox', {name: /irreversible transfer/})).not.toBeChecked();
  await expect(merge.locator('.account-merge-effects')).toContainText('You cannot automatically undo the transfer after confirmation');
  await language.click();
  await expect(merge.getByRole('heading', {name: 'Об’єднання облікових записів'})).toBeVisible();
  await expect(merge.locator('.account-merge-effects')).toContainText('Після підтвердження операцію не можна скасувати автоматично');
  expect(await merge.getByLabel('Код вихідного облікового запису').inputValue() === code).toBe(true);
  expect(await merge.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
  await language.click();
  if (originalViewport) await page.setViewportSize(originalViewport);
  await page.getByLabel('Текущий пароль основного аккаунта').fill(password);
  await page.getByRole('checkbox', {name:/Я проверил план/}).check();
  await page.getByRole('button', {name:'Объединить аккаунты'}).click();

  await expect(page.getByText('Аккаунты объединены. Перенесено подписок: 1, платежей: 0.')).toBeVisible();
  await language.click();
  await expect(merge.getByRole('status')).toHaveText('Accounts merged. Subscriptions transferred: 1. Payments transferred: 0.');
  await language.click();
  await expect(merge.getByRole('status')).toHaveText('Облікові записи об’єднано. Перенесено підписок: 1. Платежів: 0.');
  await language.click();
  const area = page.getByRole('region', {name:'Способы входа'});
  const retained = area.getByRole('button', {name:/Отключить сохранённую привязку.*Telegram/});
  // The second tab holds the same revision until the first one removes the saved link.
  const other = await page.context().newPage();
  await other.setViewportSize({width: 390, height: 844});
  await other.goto('/cabinet/');
  await security(other);
  const stale = other.getByRole('region', {name:'Способы входа'});
  const staleLink = stale.getByRole('button', {name:/Отключить сохранённую привязку.*Telegram/});
  await staleLink.click();
  await stale.getByLabel('Текущий пароль').fill(password);

  await retained.click();
  await area.getByLabel('Текущий пароль').fill(password);
  await area.getByRole('button', {name:'Подтвердить отключение привязки'}).click();
  await expect(page.getByText('Сохранённая привязка отключена.')).toBeVisible();
  await expect(retained).toHaveCount(0);
  await expect(area.getByRole('button', {name:'Отключить основную привязку Telegram'})).toBeEnabled();

  const conflict = other.waitForResponse(r => r.url().endsWith('/api/me/security/login-methods/retained/unlink'));
  await stale.getByRole('button', {name:'Подтвердить отключение привязки'}).click();
  expect((await conflict).status()).toBe(409);
  const refresh = stale.getByRole('button', {name:'Обновить данные'});
  await expect(refresh).toBeFocused();
  await refresh.press('Enter');
  await expect(stale.getByRole('heading', {name:'Способы входа'})).toBeFocused();
  await expect(staleLink).toHaveCount(0);
  await expect(stale.getByRole('button', {name:'Отключить основную привязку Telegram'})).toBeEnabled();
  await other.close();

  await area.getByRole('button', {name:/Заменить основную почту/}).click();
  const currentPassword = area.getByLabel('Текущий пароль');
  await currentPassword.fill('incorrect-password');
  const denied = page.waitForResponse(r => r.url().endsWith('/api/me/security/login-methods/email/replace'));
  await area.getByRole('button', {name:'Подтвердить замену почты'}).click();
  expect((await denied).status()).toBe(401);
  await expect(currentPassword).toBeFocused();
  await expect(currentPassword).toHaveValue('');
  await expect(currentPassword).toHaveAttribute('aria-invalid', 'true');
  await expect(currentPassword).toHaveAccessibleDescription(/Текущий пароль неверен/);
  await currentPassword.fill(password);
  await currentPassword.press('Enter');
  await expect(page.getByText('Основная почта заменена. Прежний адрес отключён.')).toBeVisible();
  const profile = page.getByRole('region', {name:'Профиль'});
  await expect(profile.getByText(saved)).toBeVisible();
  const rejected = page.waitForResponse(response =>
    response.request().method() === 'POST' && response.url().endsWith('/api/auth/login'));
  await login(primary, password);
  expect((await rejected).status()).toBe(401);
  await expect(page.locator('.toast.error[role="alert"]')).toBeVisible();
  await login(saved, password);
  await security();
  await expect(profile.getByText(saved)).toBeVisible();
  await expect(area.getByRole('button', {name:'Отключить основную привязку Telegram'})).toBeEnabled();
  await expect(retained).toHaveCount(0);
});

for (const [lang, hint] of [
  ['ru', 'Откройте мини-приложение заново из Telegram'],
  ['en', 'Reopen the mini app from Telegram'],
  ['uk', 'Знову відкрийте мінізастосунок у Telegram'],
] as const) {
  test('Telegram Mini App explains a rejected launch and allows retry in ' + lang, async ({page}) => {
    const expired = signedLaunch(7200);
    await page.addInitScript(({lang, expired}) => {
      localStorage.setItem('rw_lang', lang);
      (window as any).Telegram = {WebApp: {initData: expired}};
    }, {lang, expired});
    await page.setViewportSize({width: 360, height: 780});
    const rejected = page.waitForResponse(miniAppOrigin + '/api/auth/telegram');
    await page.goto(miniAppOrigin + '/cabinet/');
    expect((await rejected).status()).toBe(401);
    const alert = page.locator('.auth-layout').getByRole('alert');
    await expect(alert).toContainText(hint);
    await expect(alert).not.toContainText('initData');
    const retry = page.locator('button.telegram');
    await expect(retry).toHaveAccessibleDescription(new RegExp(hint));
    expect(await alert.evaluate(el => el.scrollWidth <= el.clientWidth)).toBe(true);
    await page.evaluate(data => { (window as any).Telegram.WebApp.initData = data; }, signedLaunch().replace('71009', '71008'));
    const invalid = page.waitForResponse(miniAppOrigin + '/api/auth/telegram');
    await retry.click();
    expect((await invalid).status()).toBe(401);
    await expect(alert).toContainText(hint);
    expect((await page.context().cookies(miniAppOrigin)).some(c => c.name === 'rw_user')).toBe(false);
    await page.evaluate(data => { (window as any).Telegram.WebApp.initData = data; }, signedLaunch());
    const success = page.waitForResponse(miniAppOrigin + '/api/auth/telegram');
    await retry.click();
    expect((await success).status()).toBe(200);
    await expect(page.locator('.app-shell.is-authenticated')).toBeVisible();
    await expect(alert).toHaveCount(0);
  });
}

test('Telegram Mini App preserves the account restriction and does not issue a session', async ({page}) => {
  await page.addInitScript(initData => {
    localStorage.setItem('rw_lang', 'en');
    (window as any).Telegram = {WebApp: {initData}};
  }, signedLaunch(0, 71010));
  const login = page.waitForResponse(miniAppOrigin + '/api/auth/telegram');
  await page.goto(miniAppOrigin + '/cabinet/');
  expect((await login).status()).toBe(403);
  await expect(page.locator('.auth-layout').getByRole('alert')).toHaveText('Access is restricted.');
  expect((await page.context().cookies(miniAppOrigin)).some(c => c.name === 'rw_user')).toBe(false);
});

for (const kind of ['csat', 'nps'] as const) {
  test(`keyboard retry of ${kind} preserves focus, score and comment`, async ({page}) => {
    const csat = kind === 'csat';
    const comment = 'Помогли с подключением';
    const payload = csat ? {ticket_id: 42, score: 5, comment} : {score: 0, comment};
    const submissions: unknown[] = [];
    let release!: () => void;
    const pending = new Promise<void>(resolve => { release = resolve; });
    await page.route('**/api/me/feedback', route => route.fulfill({json: submissions.length < 2
      ? {tickets: [{id: 42, subject: 'Помощь'}], nps: true}
      : {tickets: [], nps: false}}));
    await page.route('**/api/me/feedback/*', async route => {
      const request = route.request();
      submissions.push([request.method(), new URL(request.url()).pathname, request.postDataJSON()]);
      if (submissions.length === 1) {
        await pending;
        return route.fulfill({status: 503, json: {detail: 'Повторите попытку'}});
      }
      await route.fulfill({json: {ok: true}});
    });

    await signIn(page);
    await page.getByRole('navigation', {name: 'Разделы кабинета'}).getByRole('button', {name: 'Поддержка', exact: true}).click();
    await page.setViewportSize({width: 390, height: 844});
    const form = page.locator('.feedback-prompt');
    const rating = form.getByRole('button', {name: csat ? 'Оценка 5 из 5' : 'Оценка 0 из 10', exact: true});
    const draft = form.getByRole('textbox');
    await draft.fill(comment);
    await rating.press('Enter');
    try {
      await expect.poll(() => submissions.length).toBe(1);
      await expect(rating).toBeFocused();
      await expect(rating).toHaveAttribute('aria-disabled', 'true');
      await expect(form.getByRole('status')).toHaveText('Отправка…');
      await page.keyboard.press('Enter');
    } finally {
      release();
    }
    await expect(form.getByRole('alert')).toBeVisible();
    await expect(draft).toHaveValue(comment);
    await expect(rating).toBeFocused();
    expect(submissions).toHaveLength(1);
    await page.keyboard.press('Enter');
    await expect(rating).toHaveCount(0);
    await expect(form.getByRole('status')).toHaveText('Спасибо за оценку!');
    await expect(form.getByRole('status')).toBeFocused();
    expect(submissions).toEqual(Array(2).fill(['POST', '/api/me/feedback/' + kind, payload]));
  });
}

test('survey pagination keeps keyboard retry and focuses the first newly loaded title', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  const survey = (id: number, title: string) => ({
    id, title, description: '', phase: 'open', ends_at: '2030-01-01T00:00:00Z',
    response_count: 0, max_responses: 10, reward_amount: '0', currency: 'RUB',
    questions: [{text: 'Вопрос опроса', kind: 'text', options: []}],
  });
  let rejectPage!: () => void;
  const paused = new Promise<void>(resolve => { rejectPage = resolve; });
  let nextRequests = 0;
  await page.route('**/api/me/surveys?*', async route => {
    const after = new URL(route.request().url()).searchParams.get('after');
    if (after === '0') {
      await route.fulfill({json: {items: [survey(1, 'Первый опрос')], next_after: 7}});
    } else if (++nextRequests === 1) {
      await paused;
      await route.fulfill({status: 503, json: {detail: 'Не удалось загрузить раздел'}});
    } else {
      await route.fulfill({json: {items: [survey(8, 'Следующий опрос')], next_after: null}});
    }
  });
  await signIn(page);
  await page.evaluate(() => { location.hash = 'surveys'; });
  const more = page.getByRole('button', {name: 'Показать ещё', exact: true});
  await more.focus();
  await page.keyboard.press('Enter');
  try {
    await expect(more).toHaveAttribute('aria-disabled', 'true');
    await expect(more).toBeFocused();
    await page.keyboard.press('Enter');
    expect(nextRequests).toBe(1);
  } finally {
    rejectPage();
  }
  const retry = page.getByRole('button', {name: 'Повторить загрузку', exact: true});
  await expect(retry).toBeFocused();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('heading', {name: 'Следующий опрос'})).toBeFocused();
  await expect(page.getByRole('heading', {name: 'Первый опрос'})).toBeVisible();
  await page.keyboard.press('Tab');
  await expect(page.getByRole('textbox', {name: /Вопрос опроса/}).last()).toBeFocused();
  expect(nextRequests).toBe(2);
});
