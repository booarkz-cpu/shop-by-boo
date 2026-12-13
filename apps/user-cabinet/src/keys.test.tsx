import React from "react";
import {afterEach, it} from "node:test";
import {cleanup, render, screen, waitFor} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {expect} from "chai";
import {LangProvider} from "./i18n";
import {ConnectionKeys} from "./keys";

const mockConfig = {name: "Test device", filename: "demo.conf", config: "# browser fixture"};

afterEach(() => {
  cleanup();
  localStorage.removeItem("rw_lang");
});

it("requests a WireGuard configuration once while the first request is pending", async () => {
  localStorage.setItem("rw_lang", "ru");
  const user = userEvent.setup();
  let requests = 0;
  let finishRequest!: (configuration: typeof mockConfig) => void;
  const response = new Promise<typeof mockConfig>(resolve => { finishRequest = resolve; });

  async function request(path: string) {
    if (path === "/api/me/subscription/keys") return {keys: [], wireguard: true};
    expect(path).to.equal("/api/me/wg-config");
    requests++;
    return response;
  }

  render(<LangProvider><ConnectionKeys request={request}/></LangProvider>);
  const button = await screen.findByRole("button", {name: "Получить конфиг WireGuard"});
  await user.dblClick(button);
  expect(requests).to.equal(1);
  expect((button as HTMLButtonElement).disabled).to.equal(true);
  expect(button.getAttribute("aria-busy")).to.equal("true");
  expect(screen.getByRole("status").textContent).to.equal("Загрузка…");

  finishRequest(mockConfig);
  await screen.findByRole("button", {name: "Скачать .conf"});
  expect(screen.queryByRole("status")).to.equal(null);
});

it("announces a configuration error and lets an English-speaking customer retry", async () => {
  localStorage.setItem("rw_lang", "en");
  const user = userEvent.setup();
  let attempts = 0;

  async function request(path: string) {
    if (path === "/api/me/subscription/keys") return {keys: [], wireguard: true};
    expect(path).to.equal("/api/me/wg-config");
    if (++attempts === 1) throw new Error("The demo configuration is unavailable");
    return mockConfig;
  }

  render(<LangProvider><ConnectionKeys request={request}/></LangProvider>);
  const button = await screen.findByRole("button", {name: "Get WireGuard configuration"});
  await user.click(button);
  expect((await screen.findByRole("alert")).textContent).to.equal("The demo configuration is unavailable");
  await waitFor(() => expect((button as HTMLButtonElement).disabled).to.equal(false));
  await user.click(button);
  await screen.findByRole("button", {name: "Download .conf"});
  expect(screen.queryByRole("alert")).to.equal(null);
  expect(attempts).to.equal(2);
});
