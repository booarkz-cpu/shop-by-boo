import React from "react";
import {afterEach, it} from "node:test";
import {cleanup, fireEvent, render, screen, waitFor} from "@testing-library/react";
import {restoreAllMocks, spyOn} from "@vitest/spy";
import {LangProvider, useLang} from "./i18n";
import {HwidDevices, SessionsList} from "./cabinet-security";
import {CompanySection} from "./company";
import {FamilySection, StatusSection} from "./growth";
import {ReferralContest} from "./insights";
import {Workspace} from "./workspace";
import {expect} from "chai";
import {serverDate,serverTime} from './dates';
import {daysLeft} from './ui';

it('reads a server time without a zone as UTC, whatever the browser zone is', () => {
  const utc = Date.UTC(2026, 10, 15, 10, 0, 0);
  expect(serverTime('2026-11-15T10:00:00')).to.equal(utc);
  expect(serverTime('2026-11-15T10:00:00.250000')).to.equal(utc + 250);
  expect(serverTime('2026-11-15 10:00:00')).to.equal(utc);
  // Times that carry their zone are taken as they are.
  expect(serverTime('2026-11-15T10:00:00Z')).to.equal(utc);
  expect(serverTime('2026-11-15T13:00:00+03:00')).to.equal(utc);
  expect(serverTime('2026-11-15T13:00:00+0300')).to.equal(utc);
  expect(serverTime('2026-11-15')).to.equal(Date.UTC(2026, 10, 15));
  expect(serverDate('2026-11-15T10:00:00').toISOString()).to.equal('2026-11-15T10:00:00.000Z');
});

it('empty and broken values stay empty', () => {
  for (const v of [null, undefined, '', 'not a date']) expect(Number.isNaN(serverTime(v as any))).to.equal(true);
  expect(serverTime(new Date(5))).to.equal(5);
  expect(serverTime(7)).to.equal(7);
});

it('days left counts to the UTC end, not to the same clock time in the local zone', () => {
  const end = new Date(Date.now() + 36 * 3_600_000).toISOString().replace('Z', '');  // naive UTC, like the API
  expect(daysLeft(end)).to.equal(2);
  expect(Math.abs(daysLeft(new Date(Date.now() - 3_600_000).toISOString().replace('Z', ''))!)).to.equal(0);  // ended an hour ago
});

afterEach(() => {
  cleanup();
  restoreAllMocks();
  localStorage.removeItem("rw_lang");
});

const stamp = "2026-11-15T23:15:07";
const instant = new Date(stamp + "Z");

function SwitchLanguage() {
  const {setLang} = useLang();
  return <>{(["ru", "en", "uk"] as const).map(lang =>
    <button key={lang} onClick={() => setLang(lang)}>{lang}</button>)}</>;
}

it("reformats server timestamps in already loaded devices, sessions, notifications and wallet history", async () => {
  localStorage.setItem("rw_lang", "ru");
  const row = {id: 5, created_at: stamp};
  const base = {api: "", reload: async () => {}, plans: [], provider: "", providers: [], currency: "RUB"};
  render(<LangProvider>
    <SwitchLanguage />
    <HwidDevices request={async () => ({devices: [row]})} />
    <SessionsList request={async () => [{...row, active: true}]} onCurrentRevoked={() => {}} />
    <Workspace {...base} kind="notifications" request={async () => [{...row, title: "Test", read: true}]} />
    <Workspace {...base} kind="wallet" request={async () => ({items: [row]})} />
  </LangProvider>);
  for (const lang of ["ru", "en", "uk"]) {
    fireEvent.click(screen.getByText(lang));
    const expected = instant.toLocaleString(lang);
    await waitFor(() => {
      expect(screen.getAllByText(expected, {exact: false})).to.have.lengthOf(4);
      expect(screen.getByText(/последнее подключение/).textContent).to.include("последнее подключение —");
    });
  }
});

it("uses the cabinet language for company, family, referral and service dates without changing the instant", async () => {
  localStorage.setItem("rw_lang", "ru");
  spyOn(globalThis, "fetch").mockResolvedValue(new Response(JSON.stringify({
    status: "degraded", checked_at: stamp, servers: {online: 1, total: 2},
    incidents: [{title: "Incident", since: stamp}], countries: [],
  })));
  render(<LangProvider>
    <SwitchLanguage />
    <CompanySection api="" flash={() => {}} request={async () => ({member: true, company: {paid_until: stamp}})} />
    <FamilySection flash={() => {}} request={async () => ({owned: [], member_of: [{id: 3, expires_at: stamp}]})} />
    <ReferralContest request={async () => ({contest: {title: "Contest", ends_at: stamp, prizes: [], top: []}})} />
    <StatusSection api="" />
  </LangProvider>);
  for (const lang of ["ru", "en", "uk"]) {
    fireEvent.click(screen.getByText(lang));
    await waitFor(() => {
      expect(screen.getAllByText(instant.toLocaleDateString(lang), {exact: false})).to.have.lengthOf(4);
      expect(screen.getByText(/проверено/).textContent).to.include(instant.toLocaleTimeString(lang));
    });
  }
});
