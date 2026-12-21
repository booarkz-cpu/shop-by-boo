import React from "react";
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn} from "@vitest/spy";
import {act, cleanup, fireEvent, render, screen, waitFor} from "@testing-library/react";
import {DocText} from "./miniapp-sections";
import {PublicPages} from "./public-pages";

afterEach(() => cleanup());

it("renders headings, lists, bold text, links and FAQ items of a document", () => {
  const {container} = render(<DocText page={{body: "## Оплата\nПервый абзац с **важным** словом\nвторая строка\n\n- пункт один\n- пункт два\n\nСсылка https://example.com/offer", items: [{question: "Как вернуть деньги?", answer: "Напишите в **поддержку**."}]}} />);
  expect(screen.getByRole("heading", {name: "Оплата"})).to.be.ok;
  expect(container.querySelectorAll("li")).to.have.lengthOf(2);
  expect(container.querySelector("p b")?.textContent).to.equal("важным");
  expect((screen.getByRole("link") as HTMLAnchorElement).href).to.equal("https://example.com/offer");
  expect(screen.getByText("Как вернуть деньги?").tagName).to.equal("SUMMARY");
});

it("never turns document text into markup", () => {
  const {container} = render(<DocText page={{body: "<img src=x onerror=alert(1)> javascript:alert(1)"}} />);
  expect(container.querySelector("img")).to.be.null;
  expect(container.querySelector("a")).to.be.null;
});

for (const [locale, heading, kind, every, news, empty] of [
  ["ru", "Новости и документы", "Тип публикации", "Все", "Новости", "Публикаций пока нет"],
  ["en", "News and documents", "Publication type", "All", "News", "No publications yet"],
  ["uk", "Новини та документи", "Тип публікації", "Усі", "Новини", "Публікацій поки немає"],
]) {
  it("localizes the publication catalogue and its accessible filter in " + locale, async () => {
    const request = fn().mockResolvedValue([]);
    render(<PublicPages request={request} route="pages" locale={locale}/>);
    expect(await screen.findByText(empty)).to.be.ok;
    expect(screen.getByRole("heading", {name: heading})).to.be.ok;
    const filter = screen.getByRole("combobox", {name: kind});
    expect(filter.textContent).to.equal(every + news + ({
      ru: "ЛендингиЮридические страницы",
      en: "Landing pagesLegal pages",
      uk: "ЛендінгиЮридичні сторінки",
    } as Record<string, string>)[locale]);
    expect(request.mock.calls).to.deep.equal([[`/api/public/pages?locale=${locale}`]]);
  });
}

it("retries a failed publication lookup without changing the selected filter", async () => {
  const request = fn().mockRejectedValueOnce(Error("offline")).mockRejectedValueOnce(Error("offline")).mockResolvedValueOnce([]);
  render(<PublicPages request={request} route="pages" locale="uk"/>);
  await screen.findByRole("button", {name: "Повторити завантаження"});
  fireEvent.change(screen.getByRole("combobox", {name: "Тип публікації"}), {target: {value: "news"}});
  const retry = await screen.findByRole("button", {name: "Повторити завантаження"});
  await waitFor(() => expect(request.mock.calls).to.have.lengthOf(2));
  fireEvent.click(retry);
  expect(await screen.findByText("Публікацій поки немає")).to.be.ok;
  expect(request.mock.calls).to.deep.equal([
    ["/api/public/pages?locale=uk"],
    ["/api/public/pages?locale=uk&kind=news"],
    ["/api/public/pages?locale=uk&kind=news"],
  ]);
});

it("keeps loaded publications and retries the same next page", async () => {
  const first = Array.from({length: 50}, (_, i) => ({slug: `page-${i}`, title: `Page ${i}`, summary: "Summary"}));
  const request = fn().mockResolvedValueOnce(first).mockRejectedValueOnce(Error("offline")).mockResolvedValueOnce([]);
  render(<PublicPages request={request} route="pages" locale="en"/>);
  const more = await screen.findByRole("button", {name: "Load more"});
  fireEvent.click(more);
  expect((await screen.findByRole("alert")).textContent).to.equal("offline");
  expect(screen.getByRole("heading", {name: "Page 0"})).to.be.ok;
  expect(screen.getByRole("heading", {name: "Page 49"})).to.be.ok;
  fireEvent.click(screen.getByRole("button", {name: "Load more"}));
  await waitFor(() => expect(request.mock.calls).to.have.lengthOf(3));
  expect(screen.getByRole("heading", {name: "Page 49"})).to.be.ok;
  expect(screen.queryByRole("button", {name: "Load more"})).to.be.null;
  expect(request.mock.calls.slice(1)).to.deep.equal([
    ["/api/public/pages?locale=en&offset=50"],
    ["/api/public/pages?locale=en&offset=50"],
  ]);
});

it("keeps the selected category when an older page arrives late", async () => {
  const first = Array.from({length: 50}, (_, i) => ({slug: `page-${i}`, title: `Page ${i}`}));
  let resolvePage!: (rows: {slug: string; title: string}[]) => void;
  const pending = new Promise<{slug: string; title: string}[]>((resolve) => { resolvePage = resolve; });
  const request = fn()
    .mockResolvedValueOnce(first)
    .mockReturnValueOnce(pending)
    .mockResolvedValueOnce([{slug: "new-guide", title: "Current news"}]);
  render(<PublicPages request={request} route="pages" locale="en"/>);
  fireEvent.click(await screen.findByRole("button", {name: "Load more"}));
  fireEvent.change(screen.getByRole("combobox", {name: "Publication type"}), {target: {value: "news"}});
  expect(await screen.findByRole("heading", {name: "Current news"})).to.be.ok;
  await act(async () => { resolvePage([{slug: "old-guide", title: "Old category"}]); await pending; });
  expect(screen.queryByRole("heading", {name: "Old category"})).to.be.null;
  expect(screen.queryByRole("button", {name: "Load more"})).to.be.null;
  expect(request.mock.calls).to.deep.equal([
    ["/api/public/pages?locale=en"],
    ["/api/public/pages?locale=en&offset=50"],
    ["/api/public/pages?locale=en&kind=news"],
  ]);
});

it("ignores an older pagination error while a different language loads", async () => {
  const first = Array.from({length: 50}, (_, i) => ({slug: `page-${i}`, title: `Page ${i}`}));
  let rejectPage!: (error: Error) => void;
  let resolveLocale!: (rows: []) => void;
  const stale = new Promise<never>((_, reject) => { rejectPage = reject; });
  const pendingLocale = new Promise<[]>((resolve) => { resolveLocale = resolve; });
  const request = fn().mockResolvedValueOnce(first).mockReturnValueOnce(stale).mockReturnValueOnce(pendingLocale);
  const {rerender} = render(<PublicPages request={request} route="pages" locale="en"/>);
  fireEvent.click(await screen.findByRole("button", {name: "Load more"}));
  rerender(<PublicPages request={request} route="pages" locale="uk"/>);
  await act(async () => { rejectPage(Error("Old pagination failed")); await stale.catch(() => {}); });
  expect(screen.queryByRole("alert")).to.be.null;
  expect(screen.getByRole("status").textContent).to.equal("Завантаження…");
  expect(screen.queryByRole("button", {name: "Показати ще"})).to.be.null;
  expect(screen.queryByText("Публікацій поки немає")).to.be.null;
  await act(async () => { resolveLocale([]); await pendingLocale; });
  expect(screen.getByText("Публікацій поки немає")).to.be.ok;
  expect(request.mock.calls.at(-1)).to.deep.equal(["/api/public/pages?locale=uk"]);
});

it("focuses the catalogue heading if a focused pagination button reaches an empty last page", async () => {
  const first = Array.from({length: 50}, (_, i) => ({slug: `page-${i}`, title: `Page ${i}`, summary: "Summary"}));
  const request = fn().mockResolvedValueOnce(first).mockResolvedValueOnce([]);
  render(<PublicPages request={request} route="pages" locale="ru"/>);
  const more = await screen.findByRole("button", {name: "Показать ещё"});
  more.focus();
  fireEvent.click(more);
  await waitFor(() => {
    expect(screen.queryByRole("button", {name: "Показать ещё"})).to.be.null;
    expect(document.activeElement).to.equal(screen.getByRole("heading", {name: "Новости и документы"}));
  });
});

it("does not move the user's focus after they leave the pagination button", async () => {
  const first = Array.from({length: 50}, (_, i) => ({slug: `page-${i}`, title: `Page ${i}`, summary: "Summary"}));
  let finish!: (rows: typeof first) => void;
  const pending = new Promise<typeof first>(resolve => { finish = resolve; });
  const request = fn().mockResolvedValueOnce(first).mockReturnValueOnce(pending);
  render(<PublicPages request={request} route="pages" locale="en"/>);
  const more = await screen.findByRole("button", {name: "Load more"});
  more.focus();
  fireEvent.click(more);
  const original = screen.getByRole("link", {name: "Page 0"});
  original.focus();
  finish([{slug: "new", title: "New page", summary: "Summary"}]);
  expect(await screen.findByRole("link", {name: "New page"})).to.be.ok;
  expect(document.activeElement).to.equal(original);
});

it("keeps the first-page retry focused through another failure and then focuses the recovered catalogue", async () => {
  let rejectRetry!: (error: Error) => void;
  const pending = new Promise<never>((_, reject) => { rejectRetry = reject; });
  const request = fn().mockRejectedValueOnce(Error("offline")).mockReturnValueOnce(pending).mockResolvedValueOnce([]);
  render(<PublicPages request={request} route="pages" locale="en"/>);
  const retry = await screen.findByRole("button", {name: "Retry"});
  retry.focus();
  fireEvent.click(retry);
  expect(screen.getByRole("button", {name: "Retry"})).to.equal(retry);
  expect(retry.getAttribute("aria-disabled")).to.equal("true");
  expect(document.activeElement).to.equal(retry);
  fireEvent.click(retry);
  expect(request.mock.calls).to.have.lengthOf(2);
  await act(async () => { rejectRetry(Error("still offline")); await pending.catch(() => {}); });
  expect(screen.getByRole("alert").textContent).to.contain("still offline");
  expect(retry.getAttribute("aria-disabled")).to.be.null;
  expect(document.activeElement).to.equal(retry);
  fireEvent.click(retry);
  expect(await screen.findByText("No publications yet")).to.be.ok;
  expect(document.activeElement).to.equal(screen.getByRole("heading", {name: "News and documents"}));
  expect(request.mock.calls).to.deep.equal(Array.from({length: 3}, () => ["/api/public/pages?locale=en"]));
});

it("does not override focus moved away while retrying a publication", async () => {
  const recovered = {slug: "rules", title: "Правила", summary: "", blocks: [], revision: 1};
  let finish!: (page: typeof recovered) => void;
  const pending = new Promise<typeof recovered>(resolve => { finish = resolve; });
  const request = fn().mockRejectedValueOnce(Error("offline")).mockReturnValueOnce(pending);
  render(<PublicPages request={request} route="page/rules" locale="uk"/>);
  const retry = await screen.findByRole("button", {name: "Повторити завантаження"});
  retry.focus();
  fireEvent.click(retry);
  const back = screen.getByRole("link", {name: "Усі публікації"});
  back.focus();
  finish(recovered);
  expect(await screen.findByRole("heading", {name: "Правила"})).to.be.ok;
  expect(document.activeElement).to.equal(back);
});
