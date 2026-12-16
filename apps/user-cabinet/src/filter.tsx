import React, {useEffect, useRef, useState} from "react";
import {translate, useLang} from "./i18n";

/** v28.54 «Фильтр рекламы и детский режим» на подписке клиента. */
type RequestFn = (path: string, options?: RequestInit) => Promise<any>;
type FilterState = {
  enabled: boolean;
  mode: string | null;
  subscription_id: number;
  modes: {key: string; title: string}[];
};

export function FilterSection({request, subscriptionId: targetId}: {request: RequestFn; subscriptionId?: number}) {
  const {lang} = useLang();
  const label = (source: string) => translate(lang, source);
  const [f, setF] = useState<FilterState | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const saving = useRef(false);
  const query = targetId === undefined ? "" : `?subscription_id=${targetId}`;
  const load = () => request(`/api/me/filter${query}`).then(setF).catch(() => setF(null));
  useEffect(() => { load(); }, [request, query]);
  if (!f || !f.enabled || (targetId !== undefined && f.subscription_id !== targetId)) return null;
  const subscriptionId = f.subscription_id;
  const selectedMode = f.mode ?? "";

  async function choose(mode: string) {
    if (saving.current || mode === selectedMode) return;
    saving.current = true;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const confirmed = await request("/api/me/filter", {
        method: "PUT",
        body: JSON.stringify({mode, subscription_id: subscriptionId}),
      });
      if (confirmed?.ok !== true || (confirmed.mode !== null && typeof confirmed.mode !== "string")) {
        throw new Error("Не удалось изменить фильтр.");
      }
      setF(current => current?.subscription_id === subscriptionId ? {...current, mode: confirmed.mode} : current);
      setNotice("Фильтр сохранён.");
    } catch (error) {
      setError(error instanceof Error && error.message ? error.message : "Не удалось изменить фильтр.");
    } finally {
      saving.current = false;
      setBusy(false);
    }
  }
  return (
    <div className="workspace-form filter-section">
      <h3>{label("Фильтр")}</h3>
      <p className="section-sub">{label("Блокировка рекламы и трекеров или детский режим (без рекламы и сайтов для взрослых) работает на сервере — на всех ваших устройствах сразу.")}</p>
      <div className="btn-row" role="group" aria-label={label("Фильтр")} aria-busy={busy}>
        <button type="button" aria-pressed={!f.mode} className={!f.mode ? "btn-primary" : "btn-ghost"} aria-disabled={busy} onClick={() => choose("")}>{label("Без фильтра")}</button>
        {f.modes.map(m => <button type="button" key={m.key} aria-pressed={f.mode === m.key} className={f.mode === m.key ? "btn-primary" : "btn-ghost"} aria-disabled={busy} onClick={() => choose(m.key)}>{label(m.title)}</button>)}
      </div>
      {error && <p className="error" role="alert">{label(error)}</p>}
      {notice && <p role="status">{label(notice)}</p>}
    </div>
  );
}
