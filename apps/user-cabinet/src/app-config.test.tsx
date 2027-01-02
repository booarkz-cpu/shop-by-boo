import React from "react";
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn, spyOn, restoreAllMocks} from "@vitest/spy";
import {cleanup, fireEvent, render, screen, waitFor} from "@testing-library/react";
import {AppConfigProvider, MOCK_CONFIG, applyTheme, useAppConfig, withDefaults, type AppConfig} from "./app-config";
import {ConfigNotice, ConsentGate, InfoSection, PromoCards, ReferralTerms, SectionBanner, ServerCatalog, SupportButtons, WalletTopup, countdown, flagEmoji, groupServers, referralLink} from "./miniapp-sections";

afterEach(() => { cleanup(); restoreAllMocks(); localStorage.clear(); });

const cfg = (patch: Partial<AppConfig> = {}) => withDefaults({...MOCK_CONFIG, version: "test", offline: false, ...patch});
const wrap = (ui: React.ReactNode, config = cfg()) => render(<AppConfigProvider initialConfig={config}>{ui}</AppConfigProvider>);

it("mock config covers every screen the Mini App renders", () => {
  for (const key of ["theme", "texts", "navigation", "banners", "promos", "plans", "servers", "wallet", "referral", "support", "info", "consent"]) expect(MOCK_CONFIG).to.have.property(key);
  expect(MOCK_CONFIG.navigation.map((n) => n.kind)).to.include("info");
  expect(MOCK_CONFIG.banners.overview).to.equal("/assets/banners/home.jpg");
  expect(MOCK_CONFIG.texts.wallet_title).to.equal("Пополнение баланса");
});

it("falls back to the bundled mock and offers a retry when the API is unreachable", async () => {
  const fetchMock = spyOn(globalThis, "fetch").mockRejectedValueOnce(new TypeError("Failed to fetch"))
    .mockResolvedValueOnce(new Response(JSON.stringify({...MOCK_CONFIG, version: "live", offline: false, texts: {greeting: "Хей, {name}!"}}), {status: 200}));
  function Probe() { const {config, status} = useAppConfig(); return <p data-testid="probe">{status}:{config.version}:{config.texts.greeting}:{config.texts.wallet_title}</p>; }
  render(<AppConfigProvider><ConfigNotice /><Probe /></AppConfigProvider>);
  await screen.findByText(/Нет связи с сервером/);
  expect(screen.getByTestId("probe").textContent).to.equal("offline:mock:Привет, {name}!:Пополнение баланса");
  fireEvent.click(screen.getByRole("button", {name: "Повторить"}));
  await waitFor(() => expect(screen.getByTestId("probe").textContent).to.equal("ready:live:Хей, {name}!:Пополнение баланса"));
  expect(fetchMock.mock.calls[1][0]).to.equal("/api/app-config");
  expect(JSON.parse(localStorage.getItem("rw_app_config_v1")!).version).to.equal("live");
});

it("sends Telegram initData so the server can greet the user", async () => {
  (window as any).Telegram = {WebApp: {initData: "user=%7B%7D&hash=abc"}};
  const fetchMock = spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({...MOCK_CONFIG, version: "x"}), {status: 200}));
  render(<AppConfigProvider><span /></AppConfigProvider>);
  await waitFor(() => expect(fetchMock.mock.calls).not.to.be.empty);
  expect((fetchMock.mock.calls[0][1]!.headers as any)["X-Telegram-Init-Data"]).to.equal("user=%7B%7D&hash=abc");
  delete (window as any).Telegram;
});

it("maps config colours onto the design tokens with a readable text colour", () => {
  const root = document.createElement("html");
  applyTheme({"--cfg-accent": "#39ff88", "--cfg-bg": "#010203", "--cfg-radius": "20px"}, root);
  expect(root.style.getPropertyValue("--primary-rgb")).to.equal("57 255 136");
  expect(root.style.getPropertyValue("--configured-primary-ink")).to.equal("#39ff88");
  expect(root.style.getPropertyValue("--primary-ink")).to.equal("");
  expect(root.style.getPropertyValue("--on-primary")).to.equal("#04120a");
  expect(root.style.getPropertyValue("--cfg-bg")).to.equal("#010203");
  expect(root.style.getPropertyValue("--bg")).to.equal("");
  expect(root.style.getPropertyValue("--radius")).to.equal("20px");
  const light = document.createElement("html"); light.dataset.theme = "light";
  applyTheme({"--cfg-accent": "#1d4ed8", "--cfg-bg": "#000000"}, light);
  expect(light.style.getPropertyValue("--on-primary")).to.equal("#ffffff");
  expect(light.style.getPropertyValue("--bg")).to.equal("");
});

it("shows the section banner and falls back to the bundled image", () => {
  wrap(<SectionBanner kind="wallet" title="Кошелёк" />, cfg({banners: {wallet: "/media/bot-banner-topup-x.jpg"}}));
  const img = screen.getByRole("img", {name: "Кошелёк"}) as HTMLImageElement;
  expect(img.getAttribute("src")).to.equal("/media/bot-banner-topup-x.jpg");
  fireEvent.error(img);
  expect(screen.getByRole("img", {name: "Кошелёк"}).getAttribute("src")).to.equal("/assets/banners/topup.jpg");
});

it("renders promo cards with a live countdown and hides expired ones", () => {
  const go = fn();
  const soon = new Date(Date.now() + 3_725_000).toISOString();
  wrap(<PromoCards go={go} />, cfg({promos: [
    {id: "a", title: "Скидка", text: "Только сегодня", discount: "-30%", ends_at: soon, button_text: "Выбрать", link: "#plans"},
    {id: "b", title: "Прошла", text: "", discount: "", ends_at: "2020-01-01T00:00:00Z", button_text: "", link: ""}]}));
  expect(screen.getByText("-30%")).to.be.ok;
  expect(screen.getByText(/01:02:0\d/)).to.be.ok;
  expect(screen.queryByText("Прошла")).to.be.null;
  fireEvent.click(screen.getByRole("button", {name: "Выбрать"}));
  expect(go.mock.calls).to.deep.include(["plans"]);
});

it("uses the language of the Mini App configuration for offer durations", () => {
  const now = Date.parse("2026-12-31T12:00:00Z");
  spyOn(Date, "now").mockReturnValue(now);
  const promos = [{id: "long", title: "Test offer", text: "", discount: "",
    ends_at: new Date(now + (2 * 86400 + 5 * 3600 + 7 * 60) * 1000).toISOString(), button_text: "", link: ""}];
  for (const [lang, label, duration] of [
    ["en", "Ends in", "2 days 5 hr 7 min"],
    ["uk", "До кінця акції", "2 дн. 5 год 7 хв"],
    ["ru", "До конца акции", "2 дн. 5 ч 7 мин"],
  ] as const) {
    const config = cfg({lang, promos, texts: {promo_ends_in: label}});
    const view = wrap(<PromoCards go={fn()}/>, config);
    const timer = screen.getByText(duration);
    expect(timer.parentElement?.textContent?.replace(/\s+/gu, " ")).to.equal(`${label}: ${duration}`);
    view.unmount();
  }
  expect(countdown("invalid", now)).to.equal("");
  expect(countdown(new Date(now).toISOString(), now)).to.equal("");
});

it("groups servers by configured categories with flags", () => {
  const groups = groupServers([{name: "Frankfurt", country: "DE"}, {name: "msk-white-1", country: "RU"}, {name: "Tokyo", country: "JP"}],
    [{id: "eu", title: "Европа", icon: "globe", countries: ["DE"], match: []}, {id: "white", title: "Белые списки", icon: "shield", countries: [], match: ["white"]}]);
  expect(groups.map((g) => [g.id, g.nodes.length])).to.deep.equal([["eu", 1], ["white", 1], ["other", 1]]);
  expect(flagEmoji("de")).to.equal("🇩🇪");
  expect(flagEmoji("??")).to.equal("🌐");
  wrap(<ServerCatalog servers={{ok: true, online: 1, total: 1, nodes: [{name: "Frankfurt", country: "DE", status: "online", users_online: 4}]}} />,
    cfg({servers: {categories: [{id: "eu", title: "Европа", icon: "globe", countries: ["DE"], match: []}], show_load: true}}));
  expect(screen.getByText("Европа")).to.be.ok;
  expect(screen.getByText("DE · 4 онлайн")).to.be.ok;
});

it("localizes the default server groups, counts and statuses without changing configured names", () => {
  const servers = {nodes: [
    {name: "Fixture maintained", country: "DE", status: "online", users_online: 0},
    {name: "Fixture offline", country: "NL", status: "offline"},
    {name: "Fixture unknown", status: "unknown"},
  ], online: 1, total: 3};
  for (const [lang, other, all, summary, count, online, offline, unknown] of [
    ["en", "Other servers", "All servers", "Online 1 of 3", "DE · 0 online", "Online", "Offline", "Unknown"],
    ["uk", "Інші сервери", "Усі сервери", "Онлайн 1 з 3", "DE · 0 онлайн", "Онлайн", "Офлайн", "Невідомо"],
  ] as const) {
    const categories = [{id: "custom", title: "Owner category", icon: "globe", countries: ["DE"], match: []}];
    const view = wrap(<ServerCatalog servers={servers}/>, cfg({lang, servers: {categories, show_load: true}}));
    for (const text of [summary, count, online, offline, unknown]) expect(screen.getByText(text)).to.exist;
    expect(screen.getByRole("heading", {name: /^Owner category/})).to.exist;
    expect(screen.getByRole("heading", {name: new RegExp(`^${other}`)})).to.exist;
    view.unmount();
    const allServers = wrap(<ServerCatalog servers={servers}/>, cfg({lang, servers: {categories: [], show_load: false}}));
    expect(screen.getByRole("heading", {name: new RegExp(`^${all}`)})).to.exist;
    expect(screen.queryByText(count)).to.equal(null);
    allServers.unmount();
  }
});

it("tops up the wallet with the chosen amount and method (YooKassa SBP)", async () => {
  const request = fn(async () => ({id: "p", url: ""}));
  const flash = fn();
  wrap(<WalletTopup request={request} balance="10.00" reload={async () => {}} flash={flash} onConsentRequired={() => {}} />, cfg({wallet: {...MOCK_CONFIG.wallet, amounts: [100, 500],
    methods: [{id: "card", title: "Карта", icon: "card", provider: "yookassa", yookassa_method: "", available: true},
      {id: "sbp", title: "СБП", icon: "sbp", provider: "yookassa", yookassa_method: "sbp", available: true},
      {id: "off", title: "Выключен", icon: "crypto", provider: "rollypay", yookassa_method: "", available: false}]}}));
  expect(screen.queryByText("Выключен")).to.be.null;
  fireEvent.click(screen.getByRole("button", {name: "500 RUB"}));
  fireEvent.click(screen.getByRole("radio", {name: "СБП"}));
  fireEvent.click(screen.getByRole("button", {name: /Пополнить · 500/}));
  await waitFor(() => expect(request.mock.calls).not.to.be.empty);
  const [path, options] = request.mock.calls[0] as any;
  expect(path).to.equal("/api/me/wallet/topup");
  expect(JSON.parse(options.body)).to.deep.equal({amount: 500, provider: "yookassa", method: "sbp"});
  expect(options.headers["Idempotency-Key"]).to.match(/^[a-f0-9-]{36}$/);
});

it("pays with Telegram Stars through openInvoice", async () => {
  const openInvoice = fn((url: string, cb: (s: string) => void) => cb("paid"));
  (window as any).Telegram = {WebApp: {initData: "x", openInvoice, isVersionAtLeast: () => true}};
  const request = fn(async () => ({url: "https://t.me/$inv", stars: 334}));
  const flash = fn();
  wrap(<WalletTopup request={request} balance="0" reload={async () => {}} flash={flash} onConsentRequired={() => {}} />, cfg({wallet: {...MOCK_CONFIG.wallet, amounts: [500],
    stars: {enabled: true, rate: "1.5", min_stars: 10}, methods: [{id: "stars", title: "Telegram Stars", icon: "star", provider: "telegram_stars", yookassa_method: "", available: true}]}}));
  fireEvent.click(screen.getByRole("button", {name: "500 RUB"}));
  expect(screen.getByText("К оплате: ⭐ 334 Stars")).to.be.ok;
  fireEvent.click(screen.getByRole("button", {name: /Пополнить/}));
  await waitFor(() => expect(openInvoice.mock.calls.some(args => args.length === 2 && args[0] === "https://t.me/$inv" && typeof args[1] === "function")).to.be.true);
  expect((request.mock.calls[0] as any)[0]).to.equal("/api/me/wallet/stars-invoice");
  await waitFor(() => expect(flash.mock.calls.some(args => args.length === 1 && typeof args[0] === "string" && args[0].includes("Stars"))).to.be.true);
  delete (window as any).Telegram;
});

it("asks for the offer consent and stores it", async () => {
  let accepted = false;
  const request = fn(async (path: string, o?: RequestInit) => {
    if (o?.method === "POST") { accepted = true; return {accepted: true}; }
    return {accepted, version: "v2"};
  });
  const done = fn();
  wrap(<ConsentGate request={request} onAccepted={done} />, cfg({consent: {enabled: true, required_for_payment: true, version: "v2", text: "Принимаю оферту", page_slug: "offer"}}));
  await screen.findByText(/Принимаю оферту/);
  const button = screen.getByRole("button", {name: "Принимаю"}) as HTMLButtonElement;
  expect(button.disabled).to.equal(true);
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(button);
  await waitFor(() => expect(done.mock.calls).not.to.be.empty);
  expect(JSON.parse(String((request.mock.calls.find((c: any) => c[1]?.method === "POST") as any)[1].body))).to.deep.equal({version: "v2", source: "cabinet"});
  expect(screen.queryByRole("button", {name: "Принимаю"})).to.be.null;
});

it("keeps the offer consent button focused through a failed submission", async () => {
  let fail!: (reason: Error) => void;
  const pending = new Promise((_, reject) => { fail = reject; });
  let submissions = 0;
  async function request(_path: string, options?: RequestInit) {
    if (options?.method !== "POST") return {accepted: false};
    submissions++;
    return pending;
  }
  wrap(<ConsentGate request={request}/>, cfg({lang: "en", texts: {consent_accept: "I accept"}, consent: {
    enabled: true, required_for_payment: true, version: "v2", text: "I accept the terms", page_slug: "offer",
  }}));
  const checkbox = await screen.findByRole("checkbox");
  fireEvent.click(checkbox);
  const button = screen.getByRole("button", {name: "I accept"}) as HTMLButtonElement;
  button.focus();
  fireEvent.click(button);
  try {
    expect(button.disabled).to.equal(false);
    expect(button.getAttribute("aria-disabled")).to.equal("true");
    expect(screen.getByRole("status").textContent).to.equal("Saving your consent…");
    expect(screen.getByRole("link", {name: "Read the terms"}).getAttribute("href")).to.equal("#page/offer");
    expect(screen.getByRole("checkbox", {name: "I accept the terms"})).to.equal(checkbox);
    fireEvent.click(button);
    expect(submissions).to.equal(1);
  } finally { fail(new Error("Consent service is temporarily unavailable")); }
  await screen.findByRole("alert");
  expect(button.getAttribute("aria-disabled")).to.equal(null);
  expect(document.activeElement).to.equal(button);
});

it("builds the referral link and support buttons from the config", () => {
  expect(referralLink("https://t.me/bot?start=ref_{code}", "AB C")).to.equal("https://t.me/bot?start=ref_AB%20C");
  const go = fn();
  wrap(<><ReferralTerms code="LUSI" flash={() => {}} /><SupportButtons go={go} /></>, cfg({
    referral: {...MOCK_CONFIG.referral, link_template: "https://t.me/corgi?start=ref_{code}", conditions: "10% с каждой оплаты"},
    support: {ticket_form: true, buttons: [{title: "FAQ", icon: "help", link: "#info"}]}}));
  expect(screen.getByText("https://t.me/corgi?start=ref_LUSI")).to.be.ok;
  expect(screen.getByText("10% с каждой оплаты")).to.be.ok;
  fireEvent.click(screen.getByRole("button", {name: "FAQ"}));
  expect(go.mock.calls).to.deep.include(["info"]);
});

it("lists info pages and opens one", async () => {
  const request = fn(async () => ({title: "Публичная оферта", summary: "Условия", blocks: [{kind: "text", title: "1. Предмет", text: "Сервис VPN", label: "", url: "", items: []}]}));
  wrap(<InfoSection request={request} locale="ru" />);
  fireEvent.click(screen.getByRole("button", {name: "Публичная оферта"}));
  await screen.findByText("1. Предмет");
  expect((request.mock.calls[0] as any)[0]).to.equal("/api/public/pages/offer?locale=ru");
  fireEvent.click(screen.getByRole("button", {name: "← Все документы"}));
  expect(screen.getByRole("button", {name: "Частые вопросы"})).to.be.ok;
});
