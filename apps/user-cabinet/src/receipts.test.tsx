import React from 'react';
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn} from "@vitest/spy";
import {cleanup,render,screen} from '@testing-library/react';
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
 await Promise.resolve();expect(container.textContent).to.equal('');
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
