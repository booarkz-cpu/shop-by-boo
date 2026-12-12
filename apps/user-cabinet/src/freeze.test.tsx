import React from "react";
import {afterEach, it} from "node:test";
import {cleanup, fireEvent, render, screen, waitFor} from "@testing-library/react";
import {expect} from "chai";
import {fn} from "@vitest/spy";
import {FreezeSection} from "./freeze";

import {LangProvider} from "./i18n";

afterEach(() => {
  cleanup();
  localStorage.removeItem("rw_lang");
});

it("uses the remaining annual quota and only submits whole days within both limits", async t => {
  const confirm = t.mock.method(globalThis, "confirm", () => true);
  const status = {enabled: true, min_days: 3, max_days: 30, days_left: 4, times_left: 1, subscription_id: 12};
  const request = fn(async (_path: string, _options?: RequestInit) => status);
  const reload = fn(async () => {});
  render(<FreezeSection request={request} reload={reload} subscriptionId={12}/>);

  const duration = await screen.findByRole("spinbutton") as HTMLInputElement;
  const submit = screen.getByRole("button", {name: "Заморозить"}) as HTMLButtonElement;
  expect(duration.value).to.equal("4");
  for (const value of ["", "2", "5", "3.5"]) {
    fireEvent.change(duration, {target: {value}});
    expect(submit.disabled).to.equal(true);
    fireEvent.click(submit);
  }
  expect(confirm.mock.callCount()).to.equal(0);
  expect(request.mock.calls).to.deep.equal([["/api/me/freeze?subscription_id=12"]]);

  fireEvent.change(duration, {target: {value: "3"}});
  fireEvent.click(submit);
  await waitFor(() => expect(reload.mock.calls).to.have.lengthOf(1));
  expect(confirm.mock.callCount()).to.equal(1);
  const [path, options] = request.mock.calls[1];
  expect(path).to.equal("/api/me/freeze");
  expect(options.method).to.equal("POST");
  expect(JSON.parse(String(options.body))).to.deep.equal({days: 3, subscription_id: 12});
});

for (const [locale, field, action, prompt, failure, paused, resume] of [
  ["en", "Number of days", "Pause", "Pause the subscription for 4 days?", "Pause days remaining this year: 2", "Subscription paused", "Resume now"],
  ["uk", "Кількість днів", "Призупинити", "Призупинити підписку на 4 дн.?", "Залишок днів паузи цього року: 2", "Підписку призупинено", "Відновити зараз"],
]) {
  it("uses the selected language for actions, confirmation and quota errors in " + locale, async t => {
    localStorage.setItem("rw_lang", locale);
    let accept = false;
    const confirm = t.mock.method(globalThis, "confirm", () => accept);
    const status = {enabled: true, min_days: 3, max_days: 30, days_left: 4, times_left: 1, subscription_id: 12};
    const request = fn(async (_path: string, options?: RequestInit) => {
      if (options?.method === "POST") throw Error("Осталось дней заморозки в этом году: 2");
      return status;
    });
    const reload = fn(async () => {});
    const view = render(<LangProvider><FreezeSection request={request} reload={reload} subscriptionId={12}/></LangProvider>);
    const duration = await screen.findByRole("spinbutton", {name: field}) as HTMLInputElement;
    expect(duration.value).to.equal("4");
    const button = screen.getByRole("button", {name: action, exact: true});
    fireEvent.click(button);
    expect(String(confirm.mock.calls[0].arguments[0])).to.include(prompt);
    expect(request.mock.calls).to.have.lengthOf(1);
    accept = true;
    fireEvent.click(button);
    expect((await screen.findByRole("alert")).textContent).to.equal(failure);
    const [path, options] = request.mock.calls[1];
    expect(path).to.equal("/api/me/freeze");
    expect(JSON.parse(String(options?.body))).to.deep.equal({days: 4, subscription_id: 12});
    expect(reload.mock.calls).to.be.empty;

    const frozen = fn(async () => ({...status, frozen: {until: "2026-12-20T12:00:00Z"}}));
    view.rerender(<LangProvider><FreezeSection key="frozen" request={frozen} reload={reload} subscriptionId={12}/></LangProvider>);
    expect(await screen.findByRole("heading", {name: paused})).to.be.ok;
    expect(screen.getByRole("button", {name: resume})).to.be.ok;
  });
}
