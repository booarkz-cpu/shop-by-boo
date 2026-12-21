import React, {useEffect, useState} from "react";
import {useLang, type Lang} from "./i18n";

type Method = "sbp" | "card" | "all";
export type YooKassaCopy = {expires: number} & Partial<Record<Method, Record<Lang, string>>>;

export function YooKassaNote({copy, method}: {copy?: YooKassaCopy; method?: Method}) {
  const {lang} = useLang();
  const expires = (copy?.expires ?? 0) * 1000;
  const [expired, setExpired] = useState(0);
  useEffect(() => {
    const delay = expires - Date.now();
    if (!(delay > 0 && delay <= 900000)) return;
    const timer = setTimeout(() => setExpired(expires), delay);
    return () => clearTimeout(timer);
  }, [expires]);
  const remaining = expires - Date.now();
  if (!method || !(remaining > 0 && remaining <= 900000) || expired === expires) return null;
  const message = copy?.[method]?.[lang];
  return message ? <p className="section-sub yookassa-note" role="status" translate="no">{message}</p> : null;
}
