import {afterEach, beforeEach, describe, it} from "node:test";
import assert from "node:assert/strict";
import {cleanup, fireEvent, render, screen, waitFor} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {JSDOM} from "jsdom";
import {I18nProvider} from "./i18n";
import MyData from "./my-data";

delete (globalThis as any).window;
const dom = new JSDOM("<!doctype html><html><body></body></html>", {url: "https://cabinet.test/"});
Object.assign(globalThis, {window: dom.window, document: dom.window.document, navigator: dom.window.navigator, HTMLElement: dom.window.HTMLElement, KeyboardEvent: dom.window.KeyboardEvent});
const originalCreateObjectURL = URL.createObjectURL;
const originalRevokeObjectURL = URL.revokeObjectURL;

function renderData(onDeleted = () => {}) {
  return render(<I18nProvider initialLocale="ru"><MyData token="token" onDeleted={onDeleted} /></I18nProvider>);
}

describe("MyData", () => {
  beforeEach(() => {
    localStorage.clear();
    document.documentElement.lang = "ru";
    (URL as any).createObjectURL = () => "blob:export";
    (URL as any).revokeObjectURL = () => {};
    document.querySelectorAll("a").forEach(a => a.remove());
  });
  afterEach(() => { cleanup(); });
  it("downloads a JSON export without exposing the token", async () => {
    const payload = {schema_version: 1, profile: {email: "person@example.test"}};
    const fetchMock = async (input: any, init?: any) => {
      assert.match(String(input), /\/me\/export$/);
      assert.equal(init.headers.Authorization, "Bearer token");
      return new Response(JSON.stringify(payload), {status: 200});
    };
    (globalThis as any).fetch = fetchMock;
    let download = "";
    const click = HTMLAnchorElement.prototype.click;
    HTMLAnchorElement.prototype.click = function () { download = this.download; };
    try {
      renderData();
      fireEvent.click(screen.getByRole("button", {name: "Экспортировать мои данные (JSON)"}));
      await waitFor(() => assert.equal(download, `lusi-data-${new Date().toISOString().slice(0, 10)}.json`));
      assert.equal(screen.getByRole("status").textContent, "Архив готов и скачан");
    } finally { HTMLAnchorElement.prototype.click = click; }
  });
  it("exports and deletes using English confirmation", async () => {
    localStorage.setItem("lusi-cabinet-locale", "en");
    const calls: string[] = [];
    (globalThis as any).fetch = async (input: any, init?: any) => {
      calls.push(`${init?.method || "GET"} ${String(input)}`);
      if (String(input).endsWith("/me")) return new Response(null, {status: 204});
      return new Response(JSON.stringify({schema_version: 1, profile: {}}), {status: 200});
    };
    let deleted = 0;
    render(<I18nProvider initialLocale="en"><MyData token="token" onDeleted={() => { deleted += 1; }} /></I18nProvider>);
    fireEvent.click(screen.getByRole("button", {name: "Download my data (JSON)"}));
    await waitFor(() => assert.equal(screen.getByRole("status").textContent, "The archive is ready and downloaded"));
    fireEvent.click(screen.getByRole("button", {name: "Delete account"}));
    fireEvent.change(screen.getByLabelText(/To delete the account, type/), {target: {value: "delete"}});
    fireEvent.click(screen.getByRole("button", {name: "Delete permanently"}));
    assert.equal(screen.getByRole("alert").textContent, "To delete the account, type DELETE");
    assert.equal(deleted, 0);
    fireEvent.change(screen.getByLabelText(/To delete the account, type/), {target: {value: "DELETE"}});
    fireEvent.click(screen.getByRole("button", {name: "Delete permanently"}));
    await waitFor(() => assert.equal(deleted, 1));
    assert.ok(calls.some(call => call === "DELETE https://cabinet.test/me"));
  });
  it("requires the Ukrainian confirmation word for deletion", async () => {
    (globalThis as any).fetch = async () => new Response(null, {status: 204});
    let deleted = 0;
    render(<I18nProvider initialLocale="uk"><MyData token="token" onDeleted={() => { deleted += 1; }} /></I18nProvider>);
    fireEvent.click(screen.getByRole("button", {name: "Видалити обліковий запис"}));
    fireEvent.change(screen.getByLabelText(/Щоб видалити обліковий запис/), {target: {value: "DELETE"}});
    fireEvent.click(screen.getByRole("button", {name: "Видалити назавжди"}));
    assert.equal(screen.getByRole("alert").textContent, "Щоб видалити обліковий запис, введіть слово ВИДАЛИТИ");
    assert.equal(deleted, 0);
    fireEvent.change(screen.getByLabelText(/Щоб видалити обліковий запис/), {target: {value: "ВИДАЛИТИ"}});
    fireEvent.click(screen.getByRole("button", {name: "Видалити назавжди"}));
    await waitFor(() => assert.equal(deleted, 1));
  });
  it("requires the confirmation word before deleting", async () => {
    let deleted = 0;
    (globalThis as any).fetch = async (input: any, init?: any) => {
      assert.equal(init.method, "DELETE");
      assert.equal(init.headers.Authorization, "Bearer token");
      return new Response(null, {status: 204});
    };
    renderData(() => { deleted += 1; });
    fireEvent.click(screen.getByRole("button", {name: "Удалить учётную запись"}));
    fireEvent.click(screen.getByRole("button", {name: "Удалить безвозвратно"}));
    assert.equal(screen.getByRole("alert").textContent, "Чтобы удалить учётную запись, впишите слово УДАЛИТЬ");
    assert.equal(deleted, 0);
    fireEvent.change(screen.getByLabelText(/Чтобы удалить учётную запись/), {target: {value: "УДАЛИТЬ"}});
    fireEvent.click(screen.getByRole("button", {name: "Удалить безвозвратно"}));
    await waitFor(() => assert.equal(deleted, 1));
  });
  it("keeps keyboard focus inside the dialog and restores it on cancellation", async () => {
    const user = userEvent.setup({document});
    renderData();
    const trigger = screen.getByRole("button", {name: "Удалить учётную запись"});
    await user.click(trigger);
    const input = screen.getByLabelText(/Чтобы удалить учётную запись/);
    const cancel = screen.getByRole("button", {name: "Отмена"});
    const confirm = screen.getByRole("button", {name: "Удалить безвозвратно"});
    const dialog = screen.getByRole("dialog");
    assert.equal(document.activeElement, input);
    assert.equal(dialog.getAttribute("aria-describedby"), "Удалить учётную запись?".length ? dialog.querySelector("p")?.id : "");
    await user.tab();
    assert.equal(document.activeElement, cancel);
    await user.tab();
    assert.equal(document.activeElement, confirm);
    await user.tab();
    assert.equal(document.activeElement, input);
    await user.tab({shift: true});
    assert.equal(document.activeElement, cancel);
    await user.keyboard("{Escape}");
    assert.equal(screen.queryByRole("dialog"), null);
    assert.equal(document.activeElement, trigger);
  });
  it("shows a server refusal and keeps the account", async () => {
    (globalThis as any).fetch = async () => new Response(JSON.stringify({detail: "Active subscription must expire before account deletion"}), {status: 409});
    renderData();
    fireEvent.click(screen.getByRole("button", {name: "Удалить учётную запись"}));
    fireEvent.change(screen.getByLabelText(/Чтобы удалить учётную запись/), {target: {value: "УДАЛИТЬ"}});
    fireEvent.click(screen.getByRole("button", {name: "Удалить безвозвратно"}));
    await waitFor(() => assert.match(screen.getByRole("alert").textContent || "", /Удалить учётную запись можно после окончания действующей подписки/));
    assert.ok(screen.getByRole("button", {name: "Удалить безвозвратно"}));
  });
  it("localizes the support-history deletion refusal in English and preserves the account", async () => {
    (globalThis as any).fetch = async () => new Response(JSON.stringify({detail: "Support history transfer must be finished first"}), {status: 409});
    let deleted = 0;
    render(<I18nProvider initialLocale="en"><MyData token="token" onDeleted={() => { deleted += 1; }} /></I18nProvider>);
    fireEvent.click(screen.getByRole("button", {name: "Delete account"}));
    fireEvent.change(screen.getByLabelText(/To delete the account, type/), {target: {value: "DELETE"}});
    fireEvent.click(screen.getByRole("button", {name: "Delete permanently"}));
    await waitFor(() => assert.equal(screen.getByRole("alert").textContent, "Finish transferring your support history first"));
    assert.equal(deleted, 0);
    assert.ok(screen.getByRole("button", {name: "Delete permanently"}));
  });
  it("localizes the partner-settlement deletion refusal in Ukrainian and preserves the account", async () => {
    (globalThis as any).fetch = async () => new Response(JSON.stringify({detail: "Partner settlements must be finished first"}), {status: 409});
    let deleted = 0;
    render(<I18nProvider initialLocale="uk"><MyData token="token" onDeleted={() => { deleted += 1; }} /></I18nProvider>);
    fireEvent.click(screen.getByRole("button", {name: "Видалити обліковий запис"}));
    fireEvent.change(screen.getByLabelText(/Щоб видалити обліковий запис/), {target: {value: "ВИДАЛИТИ"}});
    fireEvent.click(screen.getByRole("button", {name: "Видалити назавжди"}));
    await waitFor(() => assert.equal(screen.getByRole("alert").textContent, "Спочатку завершіть партнерські розрахунки та виплати"));
    assert.equal(deleted, 0);
    assert.ok(screen.getByRole("button", {name: "Видалити назавжди"}));
  });
  it("keeps an operator-specific server refusal unchanged", async () => {
    (globalThis as any).fetch = async () => new Response(JSON.stringify({detail: "Operator-specific refusal"}), {status: 409});
    let deleted = 0;
    renderData(() => { deleted += 1; });
    fireEvent.click(screen.getByRole("button", {name: "Удалить учётную запись"}));
    fireEvent.change(screen.getByLabelText(/Чтобы удалить учётную запись/), {target: {value: "УДАЛИТЬ"}});
    fireEvent.click(screen.getByRole("button", {name: "Удалить безвозвратно"}));
    await waitFor(() => assert.equal(screen.getByRole("alert").textContent, "Operator-specific refusal"));
    assert.equal(deleted, 0);
  });
});

testTeardown();
function testTeardown() {
  afterEach(() => {
    delete (globalThis as any).fetch;
    (URL as any).createObjectURL = originalCreateObjectURL;
    (URL as any).revokeObjectURL = originalRevokeObjectURL;
  });
}
