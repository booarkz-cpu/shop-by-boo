import React from "react";
import {afterEach, it} from "node:test";
import {act, cleanup, render, screen} from "@testing-library/react";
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
