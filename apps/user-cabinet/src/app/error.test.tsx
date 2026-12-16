import React from "react";
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn} from "@vitest/spy";
import {cleanup, render, screen} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import CabinetError from "./error";

afterEach(() => {
  cleanup();
  localStorage.removeItem("rw_lang");
});

for (const [lang, heading, retry, reload] of [
  ["ru", "Кабинет не открылся", "Попробовать снова", "Перезагрузить кабинет"],
  ["en", "The account page could not open", "Try again", "Reload the account page"],
  ["uk", "Кабінет не відкрився", "Спробувати ще раз", "Перезавантажити кабінет"],
] as const) {
  it(`presents an accessible recovery screen in ${lang} outside the language provider`, async () => {
    localStorage.setItem("rw_lang", lang);
    const user = userEvent.setup();
    const reset = fn();
    const error = new Error("Synthetic diagnostic detail");
    render(<CabinetError error={error} reset={reset}/>);

    const title = screen.getByRole("heading", {level: 1, name: heading});
    expect(screen.getByRole("main", {name: heading}).getAttribute("lang")).to.equal(lang);
    expect(document.activeElement).to.equal(title);
    expect(screen.queryByText(error.message)).to.be.null;
    await user.tab();
    expect(document.activeElement).to.equal(screen.getByRole("button", {name: retry}));
    await user.keyboard("{Enter}");
    expect(reset.mock.calls).to.have.length(1);
    await user.tab();
    expect(document.activeElement).to.equal(screen.getByRole("button", {name: reload}));
  });
}

it("uses the browser language when storage is denied", () => {
  const storage = Object.getPrototypeOf(localStorage);
  const getItem = storage.getItem;
  const language = Object.getOwnPropertyDescriptor(navigator, "language");
  storage.getItem = () => { throw new DOMException("Storage denied", "SecurityError"); };
  Object.defineProperty(navigator, "language", {value: "uk-UA", configurable: true});
  try {
    render(<CabinetError error={new Error("Synthetic diagnostic detail")} reset={() => {}}/>);
    expect(screen.getByRole("heading", {name: "Кабінет не відкрився"})).to.exist;
  } finally {
    storage.getItem = getItem;
    if (language) Object.defineProperty(navigator, "language", language);
    else Reflect.deleteProperty(navigator, "language");
  }
});
