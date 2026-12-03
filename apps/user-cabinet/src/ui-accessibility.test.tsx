import React from 'react';
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {cleanup, fireEvent, render, screen, within} from '@testing-library/react';
import {Meter} from './ui';
import {Plans} from './plans';

afterEach(cleanup);

it('announces missing data without claiming a numerical measurement', () => {
  const view = render(<Meter label="Использованный трафик" value={null}/>);
  expect(screen.queryByRole('meter')).to.be.null;
  expect(screen.getByRole('img', {name: 'Использованный трафик: нет данных'})).to.be.ok;
  view.rerender(<Meter label="Использованный трафик" value={0}/>);
  const meter = screen.getByRole('meter', {name: 'Использованный трафик'});
  expect(meter.getAttribute('aria-valuenow')).to.equal('0');
  expect(meter.getAttribute('aria-valuemin')).to.equal('0');
  expect(meter.getAttribute('aria-valuemax')).to.equal('100');
  expect(screen.queryByRole('img')).to.be.null;
  view.rerender(<Meter label="Использованный трафик" value={null}/>);
  expect(screen.queryByRole('meter')).to.be.null;
  expect(screen.getByRole('img', {name: /нет данных/})).to.be.ok;
});

it('keeps measurements within the announced range', () => {
  const view = render(<Meter label="Срок" value={-1}/>);
  expect(screen.getByRole('meter').getAttribute('aria-valuenow')).to.equal('0');
  view.rerender(<Meter label="Срок" value={.5}/>);
  expect(screen.getByRole('meter').getAttribute('aria-valuenow')).to.equal('50');
  view.rerender(<Meter label="Срок" value={2}/>);
  expect(screen.getByRole('meter').getAttribute('aria-valuenow')).to.equal('100');
});

it('treats non-finite values as unavailable instead of announcing NaN or Infinity', () => {
  const view = render(<Meter label="Трафик" value={NaN}/>);
  expect(screen.queryByRole('meter')).to.be.null;
  view.rerender(<Meter label="Трафик" value={Infinity}/>);
  expect(screen.queryByRole('meter')).to.be.null;
  expect(screen.getByRole('img', {name: 'Трафик: нет данных'})).to.be.ok;
});

const checkout = {
  constructors: [], pick: {}, setPick: () => {}, defaultPick: () => ({}), constructorTotal: () => 0,
  promo: "", setPromo: () => {}, providers: [], provider: "", setProvider: () => {}, profiles: [],
  profileTarget: "current", setProfileTarget: () => {}, busy: false, currency: "EUR",
  buy: () => {}, buyWallet: () => {}, buyConstructor: () => {}, offers: null
};

it('compares the configured trial and current sale terms, including regional and discounted prices', () => {
  const trialPlan = {id: 10, name: "Тест владельца", days: 2, device_limit: 1, traffic_limit_gb: 5};
  const plans = [
    {id: 12, name: "Два экрана", duration_days: 20, device_limit: 2, traffic_limit_gb: null, price: 90, final_price: 69.99},
    {id: 13, name: "Четыре экрана", duration_days: 45, device_limit: 4, traffic_limit_gb: 150, price: 155}
  ];
  const view = render(<Plans {...checkout} plans={plans} trialPlan={trialPlan} />);
  fireEvent.click(screen.getByText("Сравнить тарифы"));
  const table = within(screen.getByRole("table", {name: "Сравнение тарифов"}));
  function cells(name: string) {
    const row = table.getByRole("rowheader", {name}).closest("tr")!;
    return within(row).getAllByRole("cell").map(cell => cell.textContent);
  }
  expect(table.getAllByRole("row")).to.have.length(4);
  expect(cells("Тест владельца")).to.deep.equal(["2", "1", "5", "Бесплатно", "—"]);
  expect(cells("Два экрана")).to.deep.equal(["20", "2", "Безлимит", "69,99 EUR", "35 EUR"]);
  expect(cells("Четыре экрана")).to.deep.equal(["45", "4", "150", "155 EUR", "38,75 EUR"]);
  view.rerender(<Plans {...checkout} plans={[plans[0], {...plans[1], device_limit: null, final_price: 0}]} promo="OWNER" />);
  expect(screen.getByText("Цены указаны до применения промокода.")).to.be.ok;
  expect(table.queryByRole("rowheader", {name: "Тест владельца"})).to.equal(null);
  expect(cells("Четыре экрана")).to.deep.equal(["45", "—", "150", "0 EUR", "—"]);
  view.rerender(<Plans {...checkout} plans={[plans[0]]} />);
  expect(screen.queryByText("Сравнить тарифы")).to.equal(null);
});
