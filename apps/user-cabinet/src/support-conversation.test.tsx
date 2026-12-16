import React from "react";
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {cleanup, fireEvent, render, screen, waitFor} from "@testing-library/react";
import {DomLocalizer, LangProvider, useLang} from "./i18n";
import {SupportConversation} from "./support-conversation";
afterEach(cleanup);

it("retries the failed support message page without losing earlier pages or the reply draft", async () => {
  const calls: string[] = [];
  let attempts = 0;
  const request = async (path: string) => {
    calls.push(path);
    const cursor = new URL(path, "https://example.test").searchParams.get("after");
    if (cursor === "12" && ++attempts === 1) throw Error("Нет связи");
    const id = cursor === null ? 11 : Number(cursor) + 1;
    return {status: "open", messages: [{id, role: "admin", body: "Ответ " + id, created_at: "2026-10-01T10:00:00Z"}], next_cursor: id === 13 ? null : id};
  };
  render(<SupportConversation ticketId={7} request={request}/>);
  await screen.findByText("Ответ 11");
  const draft = screen.getByRole("textbox") as HTMLTextAreaElement;
  fireEvent.change(draft, {target: {value: "Черновик"}});
  fireEvent.click(screen.getByRole("button", {name: "Загрузить следующие сообщения"}));
  await screen.findByText("Ответ 12");
  fireEvent.click(screen.getByRole("button", {name: "Загрузить следующие сообщения"}));
  fireEvent.click(await screen.findByRole("button", {name: "Повторить загрузку"}));
  await screen.findByText("Ответ 13");
  expect(screen.getAllByText(/^Ответ 1[123]$/).map(el => el.textContent)).to.deep.equal(["Ответ 11", "Ответ 12", "Ответ 13"]);
  expect(draft.value).to.equal("Черновик");
  expect(calls.map(path => path.split("?")[1])).to.deep.equal([undefined, "after=11", "after=12", "after=12"]);
  expect(screen.queryByRole("button", {name: "Загрузить следующие сообщения"})).to.be.null;
});

it("updates conversation labels on language change and preserves the customer's exact words", async () => {
  function SwitchLanguage() {
    const {setLang} = useLang();
    return <button onClick={() => setLang("uk")}>UK</button>;
  }
  localStorage.setItem("rw_lang", "en");
  try {
    const request = async () => ({
      status: "resolved", next_cursor: null,
      messages: [{id: 5, role: "customer", body: "Поддержка", created_at: "2026-10-01T10:00:00Z"}],
    });
    render(<LangProvider><DomLocalizer><SwitchLanguage/><SupportConversation ticketId={7} request={request}/></DomLocalizer></LangProvider>);
    const region = screen.getByRole("region", {name: "Conversation for ticket 7"});
    await screen.findByText("Reply received");
    expect(screen.getByRole("textbox", {name: "Reply to ticket #7"})).to.be.ok;
    fireEvent.click(screen.getByRole("button", {name: "UK"}));
    expect(screen.getByRole("region", {name: "Листування за зверненням 7"}) === region).to.equal(true);
    expect(screen.getByRole("textbox", {name: "Відповідь на звернення №7"})).to.be.ok;
    expect(screen.getByText("Відповідь отримано")).to.be.ok;
    expect(screen.getByRole("button", {name: "Надіслати повідомлення"})).to.be.ok;
    expect(screen.getByText("Поддержка").tagName).to.equal("P");
  } finally {
    localStorage.removeItem("rw_lang");
  }
});

for (const [locale, restore, remove, warning] of [
  ["ru", "Восстановить загруженные файлы", "Убрать из сообщения", "Удалите лишние файлы: к сообщению можно прикрепить до трёх вложений"],
  ["en", "Restore uploaded files", "Remove from message", "Remove extra files. A message can have up to three attachments."],
  ["uk", "Відновити завантажені файли", "Прибрати з повідомлення", "Видаліть зайві файли. До повідомлення можна прикріпити щонайбільше три вкладення."],
]) {
  it("allows a recovered reply only after its attachments fit the limit in " + locale, async () => {
    localStorage.setItem("rw_lang", locale);
    try {
      const sent: unknown[] = [];
      const files = Array.from({length: 5}, (_, i) => ({id: i + 1, name: String(i + 1) + ".txt", size: 2}));
      const request = async (path: string, opts?: RequestInit) => {
        if (path.endsWith("/drafts")) return files;
        if (opts?.method === "POST") sent.push(JSON.parse(String(opts.body)));
        return {status: "open", messages: [], next_cursor: null};
      };
      render(<LangProvider><SupportConversation ticketId={7} request={request}/></LangProvider>);
      const draft = screen.getByRole("textbox") as HTMLTextAreaElement;
      const form = draft.closest("form")!;
      const submit = form.querySelector("button.btn-primary") as HTMLButtonElement;
      fireEvent.change(draft, {target: {value: "Keep me"}});
      fireEvent.click(await screen.findByRole("button", {name: restore}));
      await screen.findByText(/5\.txt/);
      for (const id of [4, 2]) {
        expect(submit.disabled).to.equal(true);
        expect(screen.getByText(warning)).to.be.ok;
        fireEvent.submit(form);
        expect(sent).to.be.empty;
        expect(draft.value).to.equal("Keep me");
        fireEvent.click(screen.getByRole("button", {name: remove + " " + id + ".txt"}));
        await waitFor(() => expect(screen.queryByText(new RegExp("^" + id + "\\.txt"))).to.be.null);
      }
      expect(screen.queryByText(warning)).to.be.null;
      expect(submit.disabled).to.equal(false);
      fireEvent.click(submit);
      await waitFor(() => expect(sent).to.deep.equal([{message: "Keep me", attachment_ids: [1, 3, 5]}]));
    } finally {
      localStorage.removeItem("rw_lang");
    }
  });
}


for (const [locale, send, sending, retry, sent] of [
  ["ru", "Отправить сообщение", "Отправка…", "Повторить отправку", "Сообщение отправлено"],
  ["en", "Send message", "Submitting…", "Retry sending", "Message sent"],
  ["uk", "Надіслати повідомлення", "Надсилання…", "Повторити надсилання", "Повідомлення надіслано"],
]) {
  it("retries a failed support reply in " + locale + " without reloading or replacing its request key", async () => {
    localStorage.setItem("rw_lang", locale);
    try {
      const requests: string[] = [];
      const posted: Array<{key: string | null; body: unknown}> = [];
      let rejectFirstReply!: (error: Error) => void;
      const firstReply = new Promise<never>((_, reject) => { rejectFirstReply = reject; });
      const request = async (path: string, opts?: RequestInit) => {
        if (path.endsWith("/drafts")) return [];
        const method = opts?.method || "GET";
        requests.push(method);
        if (method === "POST") {
          posted.push({key: new Headers(opts?.headers).get("Idempotency-Key"), body: JSON.parse(String(opts?.body))});
          if (posted.length === 1) return firstReply;
        }
        return {status: "open", messages: [], next_cursor: null};
      };
      render(<LangProvider><SupportConversation ticketId={7} request={request}/></LangProvider>);
      const draft = screen.getByRole("textbox") as HTMLTextAreaElement;
      await waitFor(() => expect(draft.disabled).to.equal(false));
      fireEvent.change(draft, {target: {value: "Keep my exact reply"}});
      const submit = screen.getByRole("button", {name: send}) as HTMLButtonElement;
      submit.focus();
      fireEvent.click(submit);
      try {
        expect(screen.getByRole("button", {name: sending})).to.equal(submit);
        expect(submit.disabled).to.equal(false);
        expect(submit.getAttribute("aria-disabled")).to.equal("true");
        expect(document.activeElement).to.equal(submit);
        fireEvent.submit(draft.closest("form")!);
        expect(posted).to.have.length(1);
      } finally {
        rejectFirstReply(Error("HTTP 503"));
      }
      const alert = await screen.findByRole("alert");
      expect(alert.textContent).to.contain("HTTP 503");
      expect(alert.querySelector("button")).to.be.null;
      expect(draft.value).to.equal("Keep my exact reply");
      expect(requests).to.deep.equal(["GET", "POST"]);
      expect(document.activeElement).to.equal(submit);
      expect(screen.getByRole("button", {name: retry})).to.equal(submit);
      fireEvent.click(submit);
      const notice = await screen.findByText(sent);
      await waitFor(() => expect(document.activeElement).to.equal(notice));
      expect(requests).to.deep.equal(["GET", "POST", "POST", "GET"]);
      expect(posted[0].key).to.be.a("string").and.not.empty;
      expect(posted[1]).to.deep.equal(posted[0]);
      expect(posted[1].body).to.deep.equal({message: "Keep my exact reply", attachment_ids: []});
      expect(draft.value).to.equal("");
    } finally {
      localStorage.removeItem("rw_lang");
    }
  });
}
