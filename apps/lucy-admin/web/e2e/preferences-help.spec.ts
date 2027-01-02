import { expect, test, type Page } from "@playwright/test";
import { captureDocumentation } from "./documentation-capture";

async function login(page: Page) {
  await page.goto("/");
  await page.getByLabel("Email", { exact: true }).fill("browser@example.test");
  await page
    .getByLabel("Пароль", { exact: true })
    .fill("browser-only-password");
  await page.getByRole("button", { name: "Войти", exact: true }).click();
  await expect(page.locator(".sidebar")).toBeVisible();
}

test("theme and language menus support keyboard focus and persist preferences", async ({
  page,
}) => {
  await page.addInitScript(() => localStorage.setItem("rw_lang", "ru"));
  await login(page);
  const theme = page.getByRole("button", { name: "Сменить тему", exact: true });
  await theme.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("menu")).toBeVisible();
  await expect(
    page.getByRole("menuitemradio", { name: "Тёмная" }),
  ).toHaveAttribute("aria-checked", "true");
  await page.getByRole("menuitemradio", { name: "Светлая" }).click();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await expect(theme).toBeFocused();
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  await page.getByRole("button", { name: "Выбрать язык", exact: true }).click();
  await page
    .getByRole("menuitemradio", { name: "English", exact: true })
    .click();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(page.locator(".sidebar").getByRole("button", { name: /Home/ })).toBeVisible();
  const language = page.getByRole("button", {
    name: "Choose language",
    exact: true,
  });
  await language.click();
  await expect(
    page.getByRole("menuitemradio", { name: "English", exact: true }),
  ).toHaveAttribute("aria-checked", "true");
  await captureDocumentation(page, "admin/language-menu.png");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("menu")).toHaveCount(0);
  await expect(language).toBeFocused();
});

test("language selection applies when the browser denies saving it", async ({
  page,
}) => {
  const errors: string[] = [];
  page.on("pageerror", (error) => errors.push(error.message));
  await page.addInitScript(() => {
    localStorage.setItem("rw_lang", "ru");
    const savePreference = Storage.prototype.setItem;
    Storage.prototype.setItem = function (key, value) {
      if (key === "rw_lang") {
        throw new DOMException("Fixture preference cannot be stored", "SecurityError");
      }
      return savePreference.call(this, key, value);
    };
  });
  await login(page);
  const language = page.getByRole("button", { name: "Выбрать язык", exact: true });
  await language.focus();
  await language.press("Enter");
  await page.getByRole("menuitemradio", { name: "English", exact: true }).press("Enter");
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(page.getByRole("button", { name: "Choose language", exact: true })).toBeFocused();
  await expect(page.locator(".sidebar").getByRole("button", { name: /Home/ })).toBeVisible();
  expect(errors).toEqual([]);
});

test("server theme default applies to a browser without a saved preference", async ({
  page,
}) => {
  await page.addInitScript(() => {
    localStorage.setItem("rw_lang", "ru");
    localStorage.removeItem("rw_theme");
  });
  await page.route("**/api/public/branding", (route) =>
    route.fulfill({ json: { theme_default: "light" } }),
  );
  await login(page);
  await expect(page.locator("html")).toHaveAttribute("data-theme", "light");
  expect(await page.evaluate(() => localStorage.getItem("rw_theme"))).toBe(
    "light",
  );
});

test("field help opens with focus and touch, stays in viewport and follows language", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.addInitScript(() => localStorage.setItem("rw_lang", "ru"));
  await page.goto("/");
  const email = page.getByLabel("Email", { exact: true });
  await email.focus();
  await expect(page.getByRole("tooltip")).toBeVisible();
  await expect(page.getByRole("tooltip")).toContainText("email администратора");
  await captureDocumentation(page, "admin/login-field-help.png");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("tooltip")).toHaveCount(0);
  await page
    .getByRole("button", { name: "Подсказка: Email", exact: true })
    .click();
  await expect(page.getByRole("tooltip")).toBeVisible();
  const bounds = await page.getByRole("tooltip").boundingBox();
  expect(bounds).not.toBeNull();
  if (bounds) {
    expect(bounds.x).toBeGreaterThanOrEqual(0);
    expect(bounds.x + bounds.width).toBeLessThanOrEqual(390);
  }
  await page.keyboard.press("Escape");
  await page.getByRole("button", { name: "Выбрать язык", exact: true }).click();
  await page
    .getByRole("menuitemradio", { name: "English", exact: true })
    .click();
  await expect(email).toHaveAttribute(
    "aria-description",
    /administrator email/i,
  );
  await page.getByRole("button", { name: "Help: Email", exact: true }).click();
  await expect(page.getByRole("tooltip")).toContainText("administrator email");
  await expect(
    page.getByRole("heading", { name: "Sign in to the console" }),
  ).toBeVisible();
});

test("login validation and a rejected sign-in follow the selected language", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.addInitScript(() => localStorage.setItem("rw_lang", "ru"));

  let attempts = 0;
  let detail = "Invalid credentials";
  await page.route("**/api/admin/auth/login", async (route) => {
    attempts += 1;
    await route.fulfill({ status: detail === "Too many login attempts. Try again later." ? 429 : 401, json: { detail } });
  });
  await page.goto("/");
  const email = page.getByLabel("Email", { exact: true });
  const password = page.locator('input[autocomplete="current-password"]');
  await email.fill("not-an-email");
  await password.fill("browser-only-password");
  await password.press("Enter");
  await expect(email).toBeFocused();
  expect(await email.evaluate((input: HTMLInputElement) => input.validity.typeMismatch)).toBe(true);
  expect(attempts).toBe(0);

  await email.fill("browser@example.test");
  await password.press("Enter");
  const alert = page.locator(".auth-card").getByRole("alert");
  await expect(alert).toHaveText("Неверная почта или пароль.");
  await page.locator(".auth-card h2").click();
  await expect(page.getByRole("tooltip")).toHaveCount(0);
  await captureDocumentation(page, "admin/login-rejected-ru.png", page.locator(".auth-card"));
  await page.getByRole("button", { name: "Выбрать язык", exact: true }).click();
  await page.getByRole("menuitemradio", { name: "English", exact: true }).press("Enter");
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await expect(alert).toHaveText("Invalid credentials");
  await page.locator(".auth-card h2").click();
  await expect(page.getByRole("tooltip")).toHaveCount(0);
  await captureDocumentation(page, "admin/login-rejected-en.png", page.locator(".auth-card"));
  await expect(email).toHaveValue("browser@example.test");
  await expect(password).toHaveValue("browser-only-password");
  expect(attempts).toBe(1);
  await email.fill("not-an-email");
  await password.press("Enter");
  await expect(email).toBeFocused();
  expect(await email.evaluate((input: HTMLInputElement) => input.validity.typeMismatch)).toBe(true);
  expect(attempts).toBe(1);
  await email.fill("browser@example.test");

  detail = "MFA code required or invalid";
  await password.press("Enter");
  await expect(alert).toHaveText(detail);
  await page.getByRole("button", { name: "Choose language", exact: true }).click();
  await page.getByRole("menuitemradio", { name: "Русский", exact: true }).press("Enter");
  await expect(page.locator("html")).toHaveAttribute("lang", "ru");
  await expect(alert).toHaveText("Введите действительный код двухфакторной аутентификации.");

  detail = "Too many login attempts. Try again later.";
  await password.press("Enter");
  await expect(alert).toHaveText("Слишком много попыток входа. Повторите позже.");
  for (const width of [390, 1280]) {
    await page.setViewportSize({ width, height: 844 });
    expect(await alert.evaluate((element) => element.scrollWidth)).toBeLessThanOrEqual(
      await alert.evaluate((element) => element.clientWidth),
    );
  }
  expect(attempts).toBe(3);
});

test("Ukrainian login language persists and localizes the rejected sign-in", async ({page}) => {
  await page.setViewportSize({width: 390, height: 844});
  await page.addInitScript(() => {
    if (!localStorage.getItem("rw_lang")) localStorage.setItem("rw_lang", "ru");
  });
  await page.route("**/api/admin/auth/login", route =>
    route.fulfill({status: 401, json: {detail: "Invalid credentials"}}));
  await page.goto("/");
  await page.getByRole("button", {name: "Выбрать язык", exact: true}).press("Enter");
  await page.getByRole("menuitemradio", {name: "Українська (частково)"}).press("Enter");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("lang", "uk");
  await expect(page.getByRole("heading", {name: "Вхід до панелі"})).toBeVisible();
  const email = page.getByLabel("Електронна пошта", {exact: true});
  await expect(email).toHaveAttribute("aria-description", /робочу електронну пошту адміністратора/);
  await email.fill("browser@example.test");
  await page.getByLabel("Пароль", {exact: true}).fill("browser-only-password");
  const signIn = page.getByRole("button", {name: "Увійти", exact: true});
  await signIn.press("Enter");
  await expect(page.locator(".auth-card").getByRole("alert")).toHaveText("Неправильна адреса електронної пошти або пароль.");
  await expect(signIn).toBeEnabled();
  await page.getByRole("heading", {name: "Вхід до панелі"}).click();
  await expect(page.getByRole("tooltip")).toHaveCount(0);
  await captureDocumentation(page, "admin/login-rejected-uk.png", page.locator(".auth-card"));
  await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(1);
});

test("select supports keyboard choices, icons and disabled persisted identity", async ({
  page,
}) => {
  await page.addInitScript(() => localStorage.setItem("rw_lang", "ru"));
  await login(page);
  await page.locator(".sidebar").getByRole("button", { name: /Новости и страницы/ }).click();
  const kind = page.getByRole("combobox", {
    name: "Тип страницы",
    exact: true,
  });
  await expect(page.locator("select[data-native-select]").first()).toBeHidden();
  await kind.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("listbox")).toBeVisible();
  await expect(
    page
      .getByRole("option", { name: "Юридическая страница", exact: true })
      .locator("svg")
      .first(),
  ).toBeVisible();
  await expect(
    page.getByRole("option", { name: "Новость", exact: true }),
  ).toBeFocused();
  await page.keyboard.press("End");
  await expect(
    page.getByRole("option", { name: "Юридическая страница", exact: true }),
  ).toBeFocused();
  await page.keyboard.press("Enter");
  await expect(kind).toContainText("Юридическая страница");
  await page.getByLabel("Slug", { exact: true }).fill("keyboard-select-page");
  await page
    .getByLabel("Заголовок", { exact: true })
    .fill("Keyboard legal page");
  await page
    .getByLabel("Текст блока", { exact: true })
    .fill("Keyboard accessible draft");
  await page
    .getByRole("button", { name: "Сохранить черновик", exact: true })
    .click();
  await expect(kind).toBeDisabled();
  await expect(
    page.getByRole("combobox", { name: "Язык", exact: true }),
  ).toBeDisabled();
});
