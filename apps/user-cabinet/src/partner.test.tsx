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

for (const [locale, retryLabel, amountLabel, destinationLabel, submitLabel, available, accepted] of [
  ["ru", "Повторить загрузку", "Сумма", "Реквизиты", "Запросить выплату", "Доступно", "Заявка сохранена; сумма зарезервирована. Выплату проведёт оператор."],
  ["en", "Retry", "Amount", "Payment details", "Request a withdrawal", "Available", "Request saved. The amount is reserved. The operator will process the payout."],
  ["uk", "Повторити завантаження", "Сума", "Реквізити", "Подати заявку на виплату", "Доступно", "Заявку збережено. Суму зарезервовано. Виплату проведе оператор."],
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
    await screen.findByText(new RegExp(available + " 100"));
    fireEvent.change(screen.getByLabelText(amountLabel), {target: {value: "20"}});
    fireEvent.change(screen.getByLabelText(destinationLabel), {target: {value: "demo"}});
    const form = screen.getByRole("button", {name: submitLabel}).closest("form")!;
    fireEvent.submit(form);
    fireEvent.submit(form);
    await act(async () => accept());
    const retry = await screen.findByRole("button", {name: retryLabel});
    expect(screen.getByText(accepted)).to.be.ok;
    expect(screen.queryByText(new RegExp(available + " 100"))).to.be.null;
    expect(screen.queryByRole("button", {name: submitLabel})).to.be.null;
    expect(screen.getByRole("alert")).to.be.ok;
    retry.focus();
    fireEvent.click(retry);
    await screen.findByText(new RegExp(available + " 80"));
    expect(document.activeElement).to.equal(screen.getByRole("region"));
    expect(screen.queryByRole("alert")).to.be.null;
    expect(calls).to.deep.equal(["GET /api/me/partner", "POST /api/me/partner/withdrawals",
      "GET /api/me/partner", "GET /api/me/partner"]);
  });
}

for (const [locale, commissions, reversed, paid] of [
  ["ru", "Последние начисления", "Отменено возвратом", "Выплачена"],
  ["en", "Recent commissions", "Reversed by refund", "Paid"],
  ["uk", "Останні нарахування", "Скасовано через повернення коштів", "Виплачено"],
]) {
  it("renders partner history in " + locale + " and preserves unknown states", async () => {
    localStorage.setItem("rw_lang", locale);
    const created = "2026-12-01T10:00:00Z";
    const row = {currency: "RUB", amount: "12", percent: 5, created_at: created};
    const request = async () => ({
      name: "Партнёрский кабинет", enabled: true, balance: "8", currency: "RUB",
      commissions: [{...row, id: 1, status: "reversed"}, {...row, id: 2, status: "pending_review"}],
      withdrawals: [{...row, id: 3, status: "paid", reference: "Реквизиты"}],
    });
    render(<LangProvider><PartnerPortal request={request}/></LangProvider>);
    expect(await screen.findByRole("heading", {name: commissions})).to.be.ok;
    expect(screen.getByRole("cell", {name: reversed})).to.be.ok;
    expect(screen.getByRole("cell", {name: paid})).to.be.ok;
    expect(screen.getByRole("cell", {name: "pending_review"})).to.be.ok;
    expect(screen.getByRole("cell", {name: "Реквизиты"}).getAttribute("translate")).to.equal("no");
    expect(screen.getAllByRole("cell", {name: new Date(created).toLocaleString(locale)})).to.have.length(2);
  });
}
