import React from "react";
import {afterEach, it} from "node:test";
import {act, cleanup, fireEvent, render, screen} from "@testing-library/react";
import {expect} from "chai";
import {LangProvider} from "./i18n";
import {PartnerPortal} from "./partner";

afterEach(() => {
  cleanup();
  localStorage.removeItem("rw_lang");
});

for (const [locale, title, loading, message] of [
  ["ru", "Партнёрский кабинет", "Загрузка…", "Партнёрский кабинет не подключён. Обратитесь к оператору магазина."],
  ["en", "Partner dashboard", "Loading…", "Your partner dashboard is not enabled. Contact the shop operator."],
  ["uk", "Партнерський кабінет", "Завантаження…", "Партнерський кабінет не підключено. Зверніться до оператора магазину."],
]) {
  it("announces loading and a disabled partner dashboard in " + locale, async () => {
    localStorage.setItem("rw_lang", locale);
    let fail!: (error: Error) => void;
    const request = () => new Promise((_, reject) => { fail = reject; });
    render(<LangProvider><PartnerPortal request={request}/></LangProvider>);
    expect(screen.getByRole("heading", {name: title, level: 2})).to.be.ok;
    expect(screen.getByRole("status").textContent).to.equal(loading);
    await act(async () => fail(Object.assign(Error("Not found"), {status: 404})));
    expect(screen.getByRole("status").textContent).to.equal(message);
    expect(screen.queryByRole("button")).to.be.null;
  });
}

for (const [locale, retryLabel, accepted] of [
  ["ru", "Повторить загрузку", "Заявка сохранена; сумма зарезервирована. Выплату проведёт оператор."],
  ["en", "Retry", "Request saved. The amount is reserved. The operator will process the payout."],
  ["uk", "Повторити завантаження", "Заявку збережено. Суму зарезервовано. Виплату проведе оператор."],
]) {
  it("keeps an accepted request visible and retries only the balance read in " + locale, async () => {
    localStorage.setItem("rw_lang", locale);
    const calls: string[] = [];
    let accept!: () => void;
    const partner = {name: "Shop", enabled: true, balance: "100", currency: "RUB",
      commissions: [], withdrawals: [], commission_percent: 5, link: "https://example.test/partner"};
    const request = async (path: string, options?: RequestInit) => {
      calls.push((options?.method ?? "GET") + " " + path);
      if (options?.method === "POST") await new Promise<void>(resolve => { accept = resolve; });
      if (calls.length === 3) throw Error("offline");
      return {...partner, balance: calls.length > 3 ? "80" : "100"};
    };
    render(<LangProvider><PartnerPortal request={request}/></LangProvider>);
    await screen.findByText(/Доступно 100/);
    fireEvent.change(screen.getByLabelText("Сумма"), {target: {value: "20"}});
    fireEvent.change(screen.getByLabelText("Реквизиты"), {target: {value: "demo"}});
    const form = screen.getByRole("button", {name: "Запросить выплату"}).closest("form")!;
    fireEvent.submit(form);
    fireEvent.submit(form);
    await act(async () => accept());
    const retry = await screen.findByRole("button", {name: retryLabel});
    expect(screen.getByText(accepted)).to.be.ok;
    expect(screen.queryByText(/Доступно 100/)).to.be.null;
    expect(screen.queryByRole("button", {name: "Запросить выплату"})).to.be.null;
    expect(screen.getByRole("alert")).to.be.ok;
    retry.focus();
    fireEvent.click(retry);
    await screen.findByText(/Доступно 80/);
    expect(document.activeElement).to.equal(screen.getByRole("region"));
    expect(screen.queryByRole("alert")).to.be.null;
    expect(calls).to.deep.equal(["GET /api/me/partner", "POST /api/me/partner/withdrawals",
      "GET /api/me/partner", "GET /api/me/partner"]);
  });
}
