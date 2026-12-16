import React, {useEffect, useState} from "react";
import {serverDate} from "./dates";
import {translate, useLang} from "./i18n";

/** v28.50 «Заморозка подписки»: пауза оплаченной подписки вместо отмены (отпуск, перерыв). */
type RequestFn = (path: string, options?: RequestInit) => Promise<any>;

const availableDays = (status: {max_days: number; days_left: number}) => Math.min(status.max_days, status.days_left);

const quotaReasons = [
  {pattern: /^До конца подписки меньше (?<days>\d+) дн\. — заморозка не нужна$/, source: "До конца подписки меньше {days} дн. — заморозка не нужна"},
  {pattern: /^Срок заморозки — от (?<min>\d+) до (?<max>\d+) дней$/, source: "Срок заморозки — от {min} до {max} дней"},
  {pattern: /^За год можно заморозить подписку не больше (?<limit>\d+) раз$/, source: "За год можно заморозить подписку не больше {limit} раз"},
  {pattern: /^Осталось дней заморозки в этом году: (?<days>\d+)$/, source: "Осталось дней заморозки в этом году: {days}"},
];

function freezeReason(source: string, label: (key: string) => string) {
  for (const {pattern, source: key} of quotaReasons) {
    const values = pattern.exec(source)?.groups;
    if (values) return label(key).replace(/\{(\w+)\}/g, (token, name) => values[name] ?? token);
  }
  return label(source);
}

export function FreezeSection({request, reload, subscriptionId}: {request: RequestFn; reload: () => Promise<void>; subscriptionId?: number}) {
  const {lang} = useLang();
  const label = (source: string) => translate(lang, source);
  const [s, setS] = useState<any>(null);
  const [days, setDays] = useState("7");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const query = subscriptionId ? `?subscription_id=${subscriptionId}` : "";
  const load = () => request(`/api/me/freeze${query}`).then(status => {
    setS(status);
    setDays(value => String(Math.min(Math.max(Number(value), status.min_days), availableDays(status))));
  }).catch(() => setS(null));
  useEffect(() => { load(); }, [request, subscriptionId]);
  if (!s || !s.enabled || (subscriptionId !== undefined && s.subscription_id !== subscriptionId)) return null;
  async function act(path: string, body: any) {
    setBusy(true); setError("");
    try { await request(path, {method: "POST", body: JSON.stringify(body)}); await load(); await reload(); }
    catch (e: any) { setError(e?.message || "Не удалось изменить состояние подписки."); }
    finally { setBusy(false); }
  }
  const prompt = label("Заморозить подписку на {days} дн.? VPN выключится до разморозки.").replace("{days}", days);
  const duration = Number(days);
  const validDuration = Number.isInteger(duration) && duration >= s.min_days && duration <= availableDays(s);
  if (s.frozen) return (
    <div className="workspace-form freeze-section">
      <h3>{label("Подписка заморожена")}</h3>
      <p>{label("VPN выключен до {date}. Оплаченные дни сохранены — срок подписки сдвинут на время заморозки.")
        .replace("{date}", s.frozen.until ? serverDate(s.frozen.until).toLocaleDateString(lang === "ru" ? "ru-RU" : lang) : "—")}</p>
      <div className="btn-row"><button className="btn-primary" disabled={busy} onClick={() => act("/api/me/freeze/thaw", {subscription_id: s.subscription_id})}>{label("Разморозить сейчас")}</button></div>
      <p className="section-sub">{label("При досрочной разморозке неиспользованные дни заморозки вычитаются из срока.")}</p>
      {error && <p className="error" role="alert">{freezeReason(error, label)}</p>}
    </div>
  );
  return (
    <div className="workspace-form freeze-section">
      <h3>{label("Заморозить подписку")}</h3>
      <p className="section-sub">{label("Уезжаете или делаете перерыв? Поставьте подписку на паузу: VPN выключится, а оплаченные дни сохранятся. В этом году можно ещё {days} дн. и {times} раз.")
        .replace("{days}", String(s.days_left)).replace("{times}", String(s.times_left))}</p>
      {s.reason ? <p className="section-sub">{freezeReason(s.reason, label)}</p> : <>
        <label className="field">{label("На сколько дней")}<input type="number" min={s.min_days} max={availableDays(s)} value={days} onChange={e => setDays(e.target.value)}/></label>
        <div className="btn-row"><button className="btn-ghost" disabled={busy || !validDuration} onClick={() => confirm(prompt) && act("/api/me/freeze", {days: duration, subscription_id: s.subscription_id})}>{label("Заморозить")}</button></div>
      </>}
      {error && <p className="error" role="alert">{freezeReason(error, label)}</p>}
    </div>
  );
}
