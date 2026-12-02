import {test, expect, type Page} from "@playwright/test";
import {readFile} from "node:fs/promises";
import {serializeSpreadsheetCsv} from "../src/csvExport";

test("CSV quotes generated codes and prefixes a leading minus without changing the input", () => {
  const codes = Object.freeze(["-1-22222222", "LUSI-ABCD2345", "ПОДАРОК-7"]);
  const csv = serializeSpreadsheetCsv([["code"], ...codes.map(code => [code])]);
  expect(csv).toBe('"code"\r\n"\t-1-22222222"\r\n"LUSI-ABCD2345"\r\n"ПОДАРОК-7"\r\n');
  expect(codes).toEqual(["-1-22222222", "LUSI-ABCD2345", "ПОДАРОК-7"]);
});

for (const value of ["=1+1", "+1+1", "-1-22222222", "@SUM(A1:A2)", "  =1+1", "\u0001=1+1", "\u0085=1+1", "\ufeff=1+1",
  "＝1+1", "＋1", "－1", "＠SUM(A1:A2)", "\ttext", "\rtext", "\ntext", "\0text"]) {
  test(`CSV prefixes formula-like text before quoting: ${JSON.stringify(value)}`, () => {
    expect(serializeSpreadsheetCsv([[value]])).toBe(`"\t${value}"\r\n`);
  });
}

test("CSV quotes delimiters, quotes, embedded line breaks and empty text without mutating cells", () => {
  const rows = Object.freeze([
    Object.freeze(["code", "note"]),
    Object.freeze(["ABC,DEF", 'Сказал "Гав"']),
    Object.freeze(["line\nbreak", ""]),
  ]);
  expect(serializeSpreadsheetCsv(rows)).toBe('"code","note"\r\n"ABC,DEF","Сказал ""Гав"""\r\n"line\nbreak",""\r\n');
  expect(rows).toEqual([["code", "note"], ["ABC,DEF", 'Сказал "Гав"'], ["line\nbreak", ""]]);
});

test("CSV ordinary codes stay literal and Blob keeps UTF-8 bytes", async () => {
  const csv = serializeSpreadsheetCsv([["code"], ["BF-ABC234"], ["LUSI_123"], ["Корги Люси 🐶"]]);
  const expected = '"code"\r\n"BF-ABC234"\r\n"LUSI_123"\r\n"Корги Люси 🐶"\r\n';
  const blob = new Blob([csv], {type: "text/csv"});
  expect(await blob.text()).toBe(expected);
  expect(new Uint8Array(await blob.arrayBuffer())).toEqual(new TextEncoder().encode(expected));
});

const marketingUrl = "**/api/admin/marketing";
const generationUrl = "**/api/admin/promo-codes/generate";

function marketingData(codes: string[]) {
  return {promotions: [], advertisements: [], broadcasts: [], promo_codes: codes.map((code, index) => ({
    id: index + 1, code, kind: "percent", value: 20, used_count: 0, usage_limit: 1,
  }))};
}

function signal() {
  let resolve!: () => void;
  const promise = new Promise<void>(done => { resolve = done; });
  return {promise, resolve};
}

async function openGenerator(page: Page) {
  await page.addInitScript(() => localStorage.setItem("rw_lang", "ru"));
  await page.goto("/#marketing");
  await page.getByLabel("Email", {exact: true}).fill("browser@example.test");
  await page.getByLabel("Пароль", {exact: true}).fill("browser-only-password");
  const initialLoad = page.waitForResponse(marketingUrl);
  await page.getByRole("button", {name: "Войти", exact: true}).click();
  const response = await initialLoad;
  expect(response.ok()).toBe(true);
  expect(await response.finished()).toBeNull();
  const heading = page.getByRole("heading", {name: "Генератор промокодов", exact: true});
  await expect(heading).toBeVisible();
  return heading.locator("..");
}

test("browser downloads only the current generation after its marketing table refresh", async ({page}) => {
  const batches = [["-1-AAAA2345"], ["-1-22222222", "-1-BBBB3456"]];
  const requests: {prefix: string; count: number}[] = [];
  const persisted: string[] = [];
  let prefixExports = 0;
  await page.route(marketingUrl, route => route.fulfill({json: marketingData(persisted)}));
  await page.route(generationUrl, async route => {
    requests.push(route.request().postDataJSON());
    const codes = batches[requests.length - 1];
    persisted.push(...codes);
    await route.fulfill({json: {count: codes.length, codes}});
  });
  await page.route("**/api/admin/promo-codes/export.csv**", async route => {
    prefixExports += 1;
    await route.fulfill({contentType: "text/csv", body: "code\n-1-AAAA2345\n-1-22222222\n-1-BBBB3456"});
  });
  const generator = await openGenerator(page);
  await generator.getByLabel("Префикс", {exact: true}).fill("-1");
  for (const codes of batches) {
    await generator.getByLabel("Количество", {exact: true}).fill(String(codes.length));
    const refreshed = page.waitForResponse(marketingUrl);
    await generator.getByRole("button", {name: "Сгенерировать", exact: true}).click();
    const response = await refreshed;
    expect(response.ok()).toBe(true);
    expect(await response.finished()).toBeNull();
    for (const code of persisted) await expect(page.getByRole("cell", {name: code, exact: true})).toBeVisible();
    await expect(generator.locator("textarea")).toHaveValue(codes.join("\n"));
  }
  const downloadPromise = page.waitForEvent("download");
  await generator.getByRole("button", {name: "Скачать CSV", exact: true}).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toBe("promo--1.csv");
  const file = await download.path();
  expect(file).not.toBeNull();
  expect(await readFile(file!, "utf8")).toBe('"code"\r\n"\t-1-22222222"\r\n"\t-1-BBBB3456"\r\n');
  expect(requests.map(({prefix, count}) => ({prefix, count}))).toEqual([{prefix: "-1", count: 1}, {prefix: "-1", count: 2}]);
  expect(prefixExports).toBe(0);
  await expect(generator.locator("textarea")).toHaveValue(batches[1].join("\n"));
});

for (const status of [503, 401]) {
  test(`marketing refresh ${status} preserves the existing error/auth contract`, async ({page}) => {
    let reads = 0;
    await page.route(marketingUrl, route => ++reads === 1
      ? route.fulfill({json: marketingData([])})
      : route.fulfill({status, json: {detail: "Fixture marketing refresh failed"}}));
    await page.route(generationUrl, route => route.fulfill({json: {count: 1, codes: ["-1-22222222"]}}));
    const generator = await openGenerator(page);
    const refreshed = page.waitForResponse(marketingUrl);
    await generator.getByRole("button", {name: "Сгенерировать", exact: true}).click();
    const response = await refreshed;
    expect(response.status()).toBe(status);
    expect(await response.finished()).toBeNull();
    if (status === 401) {
      await expect(page.getByRole("button", {name: "Войти", exact: true})).toBeVisible();
    } else {
      await expect(page.locator('.alert[role="alert"]')).toContainText("Fixture marketing refresh failed");
      await expect(generator.locator("textarea")).toHaveValue("-1-22222222");
      await expect(generator.getByRole("button", {name: "Скачать CSV", exact: true})).toBeVisible();
    }
  });
}

test("late generation does not cancel a manual marketing load or leave its skeleton mounted", async ({page}) => {
  const generationEntered = signal();
  const releaseGeneration = signal();
  const manualEntered = signal();
  const releaseManual = signal();
  let reads = 0;
  await page.route(marketingUrl, async route => {
    reads += 1;
    if (reads === 2) { manualEntered.resolve(); await releaseManual.promise; }
    await route.fulfill({json: marketingData(reads === 1 ? [] : ["MANUAL-2345"])});
  });
  await page.route(generationUrl, async route => {
    generationEntered.resolve();
    await releaseGeneration.promise;
    await route.fulfill({json: {count: 1, codes: ["-1-22222222"]}});
  });
  try {
    const generator = await openGenerator(page);
    const generated = page.waitForResponse(generationUrl);
    await generator.getByRole("button", {name: "Сгенерировать", exact: true}).click();
    await generationEntered.promise;
    const manual = page.waitForResponse(marketingUrl);
    await page.getByRole("button", {name: "Обновить", exact: true}).click();
    await manualEntered.promise;
    await expect(generator).toHaveCount(0);
    releaseGeneration.resolve();
    expect(await (await generated).finished()).toBeNull();
    // The toast is set after the real generation callback reaches reload.
    await expect(page.locator('.alert[role="alert"]')).toContainText("Создано кодов: 1");
    releaseManual.resolve();
    expect(await (await manual).finished()).toBeNull();
    await expect(generator).toBeVisible();
    await expect(page.getByRole("cell", {name: "MANUAL-2345", exact: true})).toBeVisible();
    await expect(page.getByRole("button", {name: "Обновить", exact: true})).not.toHaveClass(/is-spinning/);
    expect(reads).toBe(2);
  } finally {
    releaseGeneration.resolve();
    releaseManual.resolve();
  }
});
