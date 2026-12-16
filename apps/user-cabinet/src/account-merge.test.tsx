import React from "react";
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn, restoreAllMocks} from "@vitest/spy";
import {cleanup, fireEvent, render, screen, waitFor} from "@testing-library/react";
import {DomLocalizer, LangProvider, useLang} from "./i18n";
import {AccountMerge} from "./account-merge";

afterEach(() => {
  cleanup();
  localStorage.clear();
  restoreAllMocks();
});

const preview = {
  allowed: true,
  source: {created_at: "2026-01-01", wallet_balance: "25.00", referral_balance: "5.00", subscriptions: 1, payments: 2, passkeys: 1, login_methods: 2},
  target: {created_at: "2025-01-01", wallet_balance: "100.00", referral_balance: "10.00", subscriptions: 2, payments: 3, passkeys: 0, login_methods: 1},
  result: {wallet_balance: "125.00", referral_balance: "15.00", subscriptions: 3, payments: 5, passkeys: 1},
  conflicts: [],
  effects: ["Все сессии будут отозваны"],
};

it("creates a code only after source reauthentication and never previews implicitly", async () => {
  const request = fn(async (path: string, _options?: RequestInit) => {
    if (path.endsWith("authorization")) return {code: "a".repeat(48), expires_at: "2026-10-13T12:00:00Z"};
    throw Error("unexpected request");
  });
  render(<AccountMerge request={request} onMerged={async () => undefined} />);
  fireEvent.change(screen.getByLabelText(/Текущий пароль исходного аккаунта/), {target: {value: "source-password"}});
  fireEvent.click(screen.getByRole("button", {name: "Создать одноразовый код"}));
  await screen.findByDisplayValue("a".repeat(48));
  expect(screen.getByText(/Код действует до/).textContent).to.include(new Date("2026-10-13T12:00:00Z").toLocaleTimeString("ru"));
  expect(request.mock.calls).to.have.lengthOf(1);
  expect(request.mock.calls[0][0]).to.equal("/api/me/account-merge/authorization");
  expect(JSON.parse(String(request.mock.calls[0][1]!.body))).to.deep.equal({password: "source-password"});
  expect(screen.queryByText("Исходный аккаунт")).to.be.null;
});

it("shows blocking conflicts without rendering the irreversible submit", async () => {
  const request = fn(async (_path: string, _options?: RequestInit) => ({...preview, allowed: false, conflicts: [{code: "trial_history", message: "Оба аккаунта использовали пробный период"}]}));
  render(<AccountMerge request={request} onMerged={async () => undefined} />);
  fireEvent.change(screen.getByLabelText(/Код исходного аккаунта/), {target: {value: "b".repeat(48)}});
  fireEvent.click(screen.getByRole("button", {name: "Показать план переноса"}));
  await screen.findByText("Оба аккаунта использовали пробный период");
  expect(screen.queryByRole("button", {name: "Объединить аккаунты"})).to.be.null;
});

it("keeps the confirmation key after an uncertain response and reloads after success", async () => {
  let confirmationAttempt = 0;
  const reload = fn(async () => undefined);
  const request = fn(async (path: string, _options?: RequestInit) => {
    if (path.endsWith("preview")) return preview;
    if (path.endsWith("confirm")) {
      confirmationAttempt += 1;
      if (confirmationAttempt === 1) throw Error("Ответ потерян");
      return {subscriptions_transferred: 1, payments_transferred: 2};
    }
    throw Error("unexpected request");
  });
  render(<AccountMerge request={request} onMerged={reload} />);
  fireEvent.change(screen.getByLabelText(/Код исходного аккаунта/), {target: {value: "c".repeat(48)}});
  fireEvent.click(screen.getByRole("button", {name: "Показать план переноса"}));
  await screen.findByText("Основной аккаунт");
  fireEvent.change(screen.getByLabelText(/Текущий пароль основного аккаунта/), {target: {value: "target-password"}});
  fireEvent.click(screen.getByLabelText("Я проверил план и подтверждаю необратимый перенос данных в текущий аккаунт."));
  fireEvent.click(screen.getByRole("button", {name: "Объединить аккаунты"}));
  await screen.findByText("Ответ потерян");
  await waitFor(() => expect((screen.getByRole("button", {name: "Объединить аккаунты"}) as HTMLButtonElement).disabled).to.equal(false));
  fireEvent.click(screen.getByRole("button", {name: "Объединить аккаунты"}));
  await screen.findByText("Аккаунты объединены. Перенесено подписок: 1, платежей: 2.");
  const calls = request.mock.calls.filter(([path]) => path.endsWith("confirm"));
  expect(calls).to.have.lengthOf(2);
  expect((calls[0][1]!.headers as Record<string, string>)["Idempotency-Key"]).to.equal((calls[1][1]!.headers as Record<string, string>)["Idempotency-Key"]);
  expect(reload.mock.calls).to.have.lengthOf(1);
});

it("localizes asynchronous transfer details, conflicts and receipts without losing entered data", async () => {
  localStorage.setItem("rw_lang", "uk");
  const conflict = "Оба аккаунта уже использовали пробный период";
  const effect = "Операцию нельзя автоматически отменить после подтверждения";
  let blocked = true;
  const request = async (path: string) => {
    if (path.endsWith("authorization")) return {code: "x".repeat(48), expires_at: "2026-10-13T12:00:00Z"};
    if (path.endsWith("preview")) return {...preview, allowed: !blocked, effects: [effect],
      conflicts: blocked ? [{code: "trial_history", message: conflict}] : []};
    if (path.endsWith("confirm")) return {subscriptions_transferred: 1, payments_transferred: 2};
    throw Error("unexpected request");
  };
  function Form() {
    const {setLang} = useLang();
    return <><button onClick={() => setLang("en")}>English</button>
      <button onClick={() => setLang("uk")}>Українська</button>
      <AccountMerge request={request} onMerged={async () => undefined}/></>;
  }
  render(<LangProvider><DomLocalizer><Form/></DomLocalizer></LangProvider>);
  fireEvent.click(screen.getByText("Створити одноразовий код"));
  await screen.findByText(/Одноразовий код створено/);
  expect(screen.getByText(/Код дійсний до/).textContent).to.include(new Date("2026-10-13T12:00:00Z").toLocaleTimeString("uk"));
  const code = "x".repeat(48);
  fireEvent.change(screen.getByLabelText(/Код вихідного облікового запису/), {target: {value: code}});
  fireEvent.click(screen.getByRole("button", {name: "Показати план перенесення"}));
  await screen.findByText("Обидва облікові записи вже використали пробний період");
  screen.getByText("Після підтвердження операцію не можна скасувати автоматично");
  screen.getByText(/Після перенесення: 125.00.*15.00.*3.*5/);
  expect(screen.queryByRole("checkbox")).to.be.null;
  fireEvent.click(screen.getByText("English"));
  screen.getByText("Both accounts have already used the trial period");
  expect((screen.getByLabelText(/Source-account code/) as HTMLInputElement).value).to.equal(code);
  blocked = false;
  fireEvent.click(screen.getByRole("button", {name: "Show transfer plan"}));
  fireEvent.click(await screen.findByRole("checkbox", {name: /irreversible transfer/}));
  fireEvent.click(screen.getByRole("button", {name: "Merge accounts"}));
  await screen.findByText("Accounts merged. Subscriptions transferred: 1. Payments transferred: 2.");
  fireEvent.click(screen.getByText("Українська"));
  screen.getByText("Облікові записи об’єднано. Перенесено підписок: 1. Платежів: 2.");
});

it("discards a delayed plan when the source code changes during preview", async () => {
  let resolvePlan!: (result: typeof preview) => void;
  const pending = new Promise<typeof preview>((resolve) => {resolvePlan = resolve;});
  const request = fn(async (path: string) => {
    if (!path.endsWith("preview")) throw Error("unexpected request");
    return pending;
  });
  render(<AccountMerge request={request} onMerged={async () => undefined} />);
  const input = screen.getByLabelText(/Код исходного аккаунта/);
  const inspect = screen.getByRole("button", {name: "Показать план переноса"});
  fireEvent.change(input, {target: {value: "a".repeat(48)}});
  fireEvent.click(inspect);
  fireEvent.change(input, {target: {value: "b".repeat(48)}});
  resolvePlan(preview);
  await waitFor(() => expect((inspect as HTMLButtonElement).disabled).to.equal(false));
  expect(screen.queryByText("Исходный аккаунт")).to.be.null;
  expect(screen.queryByRole("checkbox")).to.be.null;
  fireEvent.click(inspect);
  await screen.findByText("Основной аккаунт");
  expect(request.mock.calls).to.have.lengthOf(2);
});

it("clears the previous password and acknowledgement when replacing a reviewed code", async () => {
  render(<AccountMerge request={async () => preview} onMerged={async () => undefined} />);
  const input = screen.getByLabelText(/Код исходного аккаунта/);
  const inspect = screen.getByRole("button", {name: "Показать план переноса"});
  fireEvent.change(input, {target: {value: "a".repeat(48)}});
  fireEvent.click(inspect);
  const password = await screen.findByLabelText(/Текущий пароль основного аккаунта/);
  fireEvent.change(password, {target: {value: "example-password"}});
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.change(input, {target: {value: "b".repeat(48)}});
  fireEvent.click(inspect);
  const next = await screen.findByLabelText(/Текущий пароль основного аккаунта/);
  expect((next as HTMLInputElement).value).to.equal("");
  expect((screen.getByRole("checkbox") as HTMLInputElement).checked).to.equal(false);
});

it("keeps the successful receipt and retries only the refresh when loading the account fails", async () => {
  const request = fn(async (path: string) => {
    if (path.endsWith("preview")) return preview;
    if (path.endsWith("confirm")) return {subscriptions_transferred: 1, payments_transferred: 0};
    throw Error("unexpected request");
  });
  let attempts = 0;
  const reload = async () => {
    if (++attempts === 1) throw Error("offline");
  };
  render(<AccountMerge request={request} onMerged={reload} />);
  fireEvent.change(screen.getByLabelText(/Код исходного аккаунта/), {target: {value: "d".repeat(48)}});
  fireEvent.click(screen.getByRole("button", {name: "Показать план переноса"}));
  fireEvent.click(await screen.findByRole("checkbox"));
  fireEvent.click(screen.getByRole("button", {name: "Объединить аккаунты"}));
  const result = "Аккаунты объединены. Перенесено подписок: 1, платежей: 0.";
  await screen.findByText(result);
  expect(screen.getByRole("alert").textContent).to.include("Не удалось загрузить кабинет");
  expect(screen.queryByRole("checkbox")).to.be.null;
  fireEvent.click(screen.getByRole("button", {name: "Обновить данные"}));
  await waitFor(() => expect(screen.queryByRole("alert")).to.be.null);
  screen.getByText(result);
  expect(attempts).to.equal(2);
  expect(request.mock.calls.map(([path]) => path)).to.deep.equal([
    "/api/me/account-merge/preview", "/api/me/account-merge/confirm",
  ]);
});
