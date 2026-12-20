import React from "react";
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn, spyOn, restoreAllMocks} from "@vitest/spy";
import {cleanup, fireEvent, render, screen, waitFor} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {AppConfigProvider, MOCK_CONFIG, fetchConfig, withDefaults} from "./app-config";
import {LangProvider, setOverrides} from "./i18n";
import {FamilySection, StarsSubscribe, StatusSection, familyCodeFromUrl} from "./growth";

afterEach(() => { cleanup(); restoreAllMocks(); setOverrides({}); localStorage.clear(); });

it("reads the family invitation from the cabinet link and the bot start parameter", () => {
  expect(familyCodeFromUrl("?family=aB3x9Kq2")).to.equal("aB3x9Kq2");
  expect(familyCodeFromUrl("?tgWebAppStartParam=family_Zx81yQwe")).to.equal("Zx81yQwe");
  expect(familyCodeFromUrl("?family=<script>")).to.equal("");
});

it("owner creates an invitation and a member is listed with the sync state", async () => {
  const calls: string[] = [];
  let created = false;
  const request = fn(async (path: string, options?: RequestInit) => {
    calls.push(`${options?.method || "GET"} ${path}`);
    if (path.endsWith("/invite")) { created = true; return {code: "aB3x9Kq2"}; }
    return {owned: [{subscription_id: 7, name: "Плюс", seats: 2, used: 1, invite: created ? {code: "aB3x9Kq2", bot: "https://t.me/lusi_bot?start=family_aB3x9Kq2"} : null,
      members: [{id: 3, name: "mama", synced: true, error: false}]}], member_of: []};
  });
  const flash = fn();
  render(<FamilySection request={request} flash={flash} />);
  expect(await screen.findByText("Занято мест: 1 из 2")).to.be.ok;
  expect(screen.getByText("Подключён")).to.be.ok;
  fireEvent.click(screen.getByRole("button", {name: "Создать приглашение"}));
  expect(await screen.findByText("aB3x9Kq2")).to.be.ok;
  expect(calls).to.include("POST /api/me/family/7/invite");
  expect(flash.mock.calls).to.deep.include(["Приглашение создано"]);
});

it("a guest joins a family by code", async () => {
  const request = fn(async (path: string, options?: RequestInit) => path.endsWith("/join") ? {ok: true, body: options?.body} : {owned: [], member_of: []});
  const flash = fn();
  render(<FamilySection request={request} flash={flash} />);
  fireEvent.change(await screen.findByLabelText("Код приглашения"), {target: {value: "aB3x9Kq2"}});
  fireEvent.click(screen.getByRole("button", {name: "Присоединиться"}));
  await waitFor(() => expect(request.mock.calls).to.deep.include(["/api/me/family/join", {method: "POST", body: JSON.stringify({code: "aB3x9Kq2"})}]));
  expect(flash.mock.calls).to.deep.include(["Вы в семье! VPN-ключ появится в «Подключении»"]);
});

it("keeps the invitation and keyboard retry after a rejected join", async () => {
  let reject!: (error: Error) => void;
  const first = new Promise((_, fail) => { reject = fail; });
  let attempts = 0;
  const request = fn(async (path: string, _options?: RequestInit) => {
    if (!path.endsWith("/join")) return {owned: [], member_of: []};
    return ++attempts === 1 ? first : {ok: true};
  });
  const flash = fn();
  render(<FamilySection request={request} flash={flash}/>);
  const user = userEvent.setup();
  const field = await screen.findByLabelText("Код приглашения") as HTMLInputElement;
  await user.type(field, "  AbC12345  ");
  const join = screen.getByRole("button", {name: "Присоединиться"});
  join.focus();
  await user.keyboard("{Enter}{Enter}");
  expect(attempts).to.equal(1);
  reject(new Error("Приглашение не найдено или устарело"));
  await waitFor(() => expect(flash.mock.calls).to.deep.include(["Приглашение не найдено или устарело", true]));
  expect(field.value).to.equal("  AbC12345  ");
  expect(document.activeElement).to.equal(join);
  await user.keyboard("{Enter}");
  await waitFor(() => expect(field.value).to.equal(""));
  expect(attempts).to.equal(2);
  expect(request.mock.calls.filter(([path])=>path.endsWith("/join")).map(call=>call[1])).to.deep.equal([
    {method: "POST", body: JSON.stringify({code: "AbC12345"})},
    {method: "POST", body: JSON.stringify({code: "AbC12345"})},
  ]);
});

it("does not erase an invitation entered while the preceding code is being accepted", async () => {
  let accept!: (result: {ok: boolean}) => void;
  const pending = new Promise(resolve => { accept = resolve; });
  const request = fn(async (path: string) => path.endsWith("/join") ? pending : {owned: [], member_of: []});
  const flash = fn();
  render(<FamilySection request={request} flash={flash}/>);
  const field = await screen.findByLabelText("Код приглашения") as HTMLInputElement;
  fireEvent.change(field, {target: {value: "AbC12345"}});
  fireEvent.click(screen.getByRole("button", {name: "Присоединиться"}));
  fireEvent.change(field, {target: {value: "Other123"}});
  accept({ok: true});
  await waitFor(() => expect(flash.mock.calls).to.deep.include(["Вы в семье! VPN-ключ появится в «Подключении»"]));
  await waitFor(() => expect(screen.getByRole("button", {name: "Присоединиться"}).getAttribute("aria-disabled")).not.to.equal("true"));
  expect(field.value).to.equal("Other123");
});

it("status page shows countries and known incidents", async () => {
  spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({status: "degraded", checked_at: "2026-10-25T10:00:00", servers: {total: 3, online: 2},
    countries: [{country: "DE", total: 2, online: 1}, {country: "NL", total: 1, online: 1}], incidents: [{title: "Сбой в Германии", since: "2026-10-25T09:00:00Z"}]}), {status: 200}));
  render(<StatusSection api="" />);
  expect(await screen.findByText("Часть серверов недоступна")).to.be.ok;
  expect(screen.getByText("1/2")).to.be.ok;
  expect(screen.getByText("Сбой в Германии")).to.be.ok;
});

it("asks the server for the chosen language", async () => {
  const fetchMock = spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({...MOCK_CONFIG, lang: "en"}), {status: 200}));
  const config = await fetchConfig("", undefined, "en");
  expect(fetchMock.mock.calls[0][0]).to.equal("/api/app-config?lang=en");
  expect(config.lang).to.equal("en");
  localStorage.setItem("rw_lang", "uk");
  render(<AppConfigProvider><span /></AppConfigProvider>);
  await waitFor(() => expect(fetchMock.mock.calls.some((c) => c[0] === "/api/app-config?lang=uk")).to.equal(true));
  expect(withDefaults({}).wallet.stars.subscriptions).to.equal(false);
});

it("confirms member removal in English and sends DELETE only after approval", async () => {
  localStorage.setItem("rw_lang", "en");
  const confirm = spyOn(globalThis, "confirm").mockReturnValueOnce(false).mockReturnValue(true);
  const request = fn(async (_path: string, _options?: RequestInit) => ({
    owned: [{subscription_id: 7, members: [{id: 3, name: "mama"}]}], member_of: [],
  }));
  const flash = fn();
  render(<LangProvider><FamilySection request={request} flash={flash}/></LangProvider>);
  const remove = await screen.findByRole("button", {name: "Убрать"});
  fireEvent.click(remove);
  expect(confirm.mock.calls).to.deep.equal([["Remove mama from the family? Their VPN will be disconnected."]]);
  expect(request.mock.calls).to.deep.equal([["/api/me/family"]]);
  fireEvent.click(remove);
  await waitFor(() => expect(flash.mock.calls).to.deep.include(["Участник удалён"]));
  expect(request.mock.calls[1]).to.deep.equal(["/api/me/family/members/3", {method: "DELETE"}]);
});

it("asks in Ukrainian before cancelling Stars renewal", async t => {
  localStorage.setItem("rw_lang", "uk");
  (window as any).Telegram = {WebApp: {initData: "test"}};
  t.after(() => { delete (window as any).Telegram; });
  const confirm = spyOn(globalThis, "confirm").mockReturnValueOnce(false).mockReturnValue(true);
  const request = fn(async (_path: string, _options?: RequestInit) => [{id: 9, status: "active", stars: 25, renewals: 1}]);
  const config = withDefaults({wallet: {...MOCK_CONFIG.wallet,
    stars: {...MOCK_CONFIG.wallet.stars, enabled: true, subscriptions: true}}});
  const flash = fn();
  render(<LangProvider><AppConfigProvider initialConfig={config}>
    <StarsSubscribe plans={[{id: 1, duration_days: 30, price: 25}]} request={request} flash={flash}/>
  </AppConfigProvider></LangProvider>);
  const cancel = await screen.findByRole("button", {name: "Отменить продление"});
  fireEvent.click(cancel);
  expect(confirm.mock.calls).to.deep.equal([["Скасувати продовження за Stars? Підписка діятиме до кінця оплаченого місяця."]]);
  expect(request.mock.calls).to.deep.equal([["/api/me/stars-subscriptions"]]);
  fireEvent.click(cancel);
  await waitFor(() => expect(flash.mock.calls).to.deep.include(["Продление за Stars отменено"]));
  expect(request.mock.calls[1]).to.deep.equal(["/api/me/stars-subscriptions/9/cancel", {method: "POST"}]);
});

it("localizes native sharing and honours owner texts for sharing and leaving", async t => {
  localStorage.setItem("rw_lang", "uk");
  const share = fn(async (_data: ShareData) => {});
  Object.defineProperty(navigator, "share", {configurable: true, value: share});
  t.after(() => { Reflect.deleteProperty(navigator, "share"); });
  const confirm = spyOn(globalThis, "confirm").mockReturnValue(false);
  const url = "https://example.test/invite";
  const request = fn(async () => ({
    owned: [{subscription_id: 7, members: [], invite: {cabinet: url}}], member_of: [{id: 4, owner: "Alex"}],
  }));
  render(<LangProvider><FamilySection request={request} flash={fn()}/></LangProvider>);
  const send = await screen.findByRole("button", {name: "Отправить приглашение"});
  const leave = screen.getByRole("button", {name: "Выйти из семьи"});
  fireEvent.click(send);
  fireEvent.click(leave);
  expect(share.mock.calls[0]).to.deep.equal([{title: "Сімейна підписка", url}]);
  expect(confirm.mock.calls[0]).to.deep.equal(["Вийти з родини? VPN цієї підписки буде відключено."]);
  setOverrides({uk: {"Семейная подписка": "Запрошення", "Выйти из семьи? VPN этой подписки отключится.": "Вийти з групи?"}});
  fireEvent.click(send);
  fireEvent.click(leave);
  expect(share.mock.calls[1]).to.deep.equal([{title: "Запрошення", url}]);
  expect(confirm.mock.calls[1]).to.deep.equal(["Вийти з групи?"]);
  expect(request.mock.calls).to.have.length(1);
});
