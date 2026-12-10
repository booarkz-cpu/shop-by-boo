import React from "react";
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {cleanup, fireEvent, render, screen} from "@testing-library/react";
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
