import React, {useEffect, useState} from "react";
import {serverDate} from "./dates";
import {translate, useLang} from "./i18n";

type Request = (path: string, options?: RequestInit) => Promise<any>;

/** Receipts of the customer's payments sent to the tax service (GET /api/me/receipts). */
export function MyReceipts({request}: {request: Request}) {
  const {lang} = useLang();
  const label = (source: string) => translate(lang, source);
  const [rows, setRows] = useState<any[] | null>(null);
  useEffect(() => { request("/api/me/receipts").then((r) => setRows(Array.isArray(r) ? r : [])).catch(() => setRows([])); }, [request]);
  if (!rows || rows.length === 0) return null;
  return <div className="workspace-receipts" data-receipts><h3>{label("Чеки")}</h3>
    <ul>{rows.map((r, i) => <li key={i}>
      <span>{serverDate(r.created_at).toLocaleDateString(lang)} · {label(r.kind === "refund" ? "возврат" : "оплата")} · {r.amount} ₽ · <span translate="no">{r.name}</span></span>{" "}
      {r.receipt_url ? <a href={r.receipt_url} target="_blank" rel="noreferrer">{label("Открыть чек")}</a> : <span className="muted">{label("чек отправлен на почту")}</span>}
    </li>)}</ul></div>;
}
