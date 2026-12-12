import React from 'react';
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn} from "@vitest/spy";
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import userEvent from "@testing-library/user-event";
import {MyData,exportName} from './my-data';
import {LangProvider} from "./i18n";

afterEach(() => {
  cleanup();
  localStorage.removeItem("rw_lang");
});

it('downloads the export as a JSON file named by the date', async () => {
  const request = fn(async (_p: string, _o?: RequestInit) => ({user: {id: 7}, payments: [{id: 1}]}));
  const save = fn();
  render(<MyData request={request} onDeleted={() => {}} save={save}/>);
  fireEvent.click(screen.getByRole('button', {name: 'Скачать мои данные'}));
  await waitFor(() => expect(screen.getByRole('status').textContent).to.equal('Файл с вашими данными сохранён'));
  expect(request.mock.calls[0][0]).to.equal('/api/me/privacy/export');
  expect(save.mock.calls[0][0]).to.equal(exportName());
  expect(JSON.parse(save.mock.calls[0][1])).to.deep.equal({user: {id: 7}, payments: [{id: 1}]});
  expect(exportName(new Date('2026-11-15T10:00:00Z'))).to.equal('corgi-lusi-my-data-2026-11-15.json');
});

it('deletes the account only after the word is typed', async () => {
  const request = fn(async (_p: string, _o?: RequestInit) => ({anonymized: true}));
  const onDeleted = fn();
  render(<MyData request={request} onDeleted={onDeleted} save={() => {}}/>);
  fireEvent.click(screen.getByRole('button', {name: 'Удалить учётную запись'}));
  fireEvent.click(screen.getByRole('button', {name: 'Удалить навсегда'}));
  expect(request.mock.calls).to.be.empty;
  expect(screen.getByRole('alert').textContent).to.include('УДАЛИТЬ');
  fireEvent.change(screen.getByLabelText('Впишите УДАЛИТЬ'), {target: {value: 'УДАЛИТЬ'}});
  fireEvent.click(screen.getByRole('button', {name: 'Удалить навсегда'}));
  await waitFor(() => expect(onDeleted.mock.calls).not.to.be.empty);
  expect(request.mock.calls[0]).to.deep.equal(['/api/me/privacy/account', {method: 'DELETE'}]);
});

it('shows the server reason when deletion is refused and keeps the account', async () => {
  const request = fn(async () => { throw new Error('Active subscription must expire before account deletion'); });
  const onDeleted = fn();
  render(<MyData request={request} onDeleted={onDeleted} save={() => {}}/>);
  fireEvent.click(screen.getByRole('button', {name: 'Удалить учётную запись'}));
  fireEvent.change(screen.getByLabelText('Впишите УДАЛИТЬ'), {target: {value: 'УДАЛИТЬ'}});
  fireEvent.click(screen.getByRole('button', {name: 'Удалить навсегда'}));
  await waitFor(() => expect(screen.getByRole('alert').textContent).to.equal('Удалить учётную запись можно после окончания действующей подписки'));
  expect(onDeleted.mock.calls).to.be.empty;
  fireEvent.click(screen.getByRole('button', {name: 'Отмена'}));
  expect(screen.queryByLabelText('Впишите УДАЛИТЬ')).to.be.null;
});

it('keeps the confirmation, validation and cancellation reachable by keyboard', async () => {
  const request = fn(async () => ({}));
  const user = userEvent.setup();
  render(<MyData request={request} onDeleted={() => {}}/>);
  await user.tab();
  expect(document.activeElement).to.equal(screen.getByRole('button', {name: 'Скачать мои данные'}));
  await user.tab();
  await user.keyboard('{Enter}');
  const word = screen.getByLabelText('Впишите УДАЛИТЬ');
  expect(document.activeElement).to.equal(word);
  expect(document.getElementById(word.getAttribute('aria-describedby')!)?.textContent).to.include('войти снова будет нельзя');
  await user.tab();
  await user.keyboard('{Enter}');
  expect(document.activeElement).to.equal(word);
  await user.tab();
  await user.tab();
  await user.keyboard('{Enter}');
  expect(document.activeElement).to.equal(screen.getByRole('button', {name: 'Удалить учётную запись'}));
  expect(request.mock.calls).to.be.empty;
});

for (const [lang, heading, download, saved, open, instruction, token, submit, warning] of [
  ["en", "My data", "Download my data", "Your data file has been saved", "Delete account", "Type", "DELETE", "Delete permanently", "lose access"],
  ["uk", "Мої дані", "Завантажити мої дані", "Файл із вашими даними збережено", "Видалити обліковий запис", "Введіть", "ВИДАЛИТИ", "Видалити назавжди", "втратите доступ"],
]) {
  it("uses the displayed confirmation word and export messages in " + lang, async () => {
    localStorage.setItem("rw_lang", lang);
    const request = fn(async (_path: string, _options?: RequestInit) => ({}));
    const onDeleted = fn();
    render(<LangProvider><MyData request={request} onDeleted={onDeleted} save={() => {}}/></LangProvider>);
    expect(screen.getByRole("heading", {name: heading})).to.be.ok;
    fireEvent.click(screen.getByRole("button", {name: download}));
    await waitFor(() => expect(screen.getByRole("status").textContent).to.equal(saved));
    fireEvent.click(screen.getByRole("button", {name: open}));
    const input = screen.getByLabelText(instruction + " " + token);
    expect(document.getElementById(input.getAttribute("aria-describedby")!)?.textContent).to.include(warning);
    fireEvent.change(input, {target: {value: token.toLowerCase()}});
    fireEvent.click(screen.getByRole("button", {name: submit}));
    expect(screen.getByRole("alert").textContent).to.include(token);
    expect(request.mock.calls).to.deep.equal([["/api/me/privacy/export"]]);
    fireEvent.change(input, {target: {value: token}});
    fireEvent.click(screen.getByRole("button", {name: submit}));
    await waitFor(() => expect(onDeleted.mock.calls.length).to.equal(1));
    expect(request.mock.calls[1]).to.deep.equal(["/api/me/privacy/account", {method: "DELETE"}]);
  });
}

for (const [lang, token, open, submit, reason, expected] of [
  ["en", "DELETE", "Delete account", "Delete permanently", "Сначала завершите перенос истории поддержки", "Finish transferring your support history first"],
  ["uk", "ВИДАЛИТИ", "Видалити обліковий запис", "Видалити назавжди", "Сначала завершите партнёрские расчёты и выплаты", "Спочатку завершіть партнерські розрахунки та виплати"],
  ["en", "DELETE", "Delete account", "Delete permanently", "Operator-specific refusal", "Operator-specific refusal"],
]) {
  it("preserves the account and explains the refusal: " + expected, async () => {
    localStorage.setItem("rw_lang", lang);
    const onDeleted = fn();
    const request = fn(async () => { throw Error(reason); });
    render(<LangProvider><MyData request={request} onDeleted={onDeleted}/></LangProvider>);
    fireEvent.click(screen.getByRole("button", {name: open}));
    fireEvent.change(screen.getByRole("textbox"), {target: {value: token}});
    fireEvent.click(screen.getByRole("button", {name: submit}));
    await waitFor(() => expect(screen.getByRole("alert").textContent).to.equal(expected));
    expect(onDeleted.mock.calls).to.be.empty;
  });
}
