import React from 'react';
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn} from "@vitest/spy";
import {act,cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import {LangProvider, DomLocalizer} from "./i18n";
import {MyReceipts} from './receipts';
afterEach(cleanup);
it('lists receipts with a link to the tax service',async()=>{
 const request=fn().mockResolvedValue([{payment_id:1,kind:'income',amount:'1499.00',name:'Подписка VPN «Год» на 365 дн.',receipt_url:'https://lknpd.nalog.ru/api/v1/receipt/1/2/print',created_at:'2026-10-26T20:00:00Z'}]);
 render(<MyReceipts request={request}/>);
 expect((await screen.findByText('Открыть чек')).getAttribute('href')).to.equal('https://lknpd.nalog.ru/api/v1/receipt/1/2/print');
 expect(request.mock.calls).to.deep.include(['/api/me/receipts']);
});
it('shows nothing without receipts',async()=>{
 const {container}=render(<MyReceipts request={fn().mockResolvedValue([])}/>);
 await waitFor(() => expect(container.textContent).to.equal(''));
});

for (const [locale, heading, open, sent, income, refund] of [
  ["ru", "Чеки", "Открыть чек", "чек отправлен на почту", "оплата", "возврат"],
  ["en", "Receipts", "Open receipt", "receipt sent by email", "payment", "refund"],
  ["uk", "Чеки", "Відкрити чек", "чек надіслано електронною поштою", "оплата", "повернення"],
]) {
  it("formats receipts in " + locale + " and preserves the issued description", async () => {
    localStorage.setItem("rw_lang", locale);
    try {
      const created = "2026-10-26T20:00:00Z";
      const receipt = {amount: "1499.00", name: "Открыть чек", created_at: created};
      const request = fn().mockResolvedValue([
        {...receipt, kind: "income", receipt_url: "https://example.test/receipt"},
        {...receipt, kind: "refund"},
      ]);
      render(<LangProvider><DomLocalizer><MyReceipts request={request}/></DomLocalizer></LangProvider>);
      const link = await screen.findByRole("link", {name: open});
      expect(link.getAttribute("href")).to.equal("https://example.test/receipt");
      expect(screen.getByRole("heading", {name: heading})).to.be.ok;
      expect(screen.getByText(sent)).to.be.ok;
      const date = new Date(created).toLocaleDateString(locale);
      const rows = screen.getAllByRole("listitem");
      for (const [i, kind] of [income, refund].entries()) {
        expect(rows[i].textContent).to.include(date + " · " + kind + " · 1499.00 ₽ · Открыть чек");
      }
    } finally {
      localStorage.removeItem("rw_lang");
    }
  });
}

for (const [locale, error, retry, loading] of [
  ["ru", "Не удалось загрузить чеки.", "Повторить загрузку", "Загрузка чеков…"],
  ["en", "Could not load receipts.", "Retry", "Loading receipts…"],
  ["uk", "Не вдалося завантажити чеки.", "Повторити завантаження", "Завантаження чеків…"],
]) {
  it("recovers from a receipt lookup failure in " + locale, async () => {
    localStorage.setItem("rw_lang", locale);
    try {
      const row = {kind: "income", name: "VPN", amount: "20", created_at: "2026-10-26T20:00:00Z"};
      let finish!: (rows: typeof row[]) => void;
      const request = fn().mockRejectedValueOnce(Error("offline")).mockImplementationOnce(
        () => new Promise<typeof row[]>(resolve => { finish = resolve; })
      );
      render(<LangProvider><MyReceipts request={request}/></LangProvider>);
      expect((await screen.findByRole("alert")).textContent).to.equal(error);
      const button = screen.getByRole("button", {name: retry});
      button.focus();
      fireEvent.click(button);
      const region = screen.getByRole("region");
      expect(document.activeElement).to.equal(region);
      expect(screen.getByRole("status").textContent).to.equal(loading);
      await act(async () => finish([row]));
      expect(screen.getByText("VPN")).to.be.ok;
      expect(document.activeElement).to.equal(region);
      expect(screen.queryByRole("alert")).to.be.null;
      expect(request.mock.calls).to.deep.equal([["/api/me/receipts"], ["/api/me/receipts"]]);
    } finally {
      localStorage.removeItem("rw_lang");
    }
  });
}

it("ignores an obsolete receipt response after the request changes", async () => {
  let fail!: (e: Error) => void;
  const previous = () => new Promise((_, reject) => { fail = reject; });
  const {rerender, container} = render(<MyReceipts request={previous}/>);
  rerender(<MyReceipts request={fn().mockResolvedValue([])}/>);
  await waitFor(() => expect(container.textContent).to.equal(""));
  await act(async () => fail(Error("obsolete")));
  expect(container.textContent).to.equal("");
});

it("lets the customer leave during a retry and announces an empty result", async () => {
  let finish!: (rows: never[]) => void;
  const request = fn().mockRejectedValueOnce(Error("offline")).mockImplementationOnce(
    () => new Promise<never[]>(resolve => { finish = resolve; })
  );
  render(<><MyReceipts request={request}/><button>Далее</button></>);
  const retry = await screen.findByRole("button", {name: "Повторить загрузку"});
  retry.focus();
  fireEvent.click(retry);
  const next = screen.getByRole("button", {name: "Далее"});
  next.focus();
  await act(async () => finish([]));
  expect(screen.getByRole("status").textContent).to.equal("Чеков пока нет.");
  expect(document.activeElement).to.equal(next);
});

it("keeps the retry action reachable when another attempt fails", async () => {
  const request = fn().mockRejectedValue(Error("offline"));
  render(<MyReceipts request={request}/>);
  const retry = await screen.findByRole("button", {name: "Повторить загрузку"});
  retry.focus();
  fireEvent.click(retry);
  await screen.findByRole("alert");
  const region = screen.getByRole("region", {name: "Чеки"});
  expect(document.activeElement).to.equal(region);
  expect(region.contains(screen.getByRole("button", {name: "Повторить загрузку"}))).to.be.true;
});
