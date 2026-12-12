import React, {useId, useLayoutEffect, useRef, useState} from "react";

import {translate, useLang} from "./i18n";

const confirmationWords = {ru: "УДАЛИТЬ", en: "DELETE", uk: "ВИДАЛИТИ"};
const deletionMessages = new Map([
  ["Account is already anonymized", "Данные учётной записи уже обезличены"],
  ["Active subscription must expire before account deletion", "Удалить учётную запись можно после окончания действующей подписки"],
]);
const wordInstruction = "Чтобы удалить учётную запись, впишите слово";

type RequestFn = (path: string, options?: RequestInit) => Promise<any>;

/** The name of the saved file: «corgi-lusi-my-data-2026-11-15.json». */
export const exportName = (now = new Date()) => `corgi-lusi-my-data-${now.toISOString().slice(0, 10)}.json`;

/**
 * v28.159.0 (REQ-SHOP-0017): «Мои данные» — the customer downloads everything the shop keeps about them
 * (GET /api/me/privacy/export) and can delete the account (DELETE /api/me/privacy/account). Deletion asks for
 * the confirmation word shown for the selected language; the server refuses while a subscription is active or a purchase is not finished, and says why.
 */
export function MyData({request, onDeleted, save = saveFile}: {request: RequestFn; onDeleted: () => void; save?: (name: string, text: string) => void}) {
  const {lang} = useLang();
  const label = (source: string) => translate(lang, source);
  const requiredWord = confirmationWords[lang];
  const [busy, setBusy] = useState<"" | "export" | "delete">("");
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");
  const [confirming, setConfirming] = useState(false);
  const [word, setWord] = useState("");

  const wordInput = useRef<HTMLInputElement>(null);
  const deleteButton = useRef<HTMLButtonElement>(null);
  const wasConfirming = useRef(false);
  const warningId = useId();

  useLayoutEffect(() => {
    if (confirming) wordInput.current?.focus();
    else if (wasConfirming.current) deleteButton.current?.focus();
    wasConfirming.current = confirming;
  }, [confirming]);

  async function download() {
    setBusy("export"); setError(""); setStatus("");
    try {
      const data = await request("/api/me/privacy/export");
      save(exportName(), JSON.stringify(data, null, 2));
      setStatus("Файл с вашими данными сохранён");
    } catch (e: any) {
      setError(e.message || "Не удалось выгрузить данные");
    } finally { setBusy(""); }
  }

  async function remove() {
    if (word.trim() !== requiredWord) {
      setError(wordInstruction);
      wordInput.current?.focus();
      return;
    }
    setBusy("delete"); setError(""); setStatus("");
    try {
      await request("/api/me/privacy/account", {method: "DELETE"});
      onDeleted();
    } catch (e: any) {
      const reason = e?.message || "Не удалось удалить учётную запись";
      setError(deletionMessages.get(reason) ?? reason);
    } finally { setBusy(""); }
  }

  return <div className="form-card stack" data-my-data>
    <h3>{label("Мои данные")}</h3>
    <p className="section-sub">{label("Файл JSON со всем, что магазин хранит о вас: профиль и способы входа, подписки, платежи, обращения в поддержку, участие в розыгрышах и опросах.")}</p>
    <button type="button" className="btn-ghost" disabled={!!busy} onClick={download}>{label(busy === "export" ? "Готовим файл…" : "Скачать мои данные")}</button>
    {!confirming && <button ref={deleteButton} type="button" className="btn-ghost" disabled={!!busy} onClick={() => { setConfirming(true); setError(""); }}>{label("Удалить учётную запись")}</button>}
    {confirming && <div className="stack" data-delete-account>
      <p id={warningId} className="section-sub">{label("Способы входа, почта и имя будут стёрты, подписка в VPN отключена, войти снова будет нельзя. Платежи остаются в учёте магазина без ваших данных. Пока подписка действует или покупка не завершена, удаление не выполнится.")}</p>
      <label className="field">{label("Впишите")} <span translate="no">{requiredWord}</span><input ref={wordInput} aria-describedby={warningId} value={word} onChange={(e) => setWord(e.target.value)} autoComplete="off"/></label>
      <div className="btn-row">
        <button type="button" className="btn-primary" disabled={!!busy} onClick={remove}>{label(busy === "delete" ? "Удаляем…" : "Удалить навсегда")}</button>
        <button type="button" className="btn-ghost" disabled={!!busy} onClick={() => { setConfirming(false); setWord(""); setError(""); }}>{label("Отмена")}</button>
      </div>
    </div>}
    {status && <p className="section-sub" role="status">{label(status)}</p>}
    {error && <p className="section-sub" role="alert">{label(error)}{error === wordInstruction && <> <span translate="no">{requiredWord}</span></>}</p>}
  </div>;
}

function saveFile(name: string, text: string) {
  const url = URL.createObjectURL(new Blob([text], {type: "application/json"}));
  const link = document.createElement("a");
  link.href = url; link.download = name;
  document.body.appendChild(link); link.click(); link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
