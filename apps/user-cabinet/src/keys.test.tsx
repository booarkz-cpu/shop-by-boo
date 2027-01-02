import React from "react";
import {afterEach, it} from "node:test";
import {cleanup, render, screen, waitFor} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {expect} from "chai";
import {LangProvider} from "./i18n";
import {ConnectionKeys} from "./keys";

const mockConfig = {name: "Test device", filename: "demo.conf", config: "# browser fixture"};
const mockKeys = {keys: [{name: "Test server", protocol: "Demo", link: "https://example.test/config"}], wireguard: true};
const mockQr = {name: mockConfig.name, png: "data:image/png;base64,fixture"};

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

it("returns keyboard focus to the button that opened the QR for either configuration", async () => {
  localStorage.setItem("rw_lang", "ru");
  const user = userEvent.setup();

  async function request(path: string) {
    if (path === "/api/me/subscription/keys") return mockKeys;
    if (path === "/api/me/wg-config") return mockConfig;
    expect(path).to.be.oneOf(["/api/me/subscription/keys/0/qr", "/api/me/wg-config/qr"]);
    return mockQr;
  }

  render(<LangProvider><ConnectionKeys request={request}/></LangProvider>);
  await user.click(await screen.findByRole("button", {name: "Получить конфиг WireGuard"}));
  const openers = screen.getAllByRole("button", {name: "QR"});
  expect(openers).to.have.length(2);
  for (const [index, title] of ["Test server", mockConfig.name].entries()) {
    const opener = openers[index];
    opener.focus();
    await user.keyboard("{Enter}");
    const closer = await screen.findByRole("button", {name: /^Скрыть/});
    await waitFor(() => expect(document.activeElement).to.equal(closer));
    expect(screen.getByRole("img", {name: `QR-код: ${title}`})).to.exist;
    await user.keyboard("{Enter}");
    expect(screen.queryByRole("button", {name: /^Скрыть/})).to.equal(null);
    expect(document.activeElement).to.equal(opener);
  }
});

it("does not move focus after a QR response if the customer focused another action", async () => {
  localStorage.setItem("rw_lang", "ru");
  const user = userEvent.setup();
  let finishRequest!: (qr: typeof mockQr) => void;
  const response = new Promise<typeof mockQr>(resolve => { finishRequest = resolve; });

  async function request(path: string) {
    if (path === "/api/me/subscription/keys") return mockKeys;
    expect(path).to.equal("/api/me/subscription/keys/0/qr");
    return response;
  }

  render(<LangProvider><ConnectionKeys request={request}/></LangProvider>);
  (await screen.findByRole("button", {name: "QR"})).focus();
  await user.keyboard("{Enter}");
  await user.tab();
  const next = screen.getByRole("button", {name: "Получить конфиг WireGuard"});
  expect(document.activeElement).to.equal(next);

  finishRequest(mockQr);
  await screen.findByRole("button", {name: /^Скрыть/});
  expect(document.activeElement).to.equal(next);
});
