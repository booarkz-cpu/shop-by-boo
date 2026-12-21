import {YooKassaNote, type YooKassaCopy} from "./yookassa-note";
import React from "react";
import {Check, CreditCard, Gift, Wallet} from "lucide-react";
import type {TrialPlan} from "./cabinet-security";
import {translate, useLang, type Lang} from "./i18n";
import {deviceLimitLabel, durationLabel} from "./subscription-limits";

type SalePlan = {
  id: number;
  name: string;
  duration_days: number;
  device_limit: number | null;
  traffic_limit_gb: number | null;
  price: number;
  final_price?: number;
  discount?: number;
  discount_percent?: number;
};

type ConstructorPick = Record<string, number>;
type Props = {
  plans: SalePlan[];
  trialPlan?: TrialPlan | null;
  openTrial?: () => void;
  constructors: any[];
  pick: Record<number, ConstructorPick>;
  setPick: React.Dispatch<React.SetStateAction<Record<number, ConstructorPick>>>;
  defaultPick: (row: any) => ConstructorPick;
  constructorTotal: (row: any, selected: ConstructorPick) => number;
  promo: string;
  setPromo: (value: string) => void;
  providers: string[];
  yookassaCopy?: YooKassaCopy;
  methods?: {key: string; title: string; providers?: number}[];
  method?: string;
  setMethod?: (value: string) => void;
  provider: string;
  setProvider: (value: string) => void;
  profiles: any[];
  profileTarget: string;
  setProfileTarget: (value: string) => void;
  busy: boolean;
  currency: string;
  buy: (plan: any) => void;
  buyWallet: (plan: any) => void;
  buyConstructor: (row: any, wallet: boolean, gift?: boolean) => void;
  offers: React.ReactNode;
};

const AGENTS: Record<string, string> = {yookassa: "YooKassa", rollypay: "RollyPay", platega: "Platega", cryptobot: "Криптовалюта (CryptoBot)",freekassa:"Карта или СБП (Freekassa)",cloudpayments:"Карта или СБП (CloudPayments)",lava:"Карта или СБП (Lava)",pal24:"Карта или СБП (Pal24)",mulenpay:"Карта или СБП (Mulen Pay)",wata:"Карта или СБП (WATA)",antilopay:"Карта или СБП (Antilopay)",aurapay:"Карта или СБП (AuraPay)",anore:"Карта или СБП (Anore)",cashera:"Карта или СБП (Cashera)",paritypay:"Карта или СБП (ParityPay)", sandbox: "Тестовый платёж"};

function salePrice(plan: SalePlan) {
  return plan.final_price ?? plan.price;
}

function perDeviceCents(price: number, devices: number) {
  return Math.round(Math.round(price * 100) / devices);
}

function catalogOffers(plans: SalePlan[], trialPlan?: TrialPlan | null) {
  return [
    ...(trialPlan ? [{
      key: `trial-${trialPlan.id}`, name: trialPlan.name, days: trialPlan.days,
      devices: trialPlan.device_limit, traffic: trialPlan.traffic_limit_gb, price: null, plan: null,
    }] : []),
    ...plans.map(plan => ({
      key: `sale-${plan.id}`, name: plan.name, days: plan.duration_days, devices: plan.device_limit,
      traffic: plan.traffic_limit_gb, price: salePrice(plan), plan,
    })),
  ];
}

type Offer = ReturnType<typeof catalogOffers>[number];

function describeOffer(offer: Offer, max: SalePlan | undefined, lang: Lang, promo: string) {
  const text = (value: string) => translate(lang, value);
  const duration = durationLabel(offer.days, lang);
  const features: string[] = [];
  features.push(deviceLimitLabel(offer.devices, lang));
  features.push(offer.traffic ? `${offer.traffic} ${text("ГБ трафика")}` : text("Безлимитный трафик"));
  let introduction = "";
  if (!offer.plan) introduction = text("Проверьте подключение до покупки подписки.");
  else if (offer.devices && offer.devices >= 4) introduction = text("Одна подписка для нескольких телефонов и компьютеров.");
  else if (offer.devices && offer.devices >= 2) introduction = text("Подключите телефон и ноутбук по одной подписке.");

  // Advertise the comparison only for the named pair, the same term, and a visible saving at currency precision.
  const cheaper = offer.name === "Lucy Ultra" && offer.price !== null && offer.devices && max?.device_limit &&
    max.duration_days === offer.days && !promo.trim() &&
    perDeviceCents(offer.price, offer.devices) < perDeviceCents(salePrice(max), max.device_limit);
  const advantage = cheaper ? text("За устройство дешевле, чем Lucy Max.") : "";
  return {duration, features, introduction, advantage};
}

function PlanComparison({offers, currency}: {offers: Offer[]; currency: string}) {
  const {lang} = useLang();
  const numbers = new Intl.NumberFormat(lang, {maximumFractionDigits: 2});
  if (offers.length < 2) return null;
  return (
    <details className="plan-comparison">
      <summary>Сравнить тарифы</summary>
      <div className="table-scroll" tabIndex={0} role="region" aria-label="Сравнение тарифов">
        <table aria-label="Сравнение тарифов">
          <thead><tr>
            {["Тариф", "Срок, дни", "Устройства", "Трафик, ГБ", "Цена за срок", "За устройство за срок"].map(label =>
              <th key={label} scope="col">{label}</th>)}
          </tr></thead>
          <tbody>{offers.map(offer => (
            <tr key={offer.key}>
              <th scope="row">{offer.name}</th>
              <td>{offer.days}</td>
              <td>{offer.devices ?? deviceLimitLabel(null, lang)}</td>
              <td>{offer.traffic || "Безлимит"}</td>
              <td>{offer.price === null ? "Бесплатно" : `${numbers.format(offer.price)} ${currency}`}</td>
              <td>{offer.price !== null && offer.devices ? `${numbers.format(perDeviceCents(offer.price, offer.devices) / 100)} ${currency}` : "—"}</td>
            </tr>
          ))}</tbody>
        </table>
      </div>
    </details>
  );
}

/** Tariff catalogue: fixed plans, constructor and the purchase/renewal target. */
export function Plans(props: Props) {
  const {plans, constructors, pick, setPick, defaultPick, constructorTotal, promo, setPromo, providers, yookassaCopy, methods = [], method = "", setMethod, provider, setProvider, profiles, profileTarget, setProfileTarget, busy, currency, buy, buyWallet, buyConstructor, offers} = props;
  const {lang} = useLang();
  const numbers = new Intl.NumberFormat(lang, {maximumFractionDigits: 2});
  const maxPlans = plans.filter(plan => plan.name === "Lucy Max");
  const max = maxPlans.length === 1 ? maxPlans[0] : undefined;
  const catalog = catalogOffers(plans, props.trialPlan).map(offer => ({
    ...offer, copy: describeOffer(offer, max, lang, promo),
    amount: offer.price === null ? translate(lang, "Бесплатно") : `${numbers.format(offer.price)} ${currency}`,
  }));
  const cheapestPerDay = plans.length ? Math.min(...plans.map((p) => salePrice(p) / Math.max(1, Number(p.duration_days) || 1))) : 0;
  return (
    <div className="plans">
      {offers}
      <h2 className="section-title">Тарифы</h2>
      <p className="section-sub">Выберите тариф и способ оплаты</p>

      {promo.trim() && <p className="section-sub">Цены указаны до применения промокода.</p>}
      <PlanComparison offers={catalog} currency={currency} />
      {catalog.length > 0 && <details className="plan-comparison">
        <summary>Коротко о тарифах</summary>
        <ul className="plan-summary" aria-label="Коротко о тарифах">
          {catalog.map(({key, name, copy, amount}) => (
            <li key={key}><strong>{name}</strong> — {[copy.duration, amount, ...copy.features].join(" · ")}. {copy.advantage}</li>
          ))}
        </ul>
      </details>}

      <section className="form-card checkout-options">
        <label className="field">
          Для какой подписки
          <select value={profileTarget} disabled={busy} onChange={(e) => setProfileTarget(e.target.value)}>
            <option value="current">Продлить выбранную подписку</option>
            <option value="new">Новая независимая подписка</option>
            {profiles.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name} · {p.plan || `№${p.id}`}
              </option>
            ))}
          </select>
        </label>
        <label className="field">
          Промокод
          <input value={promo} onChange={(e) => setPromo(e.target.value.toUpperCase())} placeholder="Промокод" autoCapitalize="characters" />
        </label>
        {methods.length > 0 && (
          <fieldset className="field pay-methods">
            <legend>Способ оплаты</legend>
            {methods.map((m) => (
              <label key={m.key} className="check">
                <input type="radio" name="pay-method" checked={method === m.key} onChange={() => setMethod?.(m.key)} /> {m.title}
              </label>
            ))}
          </fieldset>
        )}
        {methods.length === 0 && providers.length > 0 && (
          <label className="field">
            Провайдер оплаты
            <select value={provider} onChange={(e) => setProvider(e.target.value)}>
              {providers.map((p) => (
                <option key={p} value={p}>
                  {AGENTS[p] || p}
                </option>
              ))}
            </select>
          </label>
        )}
        {providers.includes("yookassa") && <YooKassaNote copy={yookassaCopy} method={
          methods.length === 0 ? (provider === "yookassa" ? "all" : undefined) :
          (method === "sbp" || method === "card") && methods.find(m => m.key === method)?.providers === 1
            ? method : undefined
        } />}
      </section>

      <div className="plan-grid">
        {catalog.map(({key, plan, name, days, price, amount, copy}) => {
          const best = price !== null && plans.length > 1 && price / Math.max(1, days) === cheapestPerDay;
          return (
            <article className="plan-card" data-best={best || undefined} key={key} aria-labelledby={`plan-title-${key}`}>
              {!plan && <span className="plan-flag">Пробный период</span>}
              {best && <span className="plan-flag">Самая низкая цена за день</span>}
              <h3 id={`plan-title-${key}`}>{name}</h3>
              {copy.introduction && <p>{copy.introduction}</p>}
              <p className="price"><strong>{amount}</strong><span> · {copy.duration}</span></p>
              {plan && Number(plan.discount) > 0 && (
                <p className="plan-discount"><s>{plan.price} {currency}</s>{" "}−{plan.discount_percent}%</p>
              )}
              <ul className="plan-features">
                {copy.features.map(feature => <li key={feature}><Check aria-hidden="true" />{feature}</li>)}
              </ul>
              {copy.advantage && <p className="plan-saving"><strong>{copy.advantage}</strong></p>}
              {plan ? <div className="btn-row">
                <button type="button" className="btn-primary" disabled={busy || !provider} onClick={() => buy(plan)}>
                  <CreditCard aria-hidden="true" />Оплатить
                </button>
                <button type="button" className="btn-ghost" disabled={busy} onClick={() => buyWallet(plan)}>
                  <Wallet aria-hidden="true" />С баланса
                </button>
              </div> : props.openTrial && <button type="button" className="btn-ghost" onClick={props.openTrial}>
                Перейти к пробному периоду
              </button>}
            </article>
          );
        })}
        {!catalog.length && <p className="section-sub">Выберите тариф</p>}
      </div>

      {!!constructors.length && <h3 className="section-title section-title-sm">Конструктор тарифов</h3>}
      {constructors.map((row) => {
        const selected = pick[row.id] || defaultPick(row);
        const total = constructorTotal(row, selected);
        return (
          <article className="form-card stack constructor-card" key={row.id}>
            <h3>{row.name}</h3>
            <p className="section-sub">{row.description || "Соберите тариф: устройства, трафик и срок"}</p>
            <div className="constructor-fields">
              {(["devices", "traffic_gb", "days"] as const).map((kind) => (
                <label className="field" key={kind}>
                  {kind === "devices" ? "Устройства" : kind === "traffic_gb" ? "Трафик" : "Срок"}
                  <select
                    value={selected[kind] || ""}
                    onChange={(e) =>
                      setPick((prev) => ({
                        ...prev,
                        [row.id]: {...(prev[row.id] || defaultPick(row)), [kind]: Number(e.target.value)},
                      }))
                    }
                  >
                    {(row.options || [])
                      .filter((o: any) => o.kind === kind)
                      .map((o: any) => (
                        <option key={o.id} value={o.id}>
                          {o.label} · {o.value === 0 && kind === "traffic_gb" ? "Безлимит" : o.value}
                          {Number(o.price) ? ` · +${o.price}` : ""}
                        </option>
                      ))}
                  </select>
                </label>
              ))}
            </div>
            <p className="price">
              <strong>
                {total} {currency}
              </strong>
            </p>
            <div className="btn-row">
              <button type="button" className="btn-primary" disabled={busy || !provider} onClick={() => buyConstructor(row, false)}>
                <CreditCard aria-hidden="true" />
                Оплатить
              </button>
              <button type="button" className="btn-ghost" disabled={busy} onClick={() => buyConstructor(row, true)}>
                <Wallet aria-hidden="true" />
                С баланса
              </button>
              <button type="button" className="btn-ghost" disabled={busy} onClick={() => buyConstructor(row, true, true)}>
                <Gift aria-hidden="true" />
                Купить в подарок с баланса
              </button>
            </div>
          </article>
        );
      })}
    </div>
  );
}
