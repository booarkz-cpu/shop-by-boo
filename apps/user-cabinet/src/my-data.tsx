import {useId, useLayoutEffect, useRef, useState} from "react";
import {ExportPayload, exportAccount, removeAccount} from "./api";
import {T, useI18n} from "./i18n";

type ExportState = "idle" | "busy" | "done" | "error";

const confirmationWords = {ru: "УДАЛИТЬ", en: "DELETE", uk: "ВИДАЛИТИ"};
const deletionMessages = new Map([
  ["Account is already anonymized", "Данные учётной записи уже обезличены"],
  ["Active subscription must expire before account deletion", "Удалить учётную запись можно после окончания действующей подписки"],
  ["Support history transfer must be finished first", "Сначала завершите перенос истории поддержки"],
  ["Purchases and gifts must be settled first", "Сначала завершите обработку покупок и подарков"],
  ["Partner settlements must be finished first", "Сначала завершите партнёрские расчёты и выплаты"],
  ["Remote VPN subscription could not be revoked", "Не удалось отключить удалённую VPN-подписку; удаление аккаунта остановлено"],
]);

export default function MyData({token, onDeleted}: {token: string; onDeleted: () => void}) {
  const {locale, t} = useI18n();
  const titleId = useId();
  const descriptionId = useId();
  const [state, setState] = useState<ExportState>("idle");
  const [error, setError] = useState("");
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [confirmation, setConfirmation] = useState("");
  const [deleting, setDeleting] = useState(false);
  const deleteTriggerRef = useRef<HTMLButtonElement>(null);
  const dialogRef = useRef<HTMLDivElement>(null);
  const cancelRef = useRef<HTMLButtonElement>(null);
  const confirmRef = useRef<HTMLButtonElement>(null);
  const confirmationInputRef = useRef<HTMLInputElement>(null);
  const confirmationWord = confirmationWords[locale];
  const wordInstruction = "Чтобы удалить учётную запись, впишите слово";
  const exportLabels: Record<ExportState, string> = {
    idle: "Экспортировать мои данные (JSON)",
    busy: "Готовим архив…",
    done: "Архив скачан. Экспортировать ещё раз",
    error: "Повторить экспорт",
  };
  const statusLabel = {idle: "", busy: "Формируем архив на сервере", done: "Архив готов и скачан", error: "Экспорт не удался"}[state];

  useLayoutEffect(() => {
    if (!confirmOpen) return;
    confirmationInputRef.current?.focus();
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape" && !deleting) {
        e.preventDefault();
        setConfirmOpen(false);
        return;
      }
      if (e.key !== "Tab") return;
      const first = deleting ? cancelRef.current : confirmationInputRef.current;
      const last = deleting ? confirmRef.current : cancelRef.current;
      if (!first || !last) return;
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }
    document.addEventListener("keydown", onKeyDown);
    return () => document.removeEventListener("keydown", onKeyDown);
  }, [confirmOpen, deleting]);

  useLayoutEffect(() => {
    if (!confirmOpen) deleteTriggerRef.current?.focus();
  }, [confirmOpen]);

  useLayoutEffect(() => {
    if (error && confirmOpen) confirmationInputRef.current?.focus();
  }, [confirmOpen, error]);

  async function doExport() {
    setState("busy"); setError("");
    try {
      const data: ExportPayload = await exportAccount(token);
      const url = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type: "application/json"}));
      const a = document.createElement("a");
      a.href = url;
      a.download = `lusi-data-${new Date().toISOString().slice(0, 10)}.json`;
      a.click();
      URL.revokeObjectURL(url);
      setState("done");
    } catch (e: any) {
      setState("error");
      setError(e?.message || "Не удалось экспортировать данные");
    }
  }

  async function doDelete() {
    if (deleting) return;
    if (confirmation !== confirmationWord) { setError(`${wordInstruction} ${confirmationWord}`); return; }
    setDeleting(true); setError("");
    try {
      await removeAccount(token);
      onDeleted();
    } catch (e: any) {
      const reason = e?.message || "Не удалось удалить учётную запись";
      setError(deletionMessages.get(reason) ?? reason);
      setDeleting(false);
    }
  }

  return <section className="space-y-4 rounded-xl border border-white/10 bg-[#17171c] p-4">
    <h2 className="text-base font-medium"><T>Мои данные</T></h2>
    <p className="text-xs leading-5 text-white/45"><T>Здесь можно получить копию своих данных или удалить учётную запись. Удаление необратимо.</T></p>
    <button className="min-h-[48px] w-full rounded-lg bg-white/10 px-4 text-sm font-medium disabled:opacity-40" onClick={doExport} disabled={state === "busy"} aria-busy={state === "busy"}>{t(exportLabels[state])}</button>
    <p className="min-h-4 text-xs text-white/50" role="status" aria-live="polite">{t(statusLabel)}</p>
    {error && !confirmOpen && <p role="alert" className="text-xs leading-5 text-rose-300"><T>{error}</T></p>}
    <button ref={deleteTriggerRef} className="min-h-[48px] w-full rounded-lg border border-rose-300/40 px-4 text-sm font-medium text-rose-200 disabled:opacity-40" disabled={deleting} onClick={() => { setConfirmation(""); setError(""); setConfirmOpen(true); }}><T>Удалить учётную запись</T></button>
    {confirmOpen && <div className="fixed inset-0 z-50 grid place-items-center bg-black/75 p-4" onClick={() => !deleting && setConfirmOpen(false)}>
      <div ref={dialogRef} className="w-full max-w-sm rounded-2xl border border-white/15 bg-[#202026] p-5 shadow-2xl" role="dialog" aria-modal="true" aria-labelledby={titleId} aria-describedby={descriptionId} onClick={e => e.stopPropagation()}>
        <h3 id={titleId} className="text-lg font-semibold"><T>Удалить учётную запись?</T></h3>
        <p id={descriptionId} className="mt-3 text-sm leading-6 text-white/60"><T>Данные будут обезличены, а активная VPN-подписка отключена. Это действие нельзя отменить.</T></p>
        <label className="mt-4 block text-xs text-white/55"><T>Чтобы удалить учётную запись, впишите слово</T> <strong className="text-white">{confirmationWord}</strong>
          <input ref={confirmationInputRef} className="mt-2 min-h-[48px] w-full rounded-lg border border-white/20 bg-black/25 px-3 text-base text-white" autoFocus value={confirmation} disabled={deleting} onChange={e => setConfirmation(e.target.value)} onKeyDown={e => { if (e.key === "Enter") doDelete(); }} />
        </label>
        {error && <p role="alert" className="mt-3 text-xs leading-5 text-rose-300"><T>{error}</T></p>}
        <div className="mt-5 grid grid-cols-2 gap-2">
          <button ref={cancelRef} className="min-h-[48px] rounded-lg bg-white/10 text-sm font-medium disabled:opacity-40" disabled={deleting} onClick={() => setConfirmOpen(false)}><T>Отмена</T></button>
          <button ref={confirmRef} className="min-h-[48px] rounded-lg bg-rose-300 text-sm font-semibold text-rose-950 disabled:opacity-40" disabled={deleting} aria-busy={deleting} onClick={doDelete}>{deleting ? t("Удаляем…") : t("Удалить безвозвратно")}</button>
        </div>
      </div>
    </div>}
  </section>;
}
