import React, {useEffect, useId, useRef, useState} from "react";
import {t, translate, useLang} from "./i18n";
import {SectionBanner} from "./miniapp-sections";
import {useServerDates} from "./use-server-dates";

/** v28.37 customer surfaces: avatar, «Моя статистика», one-click offers, referral contest, smart cart, guest purchase. */
type RequestFn = (path: string, options?: RequestInit) => Promise<any>;

/** Telegram profile photo (avatar.py) with the initial as a fallback. */
export function Avatar({api, name, className = "profile-avatar"}: {api: string; name: string; className?: string}) {
  const [failed, setFailed] = useState(false);
  const initial = String(name || "?").slice(0, 1).toUpperCase();
  return <span className={className} aria-hidden="true">{failed ? initial
    : <img src={`${api}/api/me/avatar`} alt="" width={32} height={32} style={{borderRadius: "50%", objectFit: "cover"}} onError={() => setFailed(true)}/>}</span>;
}

/** «Моя статистика» (customer_insights.py). */
export function MyStats({request}: {request: RequestFn}) {
  const [s, setS] = useState<any>(null);
  useEffect(() => { request("/api/me/stats").then(setS).catch(() => setS(null)); }, [request]);
  if (!s) return null;
  const items: [string, string][] = [
    ["С нами", `${s.days_with_us} дн.`],
    ["Оплачено VPN", `${s.days_paid} дн.`],
    ["Трафик за период", s.traffic_used_gb === null ? "—" : `${s.traffic_used_gb} ГБ${s.traffic_limit_gb ? ` из ${s.traffic_limit_gb}` : ""}`],
    ["Трафик всего", s.traffic_lifetime_gb === null ? "—" : `${s.traffic_lifetime_gb} ГБ`],
    ["Устройства", `${s.devices}${s.device_limit ? ` из ${s.device_limit}` : ""}`],
    ["Обходов блокировок", String(s.blocked_servers_avoided)],
  ];
  return <section className="form-card"><SectionBanner kind="stats" title="Моя статистика" /><h3>Моя статистика</h3><div className="metrics">{items.map(([k, v]) =>
    <div className="metric" key={k}><span className="label">{k}</span><strong className="value">{v}</strong></div>)}</div></section>;
}

/** One-click offers: buys through the quote/purchase API or the normal checkout. */
export function UpsellOffers({request, onChanged, onCheckout}: {request: RequestFn; onChanged: () => void; onCheckout: (body: any) => void}) {
  const [offers, setOffers] = useState<any[]>([]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState("");
  useEffect(() => { request("/api/me/upsell").then((r: any) => setOffers(r.offers || [])).catch(() => setOffers([])); }, [request]);
  if (!offers.length) return null;
  async function take(o: any) {
    setBusy(true); setMsg("");
    try {
      if (o.checkout) { onCheckout(o.checkout); return; }
      const quote = await request("/api/me/subscription/quote", {method: "POST", body: JSON.stringify(o.quote)});
      await request("/api/me/subscription/purchase", {method: "POST", headers: {"Idempotency-Key": crypto.randomUUID()}, body: JSON.stringify({quote_id: quote.id})});
      setMsg("Готово: условия подписки обновлены"); onChanged();
    } catch (e: any) { setMsg(e.message || "Не получилось — попробуйте в разделе «Тарифы»"); } finally { setBusy(false); }
  }
  return <section className="form-card"><h3>Для вас</h3>{msg && <p className="workspace-alert" role="status">{msg}</p>}
    {offers.map((o, i) => <div className="btn-row" key={i}><div><strong>{o.title}</strong><br/><span className="muted">{o.reason}</span></div>
      <button className="btn-primary" disabled={busy} onClick={() => take(o)}>{o.price} ₽</button></div>)}</section>;
}

/** The current referral contest with the leaderboard and the customer's place. */
export function ReferralContest({request}: {request: RequestFn}) {
  const {day} = useServerDates();
  const [c, setC] = useState<any>(null);
  useEffect(() => { request("/api/me/referral-contest").then((r: any) => setC(r.contest)).catch(() => setC(null)); }, [request]);
  if (!c) return null;
  return <section className="form-card"><SectionBanner kind="contest" title={c.title} /><h3>🏆 {c.title}</h3>
    <p>До {day(c.ends_at)} · считаются друзья, которые {c.metric === "paid" ? "оплатили подписку" : "пришли по вашей ссылке"}.</p>
    <p>Призы: {c.prizes.map((p: any) => `${p.place} место — ${p.days ? `${p.days} дн.` : ""}${p.days && Number(p.amount) ? " и " : ""}${Number(p.amount) ? `${p.amount} ₽` : ""}`).join("; ")}</p>
    <ol>{c.top.map((r: any) => <li key={r.place}>{r.name} — {r.score}</li>)}</ol>
    <p><strong>{c.me ? `Вы на ${c.me.place} месте (${c.me.score})` : "Пригласите друга, чтобы попасть в таблицу"}</strong></p></section>;
}

/** «Не хватает на балансе»: save the purchase, top up the difference, the shop buys it after the top-up (smart_cart.py). */
export async function topUpAndBuy(request: RequestFn, body: any, topup: (amount: string) => Promise<void>): Promise<string> {
  const cart = await request("/api/me/cart", {method: "POST", body: JSON.stringify(body)});
  if (cart.bought === true) return t("Оплачено с баланса");
  // A concurrent credit can cover the order even when the cart purchase itself fails.
  // Never send the resulting zero quote to the top-up gateway.
  const amount = Number(cart.topup);
  if (cart.bought === false && cart.topup === "0.00") return "Корзина сохранена. Проверьте сумму перед оплатой.";
  if (cart.bought !== false || !Number.isFinite(amount) || amount < 50 || amount > 100000) {
    throw new Error(t("Покупка не завершена. Проверьте баланс перед повторной попыткой."));
  }
  await topup(cart.topup);
  return t("Пополните баланс на {amount} ₽ для автоматической покупки.").replace("{amount}", cart.topup);
}

type CartReview = {amount: string; revision: string; currency: string};
type CartSnapshot = {amount: string; price_review?: CartReview};
type CartConfirmation = Pick<CartReview, "revision" | "amount">;

type CartPayment = CartConfirmation & {paymentId?: number; access: string; fulfillmentStatus?: string; viewed?: boolean};
const activeFulfillment = new Set(["pending", "queued", "processing"]);
const finalFulfillment = new Set(["completed", "failed"]);
const fulfillmentPollDelay = 5000;
const fulfillmentPollLimit = 6;

async function fetchCartReceipt(request: RequestFn, confirmation: CartConfirmation, accountId: number) {
  const query = new URLSearchParams({revision: confirmation.revision, amount: confirmation.amount, account_id: String(accountId)});
  return (await request(`/api/me/cart/receipt?${query}`))?.receipt;
}

// The billing-center payment_id parameter is backed by a positive PostgreSQL integer.
export function validPaymentId(id: unknown): id is number {
  return typeof id === "number" && Number.isInteger(id) && id > 0 && id <= 2_147_483_647;
}

function cartPayment(confirmation: CartConfirmation, result: {
  payment_id?: number; fulfillment_status?: string; fulfillment?: string;
}): CartPayment {
  const id = result.payment_id;
  const paymentId = validPaymentId(id) ? id : undefined;
  const status = result.fulfillment_status ?? result.fulfillment;
  let access = "Статус доступа к VPN пока неизвестен.";
  if (status === "pending" || status === "queued") access = "Доступ к VPN ожидает выдачи.";
  if (status === "processing") access = "Доступ к VPN оформляется.";
  if (status === "completed") access = "Доступ к VPN выдан.";
  if (status === "failed") access = "Не удалось выдать доступ к VPN. Не платите повторно. Обратитесь в поддержку.";
  return {...confirmation, paymentId, access, fulfillmentStatus: status};
}

function readCartConfirmation(key: string): CartConfirmation | null {
  try {
    const saved = JSON.parse(window.sessionStorage.getItem(key) ?? "null");
    if (typeof saved?.revision === "string" && typeof saved.amount === "string") {
      return {revision: saved.revision, amount: saved.amount};
    }
  } catch { /* storage can be disabled in an embedded webview */ }
  return null;
}

function rememberCartConfirmation(key: string, confirmation: CartConfirmation) {
  try { window.sessionStorage.setItem(key, JSON.stringify(confirmation)); }
  catch { /* the in-memory retry still works */ }
}

function forgetCartConfirmation(key: string, confirmation: CartConfirmation) {
  const saved = readCartConfirmation(key);
  if (saved?.revision !== confirmation.revision || saved.amount !== confirmation.amount) return;
  try { window.sessionStorage.removeItem(key); }
  catch { /* storage can be disabled in an embedded webview */ }
}

/** A changed price is reviewed without repeating the top-up or starting an external payment. */
export function CartPriceReview({accountId, request, balance, onPurchased, onOpenPayment, cartVersion}: {
  cartVersion?: number;
  onOpenPayment?: (id: number) => void;
  accountId: number; request: RequestFn; balance: string; onPurchased: () => void;
}) {
  const {lang} = useLang();
  const heading = useId();
  const storageKey = `corgi_cart_confirmation:${accountId}`;
  const [cart, setCart] = useState<CartSnapshot | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [paid, setPaid] = useState<CartPayment | null>(null);
  const [pendingReceipt, setPendingReceipt] = useState<CartConfirmation | null>(() => readCartConfirmation(storageKey));
  const savedAtMount = useRef(pendingReceipt);
  const [checkingReceipt, setCheckingReceipt] = useState(Boolean(pendingReceipt));
  const locked = useRef(false);
  const generation = useRef(0);

  useEffect(() => {
    const saved = savedAtMount.current;
    if (!saved) return;
    let active = true;
    async function readReceipt(confirmation: CartConfirmation) {
      try {
        const receipt = await fetchCartReceipt(request, confirmation, accountId);
        if (!active) return;
        if (receipt?.ok) {
          forgetCartConfirmation(storageKey, confirmation);
          setPendingReceipt(null);
          setPaid(cartPayment(confirmation, receipt));
          return;
        }
        setError("Не удалось получить результат оплаты.");
      } catch {
        if (active) setError("Не удалось получить результат оплаты.");
      } finally {
        if (active) setCheckingReceipt(false);
      }
    }
    void readReceipt(saved);
    return () => { active = false; };
  }, [accountId, request, storageKey]);

  const tracking = paid && !paid.viewed && activeFulfillment.has(paid.fulfillmentStatus ?? "") ? paid : null;
  const {revision, amount, paymentId: trackedId} = tracking ?? {};
  useEffect(() => {
    if (!trackedId || !revision || !amount) return;
    const confirmation = {revision, amount};
    let active = true;
    let attempts = 0;
    let timer: ReturnType<typeof setTimeout>;
    async function refresh() {
      attempts += 1;
      try {
        const receipt = await fetchCartReceipt(request, confirmation, accountId);
        const status = receipt?.fulfillment_status;
        if (active && receipt?.ok && receipt.payment_id === trackedId &&
            (activeFulfillment.has(status) || finalFulfillment.has(status))) {
          setPaid(current => {
            if (!current || current.viewed || current.paymentId !== trackedId ||
                current.revision !== revision || current.fulfillmentStatus === status) return current;
            return cartPayment(confirmation, receipt);
          });
          if (finalFulfillment.has(status)) return;
        }
      } catch { /* an unavailable status does not undo the confirmed debit */ }
      if (active && attempts < fulfillmentPollLimit) timer = setTimeout(refresh, fulfillmentPollDelay);
    }
    timer = setTimeout(refresh, fulfillmentPollDelay);
    return () => { active = false; clearTimeout(timer); };
  }, [accountId, amount, request, revision, trackedId]);

  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setTimeout> | undefined;
    async function read() {
      const current = generation.current;
      try {
        const response = await request("/api/me/cart");
        if (!active || generation.current !== current || locked.current) return;
        setCart(response.cart ?? null);
        if (response.cart && !response.cart.price_review) timer = setTimeout(read, 5000);
      } catch {
        if (active && generation.current === current) timer = setTimeout(read, 15000);
      }
    }
    void read();
    return () => { active = false; clearTimeout(timer); };
  }, [request, balance, cartVersion]);

  const review = cart?.price_review?.revision === paid?.revision ? undefined : cart?.price_review;
  async function confirm() {
    const selected = pendingReceipt ?? review;
    if (!selected || locked.current || checkingReceipt) return;
    const submitted = {revision: selected.revision, amount: selected.amount};
    locked.current = true;
    generation.current += 1;
    setBusy(true);
    setError("");
    setPaid(null);
    rememberCartConfirmation(storageKey, submitted);
    try {
      const result = await request("/api/me/cart/confirm-price", {
        method: "POST",
        body: JSON.stringify({...submitted, account_id: accountId}),
      });
      if (!result?.ok) throw new Error("Не удалось подтвердить цену корзины.");
      forgetCartConfirmation(storageKey, submitted);
      setPendingReceipt(null);
      setPaid(cartPayment(submitted, result));
      setCart(null);
    } catch (failure) {
      const status = (failure as {status?: number} | null)?.status;
      if (!status || status >= 500) {
        setPendingReceipt(submitted);
        setError("Не удалось получить результат оплаты.");
        return;
      }
      forgetCartConfirmation(storageKey, submitted);
      setPendingReceipt(null);
      setError(failure instanceof Error ? failure.message : "Не удалось подтвердить цену корзины.");
      try {
        const response = await request("/api/me/cart");
        setCart(response.cart ?? null);
      } catch { /* retain the reviewed price when refresh is unavailable */ }
      return;
    } finally {
      locked.current = false;
      setBusy(false);
    }
    onPurchased();
  }

  // Once the live history is open it supersedes the older receipt snapshot.
  const receipt = paid?.viewed ? null : paid;
  const paymentId = receipt?.paymentId;
  if (!review && !pendingReceipt && !receipt && !error) return null;
  const label = (source: string) => translate(lang, source);
  return <section className="form-card stack" aria-labelledby={heading} aria-busy={busy || checkingReceipt}>
    <h3 id={heading}>{label("Отложенная корзина")}</h3>
    {review && !pendingReceipt && <p role="status">{label("Цена корзины изменилась. Проверьте сумму перед оплатой с баланса.")}</p>}
    {review && !pendingReceipt && <dl className="metrics">
      <div className="metric"><dt>{label("Сохранённая сумма")}</dt><dd>{cart?.amount} {review.currency}</dd></div>
      <div className="metric"><dt>{label("Новая сумма")}</dt><dd>{review.amount} {review.currency}</dd></div>
    </dl>}
    {checkingReceipt && <p role="status">{label("Проверяем статус оплаты…")}</p>}
    {(pendingReceipt || review) && <button type="button" className="btn-primary" disabled={busy || checkingReceipt} onClick={confirm}>
      {label(pendingReceipt ? "Повторить подтверждение оплаты" : "Подтвердить оплату с баланса")}
    </button>}
    {error && <p role="alert" className="workspace-alert error">{label(error)}</p>}
    {receipt && <>
      <p role="status">{label("Оплачено с баланса")}</p>
      <p aria-live="polite">{label(receipt.access)}</p>
      {paymentId && onOpenPayment && <button className="btn-ghost" type="button" onClick={() => {
        setPaid({...receipt, viewed: true});
        onOpenPayment(paymentId);
      }}>
        {label("Открыть платёж №{id} в истории").replace("{id}", String(paymentId))}
      </button>}
    </>}
  </section>;
}

/** Guest purchase by e-mail (guest_checkout.py): shown on the sign-in screen when enabled. */
export function GuestPurchase({request, onReady}: {request: RequestFn; onReady: () => void}) {
  const [email, setEmail] = useState("");
  const [consent, setConsent] = useState(false);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  async function start(e: React.FormEvent) {
    e.preventDefault(); setBusy(true); setError("");
    try {
      const invite = new URLSearchParams(location.search).get("invite") || undefined;
      await request("/api/auth/guest", {method: "POST", body: JSON.stringify({email: email.trim(), consent, invite})});
      onReady();
    } catch (err: any) { setError(err.message || "Не получилось"); } finally { setBusy(false); }
  }
  return <form className="form-card stack" onSubmit={start} aria-label="Покупка по email">
    <SectionBanner kind="guest" title="Покупка без регистрации" /><h3>Купить без Telegram</h3><p className="muted">Укажите почту — подписка и инструкции будут в кабинете, а письмо поможет задать пароль.</p>
    {error && <p className="workspace-alert" role="alert">{error}</p>}
    <label className="field">Email<input type="email" required maxLength={320} value={email} onChange={(e) => setEmail(e.target.value)}/></label>
    <label className="check"><input type="checkbox" checked={consent} onChange={(e) => setConsent(e.target.checked)}/> Принимаю условия публичной оферты</label>
    <button className="btn-primary" disabled={busy || !consent}>Продолжить к оплате</button></form>;
}

/** Report a screen to the activity timeline (activity_log.py); silent and best-effort. */
export function reportScreen(request: RequestFn, screen: string) {
  const surface = (window as any).Telegram?.WebApp?.initData ? "miniapp" : "cabinet";
  request("/api/me/activity", {method: "POST", body: JSON.stringify({surface, action: "screen", screen: screen.slice(0, 48)})}).catch(() => undefined);
}

/** Required channels (channel_gate.py): what to join before buying, with links. Hidden when nothing is missing. */
export function RequiredChannels({request}: {request: RequestFn}) {
  const [rows, setRows] = useState<{title: string; url: string}[]>([]);
  const load = () => request("/api/me/channels?scope=buy").then((r: any) => setRows(r.missing || [])).catch(() => setRows([]));
  useEffect(() => { load(); }, [request]);
  if (!rows.length) return null;
  return <section className="form-card" aria-label="Обязательные каналы"><SectionBanner kind="channels" title="Наш канал" />
    <h3>Подпишитесь на канал</h3><p className="muted">Покупка станет доступна после подписки.</p>
    <div className="btn-row">{rows.map(c => c.url
      ? <a key={c.title} className="btn-primary" href={c.url} target="_blank" rel="noreferrer">{c.title}</a>
      : <span key={c.title}>{c.title}</span>)}
      <button className="btn-ghost" onClick={load}>Я подписался</button></div></section>;
}
