import {expect, test} from "@playwright/test";

// covers: POST /api/admin/v41/incidents, GET /api/admin/v41/incidents/{incident_id}, PATCH /api/admin/v41/incidents/{incident_id}
test("the incident card keeps the operator's record, all six stages and conflicting edits", async ({page}) => {
  await page.addInitScript(() => localStorage.setItem("rw_lang", "ru"));
  await page.goto("/");
  await page.getByLabel("Email", {exact: true}).fill("browser@example.test");
  await page.getByLabel("Пароль", {exact: true}).fill("browser-only-password");
  await page.getByRole("button", {name: "Войти", exact: true}).click();
  await page.locator(".sidebar").getByRole("button", {name: /Инциденты/}).click();
  await page.getByRole("button", {name: "Создать инцидент"}).click();
  const category = page.getByLabel("Категория", {exact: true});
  await category.fill("service");
  await expect(page.getByText(/будут видны на публичной странице статуса/)).toBeVisible();
  await category.fill("manual");
  await expect(page.getByText(/будут видны на публичной странице статуса/)).toHaveCount(0);
  const title = "Задержка выдачи подписки";
  await page.getByLabel("Название инцидента", {exact: true}).fill(title);
  await page.getByLabel("Ответственный", {exact: true}).fill("ops@example.test");
  await page.getByLabel("Влияние на работу сервиса", {exact: true}).fill("Подписка выдаётся с задержкой.");
  const created = page.waitForResponse(response =>
    response.url().endsWith("/api/admin/v41/incidents") && response.request().method() === "POST");
  await page.getByRole("button", {name: "Зарегистрировать инцидент"}).click();
  const response = await created;
  expect(response.ok()).toBeTruthy();
  const {id} = await response.json();
  await expect(page.getByRole("heading", {name: `#${id} · ${title}`})).toBeVisible();
  const stage = page.getByRole("combobox", {name: "Этап инцидента"});
  await expect(stage).toHaveText(/Обнаружен/);
  const updatedOutside = await page.evaluate(async id => {
    const path = `/api/admin/v41/incidents/${id}`;
    const {revision} = await (await fetch(path)).json();
    const csrf = decodeURIComponent(document.cookie.split("; ").find(value => value.startsWith("rw_csrf="))!.slice(8));
    return (await fetch(path, {method: "PATCH", headers: {"Content-Type": "application/json", "X-CSRF-Token": csrf},
      body: JSON.stringify({expected_revision: revision, owner: "дежурный"})})).status;
  }, id);
  expect(updatedOutside).toBe(200);
  await page.getByLabel("Выполненное действие", {exact: true}).fill("Черновик действия");
  await page.getByRole("button", {name: "Сохранить изменения"}).click();
  await expect(page.locator("form").getByRole("alert")).toBeVisible();
  const back = page.getByRole("button", {name: "К списку инцидентов"});
  await expect(back).toBeEnabled();
  await expect(page.getByLabel("Выполненное действие", {exact: true})).toHaveValue("Черновик действия");
  await page.getByRole("button", {name: "Загрузить актуальную карточку"}).click();
  await expect(page.getByLabel("Ответственный", {exact: true})).toHaveValue("дежурный");
  await expect(page.getByRole("listitem").filter({hasText: "Изменённые поля · Ответственный"})).toBeVisible();
  let backDisabledDuringFinalSave = false;
  for (const next of ["Принят в работу", "Расследуется", "Последствия смягчены", "Устранён", "Разбор завершён"]) {
    await stage.click();
    await page.getByRole("option", {name: next, exact: true}).click();
    const note = "Действие — " + next;
    await page.getByLabel("Выполненное действие", {exact: true}).fill(note);
    if (next === "Разбор завершён") {
      await page.getByLabel("Разбор инцидента", {exact: true}).fill("Добавили проверку задержки.");
      await page.route(`**/api/admin/v41/incidents/${id}`, async route => {
        if (route.request().method() === "PATCH") backDisabledDuringFinalSave = await back.isDisabled();
        await route.continue();
      }, {times: 1});
    }
    const saved = page.waitForResponse(response =>
      new URL(response.url()).pathname === `/api/admin/v41/incidents/${id}` && response.request().method() === "PATCH");
    await page.getByRole("button", {name: "Сохранить изменения"}).click();
    const response = await saved;
    expect(response.status()).toBe(200);
    const record = await response.json();
    expect(record.timeline.at(-1)).toMatchObject({action: note});
    await expect(page.getByRole("listitem").getByText(note, {exact: true})).toBeVisible();
  }
  expect(backDisabledDuringFinalSave).toBe(true);
  await expect(back).toBeEnabled();
  await back.click();
  await page.getByRole("button", {name: `#${id} · ${title}`}).click();
  await expect(page.getByLabel("Разбор инцидента", {exact: true})).toHaveValue("Добавили проверку задержки.");
  await expect(page.getByRole("listitem").filter({hasText: "Действие —"})).toHaveCount(5);
  await page.getByLabel("Выполненное действие", {exact: true}).fill("Открыть");
  await page.getByRole("button", {name: "Сохранить изменения"}).click();
  const action = page.getByRole("listitem").getByText("Открыть", {exact: true});
  await expect(action).toBeVisible();
  await page.getByRole("button", {name: "Выбрать язык", exact: true}).click();
  await page.getByRole("menuitemradio", {name: "English", exact: true}).click();
  await expect(page.getByRole("heading", {name: "Incident timeline"})).toBeVisible();
  await expect(page.getByRole("listitem").filter({hasText: "Changed fields · Incident owner"})).toBeVisible();
  await expect(action).toBeVisible();
});
