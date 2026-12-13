import React from "react";
import {act} from "react";
import {createRoot} from "react-dom/client";
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {spyOn, restoreAllMocks} from "@vitest/spy";
import {DomLocalizer, LangProvider, setOverrides, translate, useLang} from "./i18n";
import {FeedbackPrompt} from "./feedback";
import {Connection} from "./connection";

afterEach(() => { setOverrides({}); restoreAllMocks(); localStorage.clear(); });

it("BACKLOG A4: the owner's text wins in every language, the rest keeps the cabinet's tables", () => {
  setOverrides({ru: {"Личный кабинет": "Кабинет корги"}, en: {"Тарифы": "Corgi plans"}});
  expect(translate("ru", "Личный кабинет")).to.equal("Кабинет корги");
  expect(translate("en", "Тарифы")).to.equal("Corgi plans");
  expect(translate("en", "Личный кабинет")).to.equal("Account");
  expect(translate("uk", "Личный кабинет")).to.equal("Особистий кабінет");
  expect(translate("ru", "Тарифы")).to.equal("Тарифы");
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
