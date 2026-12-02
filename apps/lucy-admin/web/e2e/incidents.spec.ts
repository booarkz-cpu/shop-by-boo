import {test, expect, type Locator, type Page} from "@playwright/test";
import {randomUUID} from "node:crypto";

const BASE = "/api/admin/v41/incidents";
const center = (page: Page, language = "ru") => page.getByRole("region", {name: language === "en" ? "Incident center" : "Центр инцидентов", exact: true});
const card = (page: Page, language = "ru") => center(page, language).getByRole("region", {name: language === "en" ? "Incident details" : "Карточка инцидента", exact: true});

async function finished(response: any, status = 200) {
  expect(response.status()).toBe(status);
  expect(await response.finished()).toBeNull();
  return response.json();
}

async function login(page: Page, language = "ru") {
  await page.addInitScript(lang => localStorage.setItem("rw_lang", lang), language);
  await page.goto("/#incidents");
  await authenticate(page, language);
}

async function authenticate(page: Page, language = "ru", waitForMetadata = true) {
  await page.getByLabel("Email", {exact: true}).fill("browser@example.test");
  await page.getByLabel(language === "en" ? "Password" : "Пароль", {exact: true}).fill("browser-only-password");
  const ready = waitForMetadata ? page.waitForResponse(response => new URL(response.url()).pathname === `${BASE}/metadata`) : null;
  await page.getByRole("button", {name: language === "en" ? "Sign in" : "Войти", exact: true}).click();
  if (ready) {
    await finished(await ready);
    await expect(center(page, language).getByRole("button", {name: language === "en" ? "Create incident" : "Создать инцидент", exact: true})).toBeEnabled();
  }
}

async function select(page: Page, region: Locator, label: string, option: string) {
  await region.getByRole("combobox", {name: label, exact: true}).click();
  await page.getByRole("option", {name: option, exact: true}).click();
}

async function mutation(page: Page, button: Locator, path: string, method: string, status = 200) {
  const response = page.waitForResponse(value => new URL(value.url()).pathname === path && value.request().method() === method);
  await button.click();
  return finished(await response, status);
}

async function createIncident(page: Page, title: string) {
  await center(page).getByRole("button", {name: "Создать инцидент", exact: true}).click();
  await card(page).getByLabel("Название инцидента", {exact: true}).fill(title);
  await card(page).getByLabel("Влияние на сервис", {exact: true}).fill("Private browser impact");
  await select(page, card(page), "Владелец инцидента", "browser@example.test");
  const result = await mutation(page, card(page).getByRole("button", {name: "Создать инцидент", exact: true}), BASE, "POST");
  await expect(card(page)).toHaveAttribute("data-incident-detail", String(result.incident.id));
  await expect(card(page).locator("[data-incident-version]")).toHaveText(String(result.incident.version));
  return result.incident;
}

async function getDetail(page: Page, id: number) {
  return page.evaluate(async path => {
    const response = await fetch(path);
    if (!response.ok) throw Error(`GET failed: ${response.status}`);
    return response.json();
  }, `${BASE}/${id}`);
}

// These routes are exercised below against the real browser fixture/API.
// covers: GET /api/admin/v41/incidents
// covers: GET /api/admin/v41/incidents/metadata
// covers: GET /api/admin/v41/incidents/{incident_id}
// covers: POST /api/admin/v41/incidents
// covers: POST /api/admin/v41/incidents/{incident_id}/notes
// covers: POST /api/admin/v41/incidents/{incident_id}/transition
// covers: PUT /api/admin/v41/incidents/{incident_id}/postmortem
// covers: POST /api/admin/v41/incidents/{incident_id}/links
// covers: POST /api/admin/v41/incidents/{incident_id}/links/{link_id}/remove
test("real incident lifecycle persists owner, impact, notes, typed links and a draft-to-documented postmortem", async ({page}, testInfo) => {
  test.setTimeout(60_000);
  await page.setViewportSize({width: 1440, height: 1000});
  await login(page);
  const initial = await createIncident(page, `Lifecycle ${randomUUID()}`);
  const id = initial.id;
  const timeline = center(page).getByRole("region", {name: "История инцидента", exact: true});
  const literalNote = '<img src=x onerror="window.incidentInjected=1"> Private investigation';
  await timeline.getByLabel("Внутренняя заметка", {exact: true}).fill(literalNote);
  await mutation(page, timeline.getByRole("button", {name: "Добавить заметку", exact: true}), `${BASE}/${id}/notes`, "POST");
  await expect(timeline.locator('[data-incident-event="note_added"]')).toContainText(literalNote);
  expect(await page.evaluate(() => (window as any).incidentInjected)).toBeUndefined();

  const sources = await page.evaluate(async incidentId => {
    const jobs = await (await fetch("/api/admin/jobs")).json();
    const audit = await (await fetch(`/api/admin/audit?action=incident.&target=${incidentId}`)).json();
    return {job: jobs.find((job: any) => job.job_key === "incident-browser-fixture").id, audit: audit[0].id};
  }, id);
  const links = center(page).getByRole("region", {name: "Связанные записи", exact: true});
  for (const [source, reference] of [["Операционное оповещение", "incident-browser-fixture"], ["Задание", String(sources.job)], ["Действие в аудите", String(sources.audit)]]) {
    await select(page, links, "Источник записи", source);
    await links.getByLabel("Идентификатор записи", {exact: true}).fill(reference);
    await mutation(page, links.getByRole("button", {name: "Связать запись", exact: true}), `${BASE}/${id}/links`, "POST");
    await expect(links.getByLabel("Идентификатор записи", {exact: true})).toHaveValue("");
  }
  await expect(links.locator("[data-incident-link]")).toHaveCount(3);
  await expect(links).toContainText("Browser incident alert");
  await expect(center(page)).not.toContainText("BROWSER-JOB-PAYLOAD-MUST-STAY-PRIVATE");
  await expect(center(page)).not.toContainText("BROWSER-ALERT-DETAIL-MUST-STAY-PRIVATE");
  const linked = await getDetail(page, id);
  const auditLink = linked.actions.find((item: any) => item.kind === "audit_action");
  const jobLink = linked.actions.find((item: any) => item.kind === "job");
  await expect(links.locator(`[data-incident-link="${jobLink.id}"]`)).toContainText("Сохранённое состояние: completed");
  await expect(links.locator(`[data-incident-link="${jobLink.id}"] time`)).toHaveAttribute("datetime", jobLink.created_at);
  await mutation(page, links.locator(`[data-incident-link="${auditLink.id}"]`).getByRole("button", {name: "Удалить связь", exact: true}),
    `${BASE}/${id}/links/${auditLink.id}/remove`, "POST");
  await expect(links.locator("[data-incident-link]")).toHaveCount(2);
  await expect(timeline.locator('[data-incident-event="link_removed"]')).toHaveCount(1);
  await links.getByLabel("Идентификатор записи", {exact: true}).fill(String(sources.audit));
  await mutation(page, links.getByRole("button", {name: "Связать запись", exact: true}), `${BASE}/${id}/links`, "POST");
  await expect(links.locator("[data-incident-link]")).toHaveCount(3);

  const transitions = center(page).getByRole("region", {name: "Доступные переходы", exact: true});
  for (const [label, phase] of [["Принять в работу", "acknowledged"], ["Начать расследование", "investigating"],
    ["Подтвердить снижение влияния", "mitigated"], ["Подтвердить устранение", "resolved"], ["Начать разбор", "postmortem"]]) {
    await transitions.getByLabel("Комментарий к переходу", {exact: true}).fill(`Confirmed ${phase}`);
    const result = await mutation(page, transitions.getByRole("button", {name: label, exact: true}), `${BASE}/${id}/transition`, "POST");
    expect(result.incident.phase).toBe(phase);
    await expect(card(page).locator("[data-incident-version]")).toHaveText(String(result.incident.version));
  }
  const report = center(page).getByRole("region", {name: "Разбор инцидента", exact: true});
  await expect(report).toContainText("Черновик разбора");
  await expect(report).toContainText("Разбор начат, но отчёт ещё не заполнен.");
  await report.getByLabel("Текст разбора", {exact: true}).fill("Private root cause. Follow-up: monitor the repaired path.");
  const documented = await mutation(page, report.getByRole("button", {name: "Сохранить разбор", exact: true}), `${BASE}/${id}/postmortem`, "PUT");
  expect(documented.incident.postmortem_state).toBe("documented");
  await expect(report).toContainText("Отчёт заполнен");

  const stored = await getDetail(page, id);
  expect(stored.status).toBe("resolved");
  expect(stored.owner.label).toBe("browser@example.test");
  expect(stored.impact).toBe("Private browser impact");
  expect(stored.linked_alerts).toHaveLength(1);
  expect(stored.actions).toHaveLength(2);
  expect(stored.timeline.filter((entry: any) => entry.kind === "phase_changed").reverse().map((entry: any) => entry.data.to))
    .toEqual(["acknowledged", "investigating", "mitigated", "resolved", "postmortem"]);
  await page.reload();
  await center(page).locator(`[data-incident-id="${id}"]`).click();
  await expect(report.getByLabel("Текст разбора", {exact: true})).toHaveValue(stored.postmortem);
  await expect(card(page).getByLabel("Влияние на сервис", {exact: true})).toHaveValue(stored.impact);
  await expect(links.locator("[data-incident-link]")).toHaveCount(3);
  await page.screenshot({path: testInfo.outputPath("incident-lifecycle-desktop.png"), fullPage: true});
});

// covers: PUT /api/admin/v41/incidents/{incident_id}
test("two real clients conflict without losing the draft, and header refresh retains only edited fields", async ({page, context}) => {
  await login(page);
  const initial = await createIncident(page, `Conflict ${randomUUID()}`);
  const id = initial.id;
  const submitted: any[] = [];
  page.on("request", request => {if (new URL(request.url()).pathname === `${BASE}/${id}` && request.method() === "PUT") submitted.push(request.postDataJSON());});
  await card(page).getByLabel("Влияние на сервис", {exact: true}).fill("Unsaved first-client impact");
  const other = await context.newPage();
  try {
    await other.goto("/#incidents");
    await center(other).locator(`[data-incident-id="${id}"]`).click();
    await select(other, card(other), "Уровень серьёзности", "Низкий");
    const updated = await mutation(other, card(other).getByRole("button", {name: "Сохранить карточку", exact: true}), `${BASE}/${id}`, "PUT");
    expect(updated.incident.severity).toBe("low");
    await mutation(page, card(page).getByRole("button", {name: "Сохранить карточку", exact: true}), `${BASE}/${id}`, "PUT", 409);
    await expect(center(page).getByRole("alert")).toContainText("Черновик сохранён");
    await expect(card(page).getByLabel("Влияние на сервис", {exact: true})).toHaveValue("Unsaved first-client impact");
    await expect(card(page).getByRole("button", {name: "Сохранить карточку", exact: true})).toBeDisabled();
    const read = page.waitForResponse(response => new URL(response.url()).pathname === `${BASE}/${id}` && response.request().method() === "GET");
    await page.getByRole("button", {name: "Обновить", exact: true}).click();
    await finished(await read);
    await expect(card(page).getByLabel("Влияние на сервис", {exact: true})).toHaveValue("Unsaved first-client impact");
    await expect(card(page).getByRole("combobox", {name: "Уровень серьёзности", exact: true})).toContainText("Низкий");
    const accepted = await mutation(page, card(page).getByRole("button", {name: "Сохранить карточку", exact: true}), `${BASE}/${id}`, "PUT");
    expect(accepted.incident.impact).toBe("Unsaved first-client impact");
    expect(accepted.incident.severity).toBe("low");
    expect(submitted).toHaveLength(2);
    expect(submitted[0].operation_key).not.toBe(submitted[1].operation_key);
    expect(submitted[1].expected_version).toBe(updated.incident.version);
    expect(submitted[1].expected_state_token).toBe(updated.incident.state_token);
    expect(submitted[1]).not.toHaveProperty("severity");
  } finally {await other.close();}
});

test("a lost response after a real commit retries the exact operation and appends the note once", async ({page}) => {
  await login(page);
  const initial = await createIncident(page, `Retry ${randomUUID()}`);
  const path = `${BASE}/${initial.id}/notes`;
  const sent: any[] = [];
  await page.route(`**${path}`, async route => {
    sent.push(route.request().postDataJSON());
    if (sent.length === 1) {
      const actual = await route.fetch();
      expect(actual.status()).toBe(200);
      await route.abort("failed");
    } else await route.continue();
  });
  const history = center(page).getByRole("region", {name: "История инцидента", exact: true});
  await history.getByLabel("Внутренняя заметка", {exact: true}).fill("Exactly one committed note");
  await history.getByRole("button", {name: "Добавить заметку", exact: true}).click();
  await expect(center(page).getByRole("alert")).toContainText("Не удалось подтвердить изменение");
  await expect(history.getByLabel("Внутренняя заметка", {exact: true})).toHaveValue("Exactly one committed note");
  await expect(card(page).locator("[data-incident-version]")).toHaveText(String(initial.version));
  // Another real command advances the record after the lost response. Replaying
  // the old command returns its saved snapshot; the UI must fetch current state.
  const committed = await getDetail(page, initial.id);
  const concurrent = await page.evaluate(async ({path, card}) => {
    const csrf = decodeURIComponent(document.cookie.split("; ").find(item => item.startsWith("rw_csrf="))?.split("=")[1] || "");
    const response = await fetch(path, {method: "PUT", headers: {"Content-Type": "application/json", "X-CSRF-Token": csrf},
      body: JSON.stringify({impact: "Updated after the lost response", expected_version: card.version,
        expected_state_token: card.state_token, operation_key: crypto.randomUUID()})});
    return {status: response.status, body: await response.json()};
  }, {path: `${BASE}/${initial.id}`, card: committed});
  expect(concurrent.status).toBe(200);
  const reread = page.waitForResponse(response => new URL(response.url()).pathname === `${BASE}/${initial.id}` && response.request().method() === "GET");
  await page.getByRole("button", {name: "Обновить", exact: true}).click();
  await finished(await reread);
  await expect(card(page).locator("[data-incident-version]")).toHaveText(String(concurrent.body.incident.version));
  await expect(history.getByLabel("Внутренняя заметка", {exact: true})).toHaveValue("Exactly one committed note");
  const result = await mutation(page, history.getByRole("button", {name: "Добавить заметку", exact: true}), path, "POST");
  expect(result.replayed).toBe(true);
  await expect(history.getByLabel("Внутренняя заметка", {exact: true})).toHaveValue("");
  expect(sent).toHaveLength(2);
  expect(sent[1]).toEqual(sent[0]);
  await expect(card(page).locator("[data-incident-version]")).toHaveText(String(concurrent.body.incident.version));
  await expect(card(page).getByLabel("Влияние на сервис", {exact: true})).toHaveValue("Updated after the lost response");
  const stored = await getDetail(page, initial.id);
  expect(stored.timeline.filter((entry: any) => entry.kind === "note_added" && entry.data.note === "Exactly one committed note")).toHaveLength(1);
  expect(stored.version).toBe(initial.version + 2);
});

test("an acknowledged replay consumes its note even when reading current state fails", async ({page}) => {
  await login(page);
  const initial = await createIncident(page, `Acknowledged replay ${randomUUID()}`);
  const path = `${BASE}/${initial.id}/notes`;
  const sent: any[] = [];
  let rejectNextDetail = false;
  await page.route(`**${BASE}/${initial.id}`, async route => {
    if (rejectNextDetail && route.request().method() === "GET") {
      rejectNextDetail = false;
      await route.fulfill({status: 503, json: {detail: "Current incident temporarily unavailable"}});
    } else await route.continue();
  });
  await page.route(`**${path}`, async route => {
    sent.push(route.request().postDataJSON());
    if (sent.length === 1) {
      const actual = await route.fetch();
      expect(actual.status()).toBe(200);
      await route.abort("failed");
    } else {
      rejectNextDetail = true;
      await route.continue();
    }
  });
  const history = center(page).getByRole("region", {name: "История инцидента", exact: true});
  const input = history.getByLabel("Внутренняя заметка", {exact: true});
  const submit = history.getByRole("button", {name: "Добавить заметку", exact: true});
  await input.fill("Acknowledged note must not repeat");
  await submit.click();
  await expect(center(page).getByRole("alert")).toContainText("Не удалось подтвердить изменение");
  const replay = await mutation(page, submit, path, "POST");
  expect(replay.replayed).toBe(true);
  await expect(center(page).getByRole("alert")).toContainText("Current incident temporarily unavailable");
  await expect(center(page).getByRole("status")).toContainText("Запрос уже выполнен");
  await expect(input).toHaveValue("");
  await expect(submit).toBeDisabled();
  // The old displayed revision is retained until a fresh GET succeeds; the
  // replay's historical snapshot must not be presented as the current card.
  await expect(card(page).locator("[data-incident-version]")).toHaveText(String(initial.version));
  const reread = page.waitForResponse(response => new URL(response.url()).pathname === `${BASE}/${initial.id}` && response.request().method() === "GET");
  await center(page).getByRole("button", {name: "Обновить состояние, сохранив черновик", exact: true}).click();
  await finished(await reread);
  await expect(card(page).locator("[data-incident-version]")).toHaveText(String(initial.version + 1));
  await expect(input).toHaveValue("");
  await expect(submit).toBeDisabled();
  expect(sent).toHaveLength(2);
  expect(sent[1]).toEqual(sent[0]);
  const stored = await getDetail(page, initial.id);
  expect(stored.timeline.filter((entry: any) => entry.kind === "note_added" && entry.data.note === "Acknowledged note must not repeat")).toHaveLength(1);
});

for (const status of [403, 422, 503, 401]) {
  test(`HTTP ${status} never reports a successful incident change`, async ({page}) => {
    await login(page);
    const initial = await createIncident(page, `HTTP ${status} ${randomUUID()}`);
    const path = `${BASE}/${initial.id}/notes`;
    await page.route(`**${path}`, route => route.fulfill({status, json: {detail: `Incident test HTTP ${status}`}}));
    const history = center(page).getByRole("region", {name: "История инцидента", exact: true});
    await history.getByLabel("Внутренняя заметка", {exact: true}).fill("Must remain a draft");
    await mutation(page, history.getByRole("button", {name: "Добавить заметку", exact: true}), path, "POST", status);
    if (status === 401) {
      await expect(page.getByRole("button", {name: "Войти", exact: true})).toBeVisible();
      await expect(center(page)).toHaveCount(0);
    } else {
      await expect(center(page).getByRole("alert")).toContainText(`Incident test HTTP ${status}`);
      await expect(history.getByLabel("Внутренняя заметка", {exact: true})).toHaveValue("Must remain a draft");
      await expect(center(page).getByRole("status")).toHaveCount(0);
      const stored = await getDetail(page, initial.id);
      expect(stored.version).toBe(initial.version);
      expect(stored.timeline.some((entry: any) => entry.data.note === "Must remain a draft")).toBe(false);
    }
  });
}

test("English incident forms fit 390px and preserve operator text that matches a translated label", async ({page}, testInfo) => {
  await page.setViewportSize({width: 390, height: 844});
  await login(page, "en");
  await center(page, "en").getByRole("button", {name: "Create incident", exact: true}).click();
  await select(page, card(page, "en"), "Incident category", "Service");
  await expect(card(page, "en")).toContainText("A service incident's title and message appear on the status page and are sent to subscribers.");
  await select(page, card(page, "en"), "Incident category", "Manual");
  // The global DOM localizer must not translate an operator's stored title/note.
  await card(page, "en").getByLabel("Incident title", {exact: true}).fill("Сервис");
  const result = await mutation(page, card(page, "en").getByRole("button", {name: "Create incident", exact: true}), BASE, "POST");
  await expect(card(page, "en").getByRole("heading")).toHaveText(`#${result.incident.id} · Сервис`);
  const history = center(page, "en").getByRole("region", {name: "Incident timeline", exact: true});
  await history.getByLabel("Internal note", {exact: true}).fill("Не назначен");
  await mutation(page, history.getByRole("button", {name: "Add note", exact: true}), `${BASE}/${result.incident.id}/notes`, "POST");
  const refreshed = page.waitForResponse(response => new URL(response.url()).pathname === `${BASE}/${result.incident.id}` && response.request().method() === "GET");
  await page.getByRole("button", {name: "Refresh", exact: true}).click();
  await finished(await refreshed);
  await expect(card(page, "en").getByRole("heading")).toHaveText(`#${result.incident.id} · Сервис`);
  await expect(history.locator('[data-incident-event="note_added"]')).toContainText("Не назначен");
  await expect(history.locator('[data-incident-event="note_added"]')).not.toContainText("Unassigned");
  const overflow = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
  expect(overflow).toBeLessThanOrEqual(1);
  await page.screenshot({path: testInfo.outputPath("incident-lifecycle-en-390.png"), fullPage: true});
});

function signal() {
  let resolve!: () => void;
  const promise = new Promise<void>(done => {resolve = done;});
  return {promise, resolve};
}

async function observeUnauthorizedBody(page: Page) {
  await page.addInitScript(() => {
    const original = Response.prototype.text;
    Response.prototype.text = async function (...args) {
      const body = await original.apply(this, args);
      if (this.status === 401 && this.url.includes("/api/admin/v41/incidents")) {
        // Mark the next task after the observed body has resolved: rawReq/req/
        // call rejection microtasks have then run. This is an event barrier,
        // not an arbitrary delay that could miss a late auth callback.
        setTimeout(() => {(window as any).__incident401Bodies = ((window as any).__incident401Bodies || 0) + 1;}, 0);
      }
      return body;
    };
  });
}

test("a delayed detail 401 cannot sign out a newly authenticated session", async ({page}) => {
  await observeUnauthorizedBody(page);
  await login(page);
  const initial = await createIncident(page, `Old session ${randomUUID()}`);
  const entered = signal(), release = signal();
  let held = false;
  await page.route(`**${BASE}/${initial.id}`, async route => {
    if (!held && route.request().method() === "GET") {
      held = true; entered.resolve();
      await release.promise;
      await route.fulfill({status: 401, json: {detail: "Old incident session expired"}});
    } else await route.continue();
  });
  try {
    await center(page).locator(`[data-incident-id="${initial.id}"]`).click();
    await entered.promise;
    await page.getByRole("button", {name: "Выйти", exact: true}).click();
    // Same document: the old fetch remains pending while a new real login gets
    // a new registered session. A full navigation would cancel the test race.
    await authenticate(page);
    release.resolve();
    await page.waitForFunction(() => (window as any).__incident401Bodies === 1);
    await expect(center(page)).toBeVisible();
    await expect(page.getByRole("button", {name: "Войти", exact: true})).toHaveCount(0);
    await createIncident(page, `New session ${randomUUID()}`);
  } finally {release.resolve();}
});

test("a superseded metadata 401 cannot sign out the current language view", async ({page}) => {
  await observeUnauthorizedBody(page);
  await page.addInitScript(() => localStorage.setItem("rw_lang", "ru"));
  const entered = signal(), release = signal();
  let held = false;
  await page.route(`**${BASE}/metadata`, async route => {
    if (!held) {
      held = true; entered.resolve();
      await release.promise;
      await route.fulfill({status: 401, json: {detail: "Superseded incident metadata expired"}});
    } else await route.continue();
  });
  try {
    await page.goto("/#incidents");
    await authenticate(page, "ru", false);
    await entered.promise;
    await expect(center(page)).toBeVisible();
    await page.getByRole("button", {name: "Выбрать язык", exact: true}).click();
    const translated = page.waitForResponse(response => new URL(response.url()).pathname === `${BASE}/metadata` && response.status() === 200);
    await page.getByRole("menuitemradio", {name: "English", exact: true}).click();
    await finished(await translated);
    await expect(center(page, "en").getByRole("button", {name: "Create incident", exact: true})).toBeEnabled();
    release.resolve();
    await page.waitForFunction(() => (window as any).__incident401Bodies === 1);
    await expect(center(page, "en").getByRole("alert")).toHaveCount(0);
    await expect(center(page, "en")).toBeVisible();
    await center(page, "en").getByRole("button", {name: "Create incident", exact: true}).click();
    await card(page, "en").getByLabel("Incident title", {exact: true}).fill(`Metadata generation ${randomUUID()}`);
    await mutation(page, card(page, "en").getByRole("button", {name: "Create incident", exact: true}), BASE, "POST");
    await expect(card(page, "en")).not.toHaveAttribute("data-incident-detail", "new");
  } finally {release.resolve();}
});
