import React from 'react';
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {cleanup, fireEvent, render, screen, within} from '@testing-library/react';
import {Meter} from './ui';
import {Plans} from './plans';
import {DomLocalizer, LangProvider, setOverrides, useLang} from './i18n';

afterEach(() => { cleanup(); setOverrides({}); localStorage.removeItem("rw_lang"); });

function LocalizedTitle() {
  const {setLang} = useLang();
  return <><button onClick={() => setLang("ru")}>Русский</button><button onClick={() => setLang("en")}>English</button><button onClick={() => setLang("uk")}>Українська</button><button title="Выйти">Account</button></>;
}

it('translates tooltip titles and preserves their source across language switches', () => {
  localStorage.setItem("rw_lang", "ru");
  render(<LangProvider><DomLocalizer><LocalizedTitle/></DomLocalizer></LangProvider>);
  const account = screen.getByRole("button", {name: "Account"});
  expect(account.getAttribute("title")).to.equal("Выйти");
  fireEvent.click(screen.getByRole("button", {name: "English"}));
  expect(account.getAttribute("title")).to.equal("Sign out");
  fireEvent.click(screen.getByRole("button", {name: "Українська"}));
  expect(account.getAttribute("title")).to.equal("Вийти");
  fireEvent.click(screen.getByRole("button", {name: "Русский"}));
  expect(account.getAttribute("title")).to.equal("Выйти");
});

it('localizes known and unknown subscription meter labels when the language changes', () => {
  localStorage.setItem("rw_lang", "ru");
  render(<LangProvider><DomLocalizer><LocalizedTitle/>
    <Meter label="Оставшийся срок" value={0.5}/>
    <Meter label="Оставшийся срок" value={null}/>
    <Meter label="Использованный трафик" value={0.25}/>
    <Meter label="Использованный трафик" value={null}/>
  </DomLocalizer></LangProvider>);
  for (const [language, period, unknownPeriod, traffic, unknownTraffic] of [
    ["Русский", "Оставшийся срок", "Оставшийся срок: нет данных", "Использованный трафик", "Использованный трафик: нет данных"],
    ["English", "Time remaining", "Time remaining: no data", "Traffic used", "Traffic used: no data"],
    ["Українська", "Залишок терміну", "Залишок терміну: немає даних", "Використаний трафік", "Використаний трафік: немає даних"],
    ["Русский", "Оставшийся срок", "Оставшийся срок: нет данных", "Использованный трафик", "Использованный трафик: нет данных"],
  ]) {
    fireEvent.click(screen.getByRole("button", {name: language}));
    expect(screen.getByRole("meter", {name: period}).getAttribute("aria-valuenow")).to.equal("50");
    expect(screen.getByRole("meter", {name: traffic}).getAttribute("aria-valuenow")).to.equal("25");
    for (const name of [unknownPeriod, unknownTraffic]) {
      expect(screen.getByRole("img", {name}).hasAttribute("aria-valuenow")).to.equal(false);
    }
  }
});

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
  expect(cells("Четыре экрана")).to.deep.equal(["45", "Лимит устройств по настройке сервиса", "150", "0 EUR", "—"]);
  view.rerender(<Plans {...checkout} plans={[plans[0]]} />);
  expect(screen.queryByText("Сравнить тарифы")).to.equal(null);
});

it('rounds per-device amounts to the same cents in the comparison table and saving claim', () => {
  const max = {id: 2, name: "Lucy Max", duration_days: 30, device_limit: 6, traffic_limit_gb: null, price: 100.35};
  const ultra = {...max, id: 3, name: "Lucy Ultra", device_limit: 8, price: 133.76};
  const view = render(<Plans {...checkout} plans={[max, ultra]} />);
  fireEvent.click(screen.getByText("Сравнить тарифы"));
  const table = within(screen.getByRole("table", {name: "Сравнение тарифов"}));
  const unitPrice = (name: string) => within(table.getByRole("row", {name: new RegExp(name)})).getAllByRole("cell").at(-1)?.textContent;
  // 100.35 / 6 = 16.725 before rounding to the nearest cent.
  expect(unitPrice(max.name)).to.equal("16,73 EUR");
  expect(unitPrice(ultra.name)).to.equal("16,72 EUR");
  const saving = "За устройство дешевле, чем Lucy Max.";
  expect(screen.getByRole("article", {name: ultra.name}).textContent).to.include(saving);

  view.rerender(<Plans {...checkout} plans={[max, {...ultra, price: 133.84}]} />);
  expect(unitPrice(ultra.name)).to.equal("16,73 EUR");
  expect(screen.getByRole("article", {name: ultra.name}).textContent).not.to.include(saving);
});

it('shows independent descriptions and plain text from current limits, with a price claim only for comparable Lucy offers', () => {
  const trial = {id: 1, name: "Тест владельца", days: 2, device_limit: 1, traffic_limit_gb: 8};
  const max = {id: 2, name: "Lucy Max", duration_days: 30, device_limit: 2, traffic_limit_gb: null, price: 300};
  const ultra = {id: 3, name: "Lucy Ultra", duration_days: 30, device_limit: 4, traffic_limit_gb: 120, price: 500};
  const show = (plans: React.ComponentProps<typeof Plans>["plans"], promo = "", trialPlan: typeof trial | null = trial) =>
    <Plans {...checkout} plans={plans} trialPlan={trialPlan} promo={promo} />;
  const view = render(show([max, ultra]));
  const trialCard = screen.getByRole("article", {name: trial.name});
  expect(trialCard.textContent).to.include("2 дня").and.include("1 устройство").and.include("8 ГБ");
  expect(screen.getByRole("article", {name: max.name}).textContent).to.include("2 устройства").and.include("Безлимитный трафик");
  const advantage = "За устройство дешевле, чем Lucy Max.";
  expect(screen.getByRole("article", {name: ultra.name}).textContent).to.include("4 устройства").and.include(advantage);
  expect(within(screen.getByRole("article", {name: ultra.name})).getByText(advantage).tagName).to.equal("STRONG");
  fireEvent.click(screen.getByText("Коротко о тарифах"));
  const short = screen.getByRole("list", {name: "Коротко о тарифах"});
  expect(within(short).getAllByRole("listitem")).to.have.length(3);
  expect(short.textContent).to.include(trial.name).and.include("2 дня").and.include("120 ГБ").and.include(advantage);
  for (const update of [
    show([{...max, final_price: 200}, ultra]), show([max, {...max, id: 7}, ultra]), show([max, {...ultra, duration_days: 45}]),
    show([{...max, price: 0.30}, {...ultra, price: 0.58}]),
    show([max, ultra], "ЛИЧНЫЙ"), show([{...max, name: "Мой тариф"}, ultra]),
  ]) {
    view.rerender(update);
    expect(screen.queryAllByText(advantage, {exact: false})).to.have.length(0);
  }
  view.rerender(show([max], "", null));
  expect(within(short).getAllByRole("listitem")).to.have.length(1);
  expect(screen.queryByRole("article", {name: trial.name})).to.equal(null);
});


it('uses the owner’s description in the card and localized device text in both forms', () => {
  setOverrides({ru: {"Подключите телефон и ноутбук по одной подписке.": "Тариф для рабочего телефона и ноутбука.", "устройства": "личных устройства"}});
  render(<Plans {...checkout} plans={[{id: 2, name: "Для работы", duration_days: 14, device_limit: 2, traffic_limit_gb: 10, price: 40}]} />);
  expect(screen.getByRole("article", {name: "Для работы"}).textContent).to.include("Тариф для рабочего телефона и ноутбука.").and.include("2 личных устройства");
  fireEvent.click(screen.getByText("Коротко о тарифах"));
  expect(screen.getByRole("list", {name: "Коротко о тарифах"}).textContent).to.include("2 личных устройства");
});
