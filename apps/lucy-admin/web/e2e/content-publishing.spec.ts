import {test,expect} from '@playwright/test';

test('editor publishes safely, preserves old text while editing and archives public content',async({page,context})=>{
 await page.addInitScript(()=>localStorage.setItem('rw_lang','ru'));
 await page.goto('/');await page.getByLabel('Email',{exact:true}).fill('browser@example.test');await page.getByLabel('Пароль',{exact:true}).fill('browser-only-password');await page.getByRole('button',{name:'Войти',exact:true}).click();
 await Promise.all([page.waitForResponse(r=>r.url().endsWith('/api/admin/pages')&&r.request().method()==='GET'),page.getByRole('button',{name:/Новости и страницы/}).click()]);
 await page.getByLabel('Slug',{exact:true}).fill('browser-terms');await page.getByRole('combobox',{name:'Тип страницы',exact:true}).click();await page.getByRole('option',{name:'Юридическая страница',exact:true}).click();await page.getByLabel('Заголовок',{exact:true}).fill('Browser terms');
 const hostile='<img src=x onerror="window.cmsInjected=1">';await page.getByLabel('Текст блока',{exact:true}).fill(hostile);
 await page.getByRole('button',{name:'Предпросмотр',exact:true}).click();await expect(page.getByLabel('Предпросмотр страницы')).toContainText(hostile);
 expect(await page.evaluate(()=>(window as any).cmsInjected)).toBeUndefined();await page.getByRole('button',{name:'Сохранить черновик',exact:true}).click();
 await expect(page.getByText(/Страница #\d+, версия 1/)).toBeVisible();await page.getByRole('button',{name:'Опубликовать',exact:true}).click();await expect(page.getByText(/Страница #\d+, версия 2/)).toBeVisible();
 const customer=await context.newPage();
 await customer.setViewportSize({width:390,height:844});
 await customer.goto('/cabinet/#pages');
 const article=customer.getByRole('link',{name:'Browser terms',exact:true});
 await expect(article).toHaveAttribute('href','#page/browser-terms');
 await article.click();
 await expect(customer).toHaveURL(/#page\/browser-terms$/);
 await expect(customer.getByRole('heading',{name:'Browser terms',exact:true})).toBeVisible();await expect(customer.getByText(hostile,{exact:true})).toBeVisible();expect(await customer.evaluate(()=>(window as any).cmsInjected)).toBeUndefined();
 await page.getByLabel('Заголовок',{exact:true}).fill('Edited terms');await page.getByRole('button',{name:'Сохранить черновик',exact:true}).click();await expect(page.getByText(/Страница #\d+, версия 3/)).toBeVisible();await customer.reload();await expect(customer.getByRole('heading',{name:'Browser terms',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Опубликовать',exact:true}).click();await expect(page.getByText(/Страница #\d+, версия 4/)).toBeVisible();await customer.reload();await expect(customer.getByRole('heading',{name:'Edited terms',exact:true})).toBeVisible();
 await page.getByRole('button',{name:'Снять с публикации',exact:true}).click();await expect(page.getByText(/Страница #\d+, версия 5/)).toBeVisible();await customer.reload();await expect(customer.getByRole('alert')).toBeVisible();await customer.close();
});

test('editor and Ukrainian cabinet agree on the published language', async ({page, context}) => {
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'ru'));
  await page.goto('/');
  await page.getByLabel('Email', {exact: true}).fill('browser@example.test');
  await page.getByLabel('Пароль', {exact: true}).fill('browser-only-password');
  await page.getByRole('button', {name: 'Войти', exact: true}).click();
  await page.getByRole('button', {name: /Новости и страницы/}).click();
  await page.getByLabel('Slug', {exact: true}).fill('browser-uk-news');
  const locale = page.getByRole('combobox', {name: 'Язык', exact: true});
  await locale.click();
  await page.getByRole('option', {name: 'Українська', exact: true}).click();
  await page.getByLabel('Заголовок', {exact: true}).fill('Новина українською');
  await page.getByLabel('Текст блока', {exact: true}).fill('Текст опублікованої новини.');
  await page.getByRole('button', {name: 'Сохранить черновик', exact: true}).click();
  await expect(page.getByText(/Страница #\d+, версия 1/)).toBeVisible();
  await page.getByRole('button', {name: 'Опубликовать', exact: true}).click();
  await expect(page.getByText(/Страница #\d+, версия 2/)).toBeVisible();

  const customer = await context.newPage();
  await customer.addInitScript(() => localStorage.setItem('rw_lang', 'uk'));
  await customer.goto('/cabinet/#pages');
  await expect(customer.getByRole('heading', {name: 'Новини та документи', exact: true})).toBeVisible();
  await customer.getByRole('link', {name: 'Новина українською', exact: true}).click();
  await expect(customer.getByRole('heading', {name: 'Новина українською', exact: true})).toBeVisible();
  await expect(customer.getByText('Текст опублікованої новини.', {exact: true})).toBeVisible();
  await customer.close();
});

test('news keeps the selected filter and keyboard focus when an older page arrives', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'en'));
  const first = (prefix: string) => Array.from({length: 50}, (_, index) => ({
    slug: `${prefix}-${index}`, title: `${prefix} publication ${index}`, summary: '',
  }));
  let releasePage!: () => void;
  const heldPage = new Promise<void>((resolve) => { releasePage = resolve; });
  const listApi = (url: URL) => url.pathname === '/api/public/pages';
  await page.route(listApi, async (route) => {
    const query = new URL(route.request().url()).searchParams;
    if (query.get('kind') === 'news') {
      await route.fulfill({json: query.has('offset')
        ? [{slug: 'current-extra', title: 'Another news publication', summary: ''}]
        : first('Current')});
    } else if (query.has('offset')) {
      await heldPage;
      await route.fulfill({json: [{slug: 'obsolete', title: 'Obsolete publication', summary: ''}]});
    } else {
      await route.fulfill({json: first('Initial')});
    }
  });
  await page.goto('/cabinet/#pages');
  const more = page.getByRole('button', {name: 'Load more', exact: true});
  const filter = page.getByRole('combobox', {name: 'Publication type', exact: true});
  await more.focus();
  await Promise.all([
    page.waitForRequest((request) => new URL(request.url()).searchParams.get('offset') === '50' && listApi(new URL(request.url()))),
    more.press('Enter'),
  ]);
  try {
    await expect(more).toBeDisabled();
    await filter.focus();
    await filter.press('ArrowDown');
    await expect(filter).toHaveValue('news');
    await expect(page.getByRole('heading', {name: 'Current publication 49', exact: true})).toBeVisible();
    await expect(filter).toBeFocused();
  } finally {
    const old = page.waitForResponse((response) => {
      const url = new URL(response.url());
      return listApi(url) && url.searchParams.get('offset') === '50' && !url.searchParams.has('kind');
    });
    releasePage();
    await old;
  }
  await more.focus();
  await more.press('Enter');
  await expect(page.getByRole('heading', {name: 'Another news publication', exact: true})).toBeVisible();
  await expect(page.getByRole('heading', {name: 'Obsolete publication', exact: true})).toHaveCount(0);
  await expect(filter).toHaveValue('news');
});

test('keyboard pagination keeps focus on a failed request and moves to new publications after retry', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.addInitScript(() => localStorage.setItem('rw_lang', 'uk'));
  const first = Array.from({length: 50}, (_, index) => ({
    slug: `initial-${index}`, title: `Публікація ${index}`, summary: '',
  }));
  let attempts = 0;
  let finishFailure!: () => void;
  const failure = new Promise<void>(resolve => { finishFailure = resolve; });
  await page.route(url => url.pathname === '/api/public/pages', async route => {
    const query = new URL(route.request().url()).searchParams;
    if (!query.has('offset')) {
      await route.fulfill({json: first});
      return;
    }
    const attempt = ++attempts;
    if (attempt === 1) {
      await failure;
      await route.fulfill({status: 503, json: {detail: 'Тимчасова помилка'}});
      return;
    }
    await route.fulfill({json: [
      {slug: 'first-new', title: 'Перша нова публікація', summary: ''},
      {slug: 'second-new', title: 'Друга нова публікація', summary: ''},
    ]});
  });

  await page.goto('/cabinet/#pages');
  const more = page.getByRole('button', {name: 'Показати ще', exact: true});
  await expect(more).toBeVisible();
  await more.focus();
  await page.keyboard.press('Enter');
  try {
    await expect(more).toBeDisabled();
    await expect(more).toBeFocused();
    await expect.poll(() => attempts).toBe(1);
    await page.keyboard.press('Enter');
    expect(attempts).toBe(1);
  } finally {
    finishFailure();
  }
  await expect(page.getByRole('alert').filter({hasText: 'Тимчасова помилка'})).toBeVisible();
  await expect(more).toBeEnabled();
  await expect(more).toBeFocused();
  await expect(page.getByRole('link', {name: 'Публікація 49', exact: true})).toBeVisible();
  await page.keyboard.press('Enter');
  await expect(page.getByRole('link', {name: 'Перша нова публікація'})).toBeFocused();
  await page.keyboard.press('Tab');
  await expect(page.getByRole('link', {name: 'Друга нова публікація'})).toBeFocused();
  await expect(more).toHaveCount(0);
  expect(attempts).toBe(2);
});

test('keyboard retry recovers an article and focuses its title in Ukrainian', async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.addInitScript(() => {
    localStorage.setItem('rw_lang', 'uk');
    localStorage.setItem('rw_cabinet_theme', 'light');
  });
  let attempts = 0;
  let finishRetry!: () => void;
  const pending = new Promise<void>(resolve => { finishRetry = resolve; });
  await page.route(url => url.pathname === '/api/public/pages/rules', async route => {
    if (++attempts === 1) {
      await route.fulfill({status: 503, json: {detail: 'Тимчасова помилка'}});
      return;
    }
    await pending;
    await route.fulfill({json: {slug: 'rules', title: 'Правила', summary: 'Правила магазину.', blocks: [], revision: 1}});
  });

  await page.goto('/cabinet/#page/rules');
  const retry = page.getByRole('button', {name: 'Повторити завантаження', exact: true});
  await expect(retry).toBeVisible();
  await retry.focus();
  await page.keyboard.press('Enter');
  try {
    await expect(retry).toBeDisabled();
    await expect(retry).toBeFocused();
    await expect(page.locator('html')).toHaveAttribute('data-theme', 'light');
    await expect(retry).toHaveCSS('outline-style', 'solid');
    await expect(retry).toHaveCSS('outline-color', 'rgb(2, 6, 23)');
    await expect(retry).toHaveCSS('opacity', '1');
    await expect(page.getByRole('status').filter({hasText: 'Завантаження…'})).toBeVisible();
    await expect.poll(() => attempts).toBe(2);
    await page.keyboard.press('Enter');
  } finally {
    finishRetry();
  }
  await expect(page.getByRole('heading', {name: 'Правила', level: 1})).toBeFocused();
  await expect(page.getByRole('alert').filter({hasText: 'Тимчасова помилка'})).toHaveCount(0);
  await expect(retry).toHaveCount(0);
  expect(attempts).toBe(2);
});
