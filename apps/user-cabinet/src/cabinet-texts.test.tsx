import React from "react";
import {act} from "react";
import {createRoot} from "react-dom/client";
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {spyOn, restoreAllMocks} from "@vitest/spy";
import {cleanup, fireEvent, render, screen, waitFor} from "@testing-library/react";
import {AccountMerge} from "./account-merge";
import {DomLocalizer, EN, UK, LangProvider, setOverrides, translate, useLang} from "./i18n";
import {FeedbackPrompt} from "./feedback";
import {Connection} from "./connection";
import {CartPriceReview, topUpAndBuy} from "./insights";

afterEach(() => { cleanup(); setOverrides({}); restoreAllMocks(); localStorage.clear(); window.sessionStorage.clear(); });

it("BACKLOG A4: the owner's text wins in every language, the rest keeps the cabinet's tables", () => {
  setOverrides({ru: {"Личный кабинет": "Кабинет корги"}, en: {"Тарифы": "Corgi plans"}});
  expect(translate("ru", "Личный кабинет")).to.equal("Кабинет корги");
  expect(translate("en", "Тарифы")).to.equal("Corgi plans");
  expect(translate("en", "Личный кабинет")).to.equal("Account");
  expect(translate("uk", "Личный кабинет")).to.equal("Особистий кабінет");
  expect(translate("ru", "Тарифы")).to.equal("Тарифы");
});

it("ships a complete cabinet dictionary in both languages", () => {
  expect(Object.keys(EN).filter(key => !UK[key]?.trim())).to.deep.equal([]);
  expect(Object.keys(UK).filter(key => !EN[key]?.trim())).to.deep.equal([]);
});

it("shows the Ukrainian transfer steps and keeps the shop's custom wording", () => {
  localStorage.setItem("rw_lang", "uk");
  setOverrides({uk: {"Показать план переноса": "Переглянути зміни"}});
  render(<LangProvider><DomLocalizer>
    <AccountMerge request={async () => ({})} onMerged={async () => {}} />
  </DomLocalizer></LangProvider>);
  screen.getByRole("heading", {name: "Об’єднання облікових записів"});
  screen.getByText("1. Створити код у вихідному обліковому записі");
  screen.getByRole("heading", {name: "2. Перевірити код в основному обліковому записі"});
  screen.getByRole("button", {name: "Переглянути зміни"});
  expect(translate("uk", "Открыть переписку")).to.equal("Відкрити листування");
  expect(translate("uk", "Мои подарки")).to.equal("Мої подарунки");
});

it("loads the owner's texts once and shows them on the page; without them the page is unchanged", async () => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  localStorage.setItem("rw_lang", "ru");
  const fetchMock = spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({ru: {"Личный кабинет": "Кабинет корги"}}), {status: 200}));
  const host = document.createElement("div");
  document.body.appendChild(host);
  const root = createRoot(host);
  await act(async () => {
    root.render(<LangProvider textsUrl="/api/public/cabinet-texts"><DomLocalizer><h1>Личный кабинет</h1><p>Тарифы</p></DomLocalizer></LangProvider>);
  });
  await act(async () => { await Promise.resolve(); await Promise.resolve(); });
  expect(fetchMock.mock.calls).to.deep.include(["/api/public/cabinet-texts"]);
  expect(host.querySelector("h1")?.textContent).to.equal("Кабинет корги");
  expect(host.querySelector("p")?.textContent).to.equal("Тарифы");
  await act(async () => { root.unmount(); });

  // The texts endpoint fails: the cabinet keeps its own texts.
  setOverrides({});
  fetchMock.mockRejectedValue(new Error("offline"));
  const second = createRoot(host);
  await act(async () => {
    second.render(<LangProvider textsUrl="/api/public/cabinet-texts"><DomLocalizer><h1>Личный кабинет</h1></DomLocalizer></LangProvider>);
  });
  expect(host.querySelector("h1")?.textContent).to.equal("Личный кабинет");
  await act(async () => { second.unmount(); });
});

it("updates the connection steps and subscription QR description when the language changes", async () => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  localStorage.setItem("rw_lang", "en");
  const host = document.createElement("div");
  const root = createRoot(host);
  function Guide() {
    const {lang, setLang} = useLang();
    return <DomLocalizer>
      <button id="switch-locale" onClick={() => setLang(lang === "en" ? "uk" : "ru")}>Switch</button>
      <Connection subUrl="https://example.test/subscription" api="" copied={false} onCopy={() => {}}
        platform="ios" platformKeys={["ios"]} labels={{ios: "iOS"}} onPlatform={() => {}}
        guideText="Установите совместимый VPN-клиент из App Store, импортируйте ссылку подписки и подключитесь."
        goPlans={() => {}} />
    </DomLocalizer>;
  }
  try {
    await act(async () => { root.render(<LangProvider><Guide /></LangProvider>); });
    for (const [steps, first, qr, fallback] of [
      ["Connection steps", "Install the app", "Your subscription QR code", "Install a compatible"],
      ["Кроки підключення", "Установіть застосунок", "QR-код вашої підписки", "Встановіть сумісний"],
      ["Шаги подключения", "Установите приложение", "QR-код вашей подписки", "Установите совместимый"],
    ]) {
      expect(host.querySelector("ol")?.getAttribute("aria-label")).to.equal(steps);
      expect(host.querySelector("li strong")?.textContent).to.equal(first);
      expect(host.querySelector("img")?.alt).to.equal(qr);
      expect(host.querySelector(".platform-guide")?.textContent).to.include(fallback);
      if (steps !== "Шаги подключения") {
        await act(async () => { host.querySelector<HTMLButtonElement>("#switch-locale")!.click(); });
      }
    }
  } finally {
    await act(async () => { root.unmount(); });
  }
});

it("localizes asynchronously loaded support ratings, their accessible names and receipt", async () => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  const host = document.createElement("div");
  const root = createRoot(host);
  let submitted: unknown;
  const request = async (_path: string, options?: RequestInit) => {
    if (options?.method === "POST") submitted = JSON.parse(String(options.body));
    return submitted ? {tickets: [], nps: false} : {tickets: [{id: 42, subject: "My ticket"}], nps: true};
  };
  function Survey() {
    const {setLang} = useLang();
    return <DomLocalizer><button id="uk" onClick={() => setLang("uk")}>UK</button>
      <FeedbackPrompt request={request}/></DomLocalizer>;
  }
  localStorage.setItem("rw_lang", "en");
  try {
    await act(async () => { root.render(<LangProvider><Survey /></LangProvider>); });
    expect(host.querySelector("h3")?.textContent).to.equal("Rate the reply to ticket #42");
    expect(host.querySelectorAll('[aria-label="Rating 5 out of 5"]')).to.have.length(1);
    expect(host.querySelector("label")?.textContent).to.equal("Comment (optional)");
    await act(async () => { host.querySelector<HTMLButtonElement>("#uk")!.click(); });
    expect(host.querySelector("h3")?.textContent).to.equal("Оцініть відповідь на звернення №42");
    expect(host.textContent).to.include("Чи порекомендуєте ви нас другу?");
    await act(async () => { host.querySelector<HTMLButtonElement>('[aria-label="Оцінка 0 з 10"]')!.click(); });
    expect(submitted).to.deep.equal({score: 0, comment: ""});
    expect(host.querySelector('[role="status"]')?.textContent).to.equal("Дякуємо за оцінку!");
  } finally { await act(async () => { root.unmount(); }); }
});

for (const [locale, rating, pending, failure, confirmation] of [
  ["ru", "Оценка 5 из 5", "Отправка…", "Не получилось сохранить оценку", "Спасибо за оценку!"],
  ["en", "Rating 5 out of 5", "Submitting…", "Could not save your rating", "Thank you for your rating!"],
  ["uk", "Оцінка 5 з 5", "Надсилання…", "Не вдалося зберегти оцінку", "Дякуємо за оцінку!"],
] as const) {
  it("keeps the failed rating focused and preserves its comment in " + locale, async () => {
    localStorage.setItem("rw_lang", locale);
    let rejectFirst!: (error: Error) => void;
    const first = new Promise<never>((_, reject) => { rejectFirst = reject; });
    const posts: unknown[] = [];
    let posted = false;
    const request = async (_path: string, options?: RequestInit) => {
      if (options?.method === "POST") {
        posts.push(JSON.parse(String(options.body)));
        if (posts.length === 1) return first;
        posted = true;
        return {};
      }
      return {tickets: posted ? [] : [{id: 42, subject: "Example"}], nps: false};
    };
    render(<LangProvider><FeedbackPrompt request={request}/></LangProvider>);
    const button = await screen.findByRole("button", {name: rating}) as HTMLButtonElement;
    const comment = screen.getByRole("textbox") as HTMLTextAreaElement;
    fireEvent.change(comment, {target: {value: "Keep my comment"}});
    button.focus();
    fireEvent.click(button);
    try {
      expect(button.disabled).to.equal(false);
      expect(button.getAttribute("aria-disabled")).to.equal("true");
      expect(document.activeElement).to.equal(button);
      expect(screen.getByRole("status").textContent).to.equal(pending);
      fireEvent.click(button);
      expect(posts).to.have.length(1);
    } finally { rejectFirst(Error("")); }
    expect((await screen.findByRole("alert")).textContent).to.equal(failure);
    expect(document.activeElement).to.equal(button);
    expect(comment.value).to.equal("Keep my comment");
    fireEvent.click(button);
    const status = await screen.findByText(confirmation);
    await waitFor(() => expect(document.activeElement).to.equal(status));
    expect(posts).to.deep.equal(Array(2).fill({ticket_id: 42, score: 5, comment: "Keep my comment"}));
  });
}

it("announces checkout promo errors in the selected cabinet language", async () => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  localStorage.setItem("rw_lang", "en");
  const host = document.createElement("div");
  const root = createRoot(host);
  const errors = [
    "Срок действия промокода истёк",
    "Лимит промокода для этого клиента исчерпан",
    "Сумма заказа ниже минимальной для этого промокода",
  ];
  function CheckoutErrors() {
    const {lang, setLang} = useLang();
    return <DomLocalizer>
      <button onClick={() => setLang(lang === "en" ? "uk" : "ru")}>Switch</button>
      {errors.map(error => <div key={error} role="alert">{error}</div>)}
    </DomLocalizer>;
  }
  const visibleErrors = () => Array.from(host.querySelectorAll('[role="alert"]'), alert => alert.textContent);
  try {
    await act(async () => { root.render(<LangProvider><CheckoutErrors /></LangProvider>); });
    expect(visibleErrors()).to.deep.equal([
      "This promo code has expired.",
      "This account has reached the promo code usage limit.",
      "The order total is below the minimum for this promo code.",
    ]);
    await act(async () => { host.querySelector("button")!.click(); });
    expect(visibleErrors()).to.deep.equal([
      "Строк дії промокоду минув.",
      "Цей обліковий запис вичерпав ліміт використання промокоду.",
      "Сума замовлення менша за мінімальну для цього промокоду.",
    ]);
    await act(async () => { host.querySelector("button")!.click(); });
    expect(visibleErrors()).to.deep.equal(errors);
  } finally { await act(async () => { root.unmount(); }); }
});

it("refreshes a stale cart price and confirms the displayed amount only once", async () => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  localStorage.setItem("rw_lang", "en");
  const host = document.createElement("div");
  const root = createRoot(host);
  const review = {revision: "2030-01-01T10:00:00", amount: "125.00", currency: "RUB"};
  const posted: unknown[] = [];
  let purchased = 0;
  let amount = review.amount;
  const request = async (path: string, opts?: RequestInit) => {
    if (path === "/api/me/cart") return {cart: {amount: "100.00", price_review: {...review, amount}}};
    expect(path).to.equal("/api/me/cart/confirm-price");
    expect(opts?.method).to.equal("POST");
    posted.push(JSON.parse(String(opts?.body)));
    if (posted.length === 1) {
      amount = "150.00";
      throw Object.assign(new Error("Цена покупки изменилась. Подтвердите её заново."), {status: 409});
    }
    return {ok: true};
  };
  try {
    await act(async () => {
      root.render(<LangProvider><CartPriceReview accountId={1} request={request} balance="180.00" onPurchased={() => { purchased += 1; }}/></LangProvider>);
    });
    expect(host.querySelector("h3")?.textContent).to.equal("Saved cart");
    expect(Array.from(host.querySelectorAll("dd"), item => item.textContent)).to.deep.equal(["100.00 RUB", "125.00 RUB"]);
    await act(async () => { host.querySelector("button")!.click(); });
    expect(host.querySelector('[role="alert"]')?.textContent).to.equal("The purchase price changed. Confirm it again.");
    expect(Array.from(host.querySelectorAll("dd"), item => item.textContent)).to.deep.equal(["100.00 RUB", "150.00 RUB"]);
    await act(async () => {
      const button = host.querySelector("button")!;
      button.click();
      button.click();
    });
    expect(posted).to.deep.equal([
      {revision: review.revision, amount: "125.00", account_id: 1},
      {revision: review.revision, amount: "150.00", account_id: 1},
    ]);
    expect(purchased).to.equal(1);
    expect(host.querySelector("button")).to.be.null;
    expect(host.querySelector('[role="status"]')?.textContent).to.equal(translate("en", "Оплачено с баланса"));
  } finally { await act(async () => { root.unmount(); }); }
});

it("retries the same payment confirmation after a lost response and a cleared cart", async () => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  localStorage.setItem("rw_lang", "uk");
  const host = document.createElement("div");
  const root = createRoot(host);
  const review = {revision: "2030-01-01T10:00:00.123456", amount: "125.00", currency: "RUB"};
  const posted: unknown[] = [];
  let purchased = 0;
  const request = async (path: string, opts?: RequestInit) => {
    if (path === "/api/me/cart") return {cart: posted.length ? null : {amount: "100.00", price_review: review}};
    expect(path).to.equal("/api/me/cart/confirm-price");
    expect(opts?.method).to.equal("POST");
    posted.push(JSON.parse(String(opts?.body)));
    if (posted.length === 1) throw new TypeError("Failed to fetch");
    return {ok: true, payment_id: 42, status: "paid"};
  };
  const onPurchased = () => { purchased += 1; };
  try {
    await act(async () => {
      root.render(<LangProvider><CartPriceReview accountId={1} request={request} balance="180.00" onPurchased={onPurchased}/></LangProvider>);
    });
    await act(async () => { host.querySelector("button")!.click(); });
    await act(async () => {
      root.render(<LangProvider><CartPriceReview accountId={1} request={request} balance="55.00" onPurchased={onPurchased}/></LangProvider>);
    });
    expect(host.querySelector('[role="alert"]')?.textContent).to.equal("Не вдалося отримати результат оплати.");
    expect(host.querySelector("button")?.textContent).to.equal("Повторити підтвердження оплати");
    expect(purchased).to.equal(0);
    await act(async () => { host.querySelector("button")!.click(); });
    expect(posted).to.deep.equal([
      {revision: review.revision, amount: "125.00", account_id: 1},
      {revision: review.revision, amount: "125.00", account_id: 1},
    ]);
    expect(purchased).to.equal(1);
    expect(host.querySelector("button")).to.be.null;
    expect(host.querySelector('[role="status"]')?.textContent).to.equal("Сплачено з балансу");
  } finally { await act(async () => { root.unmount(); }); }
});

it("restores a cart receipt with a read-only request after remount and scopes it to the account", async () => {
  (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
  localStorage.setItem("rw_lang", "en");
  const host = document.createElement("div");
  const root = createRoot(host);
  const confirmation = {revision: "2030-01-01T10:00:00", amount: "125.00"};
  const calls: string[] = [];
  let releaseReceipt!: (value: unknown) => void;
  const stalled = new Promise(resolve => { releaseReceipt = resolve; });
  let checks = 0;
  let visibleAccount: number;
  const request = async (path: string, opts?: RequestInit) => {
    calls.push(opts?.method ?? "GET");
    if (path === "/api/me/cart") {
      return {cart: visibleAccount === 1 && checks
        ? {amount: "100.00", price_review: {...confirmation, currency: "RUB"}} : null};
    }
    const url = new URL(path, "https://shop.example.test");
    expect(url.pathname).to.equal("/api/me/cart/receipt");
    expect(Object.fromEntries(url.searchParams)).to.deep.equal({...confirmation, account_id: "1"});
    if (++checks === 1) return stalled;
    return {receipt: {ok: true, payment_id: 42, status: "paid"}};
  };
  const show = async (accountId: number) => {
    visibleAccount = accountId;
    await act(async () => {
      root.render(<LangProvider><CartPriceReview key={accountId} accountId={accountId} request={request}
        balance="55.00" onPurchased={() => { throw new Error("Unexpected payment submission"); }}/></LangProvider>);
    });
  };
  const key = "corgi_cart_confirmation:1";
  window.sessionStorage.setItem(key, JSON.stringify(confirmation));
  try {
    await show(1);
    expect(host.querySelector('[role="status"]')?.textContent).to.equal("Checking payment status…");
    expect(host.querySelector("button")?.disabled).to.equal(true);
    await show(2);
    await act(async () => { releaseReceipt({receipt: {ok: true, payment_id: 42}}); });
    expect(host.textContent).to.equal("");
    expect(window.sessionStorage.getItem(key)).to.exist;
    expect(checks).to.equal(1);

    await show(1);
    expect(host.querySelector('[role="status"]')?.textContent).to.equal("Paid from balance");
    expect(window.sessionStorage.getItem(key)).to.be.null;
    expect(host.querySelector("button")).to.be.null;
    expect(checks).to.equal(2);
    expect(calls.every(method => method === "GET")).to.equal(true);
  } finally { await act(async () => { root.unmount(); }); }
});

it("does not start a zero-amount top-up for a saved cart awaiting review", async () => {
  const request = async () => ({bought: false, topup: "0.00"});
  const topup = async () => { throw new Error("Unexpected top-up"); };
  expect(await topUpAndBuy(request, {plan_id: 1}, topup)).to.equal("Корзина сохранена. Проверьте сумму перед оплатой.");
});

for (const [state, expected] of [
  ["completed", "VPN access has been granted."],
  ["queued", "VPN access is pending."],
  ["unexpected", "VPN access status is not available yet."],
] as const) {
  it("reports " + state + " VPN provisioning independently of a paid receipt", async () => {
    (globalThis as any).IS_REACT_ACT_ENVIRONMENT = true;
    localStorage.setItem("rw_lang", "en");
    const rootElement = document.createElement("div");
    const root = createRoot(rootElement);
    const review = {revision: "2030-01-01T10:00:00", amount: "125.00", currency: "RUB"};
    const request = async (path: string) => path === "/api/me/cart"
      ? {cart: {amount: "100.00", price_review: review}}
      : {ok: true, status: "paid", fulfillment_status: state, payment_id: -1};
    try {
      await act(async () => {
        root.render(<LangProvider><CartPriceReview accountId={1} request={request} balance="180.00"
          onPurchased={() => {}} onOpenPayment={() => { throw new Error("Invalid payment ID"); }}/></LangProvider>);
      });
      await act(async () => { rootElement.querySelector("button")!.click(); });
      expect(rootElement.querySelector('[role="status"]')?.textContent).to.equal("Paid from balance");
      expect(rootElement.textContent).to.contain(expected);
      expect(rootElement.querySelector("button")).to.be.null;
    } finally { await act(async () => { root.unmount(); }); }
  });
}
