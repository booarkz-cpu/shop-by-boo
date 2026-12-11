import React from "react";
import {afterEach, it} from "node:test";
import {cleanup, fireEvent, render, screen, waitFor} from "@testing-library/react";
import {expect} from "chai";
import {fn} from "@vitest/spy";
import {FreezeSection} from "./freeze";

afterEach(cleanup);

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
