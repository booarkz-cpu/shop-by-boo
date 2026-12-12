import React from "react";
import {afterEach, it} from "node:test";
import {cleanup, render, screen, within, waitFor} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {expect} from "chai";
import {FilterSection} from "./filter";
import {LangProvider} from "./i18n";

afterEach(() => {
  cleanup();
  localStorage.removeItem("rw_lang");
});

for (const [locale, groupName, noFilter, children, ads, error] of [
  ["en", "Filter", "No filter", "Child mode", "Block ads", "This filter is currently unavailable"],
  ["uk", "Фільтр", "Без фільтра", "Дитячий режим", "Блокувати рекламу", "Цей фільтр наразі недоступний"],
]) {
  it("announces the selected subscription filter and a rejected change in " + locale, async () => {
    localStorage.setItem("rw_lang", locale);
    const user = userEvent.setup();
    const writes: unknown[] = [];
    let mode = "";
    async function request(path: string, options?: RequestInit) {
      expect(path).to.equal("/api/me/filter");
      if (options?.method === "PUT") {
        const payload = JSON.parse(String(options.body));
        writes.push(payload);
        if (payload.mode === "ads") throw new Error("Этот фильтр сейчас недоступен");
        mode = payload.mode;
        return {ok: true, mode: mode || null};
      }
      return {enabled: true, mode, subscription_id: 17,
        modes: [{key: "ads", title: "Без рекламы"}, {key: "kids", title: "Детский режим"}]};
    }
    render(<LangProvider><FilterSection request={request}/></LangProvider>);
    const controls = within(await screen.findByRole("group", {name: groupName}));
    expect(controls.getByRole("button", {name: noFilter, pressed: true})).to.be.ok;
    await user.click(controls.getByRole("button", {name: children, pressed: false}));
    await waitFor(() => expect(controls.getByRole("button", {name: children, pressed: true})).to.be.ok);
    await user.click(controls.getByRole("button", {name: ads, pressed: false}));
    expect((await screen.findByRole("alert")).textContent).to.equal(error);
    expect(controls.getByRole("button", {name: children, pressed: true})).to.be.ok;
    expect(writes).to.deep.equal([{mode: "kids", subscription_id: 17}, {mode: "ads", subscription_id: 17}]);
  });
}

it("keeps the confirmed filter on screen without a second read", async () => {
  localStorage.setItem("rw_lang", "en");
  const user = userEvent.setup();
  const writes: unknown[] = [];
  let reads = 0;
  async function request(_path: string, options?: RequestInit) {
    if (options?.method === "PUT") {
      const payload = JSON.parse(String(options.body));
      writes.push(payload);
      return {ok: true, mode: payload.mode || null};
    }
    if (++reads > 1) throw new Error("The filter read endpoint is unavailable");
    return {enabled: true, mode: null, subscription_id: 17,
      modes: [{key: "kids", title: "Детский режим"}]};
  }
  render(<LangProvider><FilterSection request={request}/></LangProvider>);
  const controls = within(await screen.findByRole("group", {name: "Filter"}));
  await user.click(controls.getByRole("button", {name: "Child mode", pressed: false}));
  await waitFor(() => expect(controls.getByRole("button", {name: "Child mode", pressed: true})).to.be.ok);
  expect((await screen.findByRole("status")).textContent).to.equal("Filter saved.");
  await user.click(controls.getByRole("button", {name: "No filter", pressed: false}));
  await waitFor(() => expect(controls.getByRole("button", {name: "No filter", pressed: true})).to.be.ok);
  expect(writes).to.deep.equal([{mode: "kids", subscription_id: 17}, {mode: "", subscription_id: 17}]);
  expect(reads).to.equal(1);
});
