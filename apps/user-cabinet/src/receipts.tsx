import React, {useEffect, useRef, useState} from "react";
import {serverDate} from "./dates";
import {translate, useLang} from "./i18n";

type Receipt = {kind: string; created_at: string; amount: string; name: string; receipt_url?: string | null};
type Result = {status: "loading"} | {status: "error"} | {status: "ready"; rows: Receipt[]};
type Request = (path: string, options?: RequestInit) => Promise<any>;

/** Receipts of the customer's payments sent to the tax service (GET /api/me/receipts). */
export function MyReceipts({request}: {request: Request}) {
  const {lang} = useLang();
  const label = (source: string) => translate(lang, source);
  const [result, setResult] = useState<Result>({status: "loading"});
  const [attempt, setAttempt] = useState(0);
  const region = useRef<HTMLElement>(null);
  useEffect(() => {
    let current = true;
    setResult({status: "loading"});
    async function load() {
      try {
        const rows = await request("/api/me/receipts");
        if (current) setResult(Array.isArray(rows) ? {status: "ready", rows} : {status: "error"});
      } catch {
        if (current) setResult({status: "error"});
      }
    }
    void load();
    return () => { current = false; };
  }, [request, attempt]);
  if (result.status === "ready" && !result.rows.length && attempt === 0) return null;
  function retry(event: React.MouseEvent<HTMLButtonElement>) {
    if (document.activeElement === event.currentTarget) region.current?.focus();
    setAttempt(n => n + 1);
  }
  return <section ref={region} aria-label={label("Чеки")} tabIndex={-1}>
    {result.status === "loading" && <p role="status">{label("Загрузка чеков…")}</p>}
    {result.status === "error" && <div className="workspace-alert error">
      <p role="alert">{label("Не удалось загрузить чеки.")}</p>
      <button type="button" className="btn-ghost" onClick={retry}>{label("Повторить загрузку")}</button>
    </div>}
    {result.status === "ready" && (result.rows.length ? <div className="workspace-receipts" data-receipts>
      <h3>{label("Чеки")}</h3>
      <ul>{result.rows.map((r, i) => <li key={i}>
        <span>{serverDate(r.created_at).toLocaleDateString(lang)} · {label(r.kind === "refund" ? "возврат" : "оплата")} · {r.amount} ₽ · <span translate="no">{r.name}</span></span>{" "}
        {r.receipt_url ? <a href={r.receipt_url} target="_blank" rel="noreferrer">{label("Открыть чек")}</a> : <span className="muted">{label("чек отправлен на почту")}</span>}
      </li>)}</ul>
    </div> : <p role="status">{label("Чеков пока нет.")}</p>)}
  </section>;
}
