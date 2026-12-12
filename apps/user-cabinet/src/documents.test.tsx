import React from "react";
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn} from "@vitest/spy";
import {cleanup, fireEvent, render, screen, waitFor} from "@testing-library/react";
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
