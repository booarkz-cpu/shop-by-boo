import React, {useEffect, useId, useLayoutEffect, useRef, useState} from "react";
import {translate, useLang} from "./i18n";

/** v28.52 «Оценка поддержки и NPS»: звёзды под отвеченными обращениями и вопрос «порекомендуете ли нас». */
type RequestFn = (path: string, options?: RequestInit) => Promise<any>;

export function FeedbackPrompt({request}: {request: RequestFn}) {
  const {lang} = useLang();
  const promptId = useId();
  const label = (source: string) => translate(lang, source);
  const ratingLabel = (score: number, max: number) => label("Оценка {score} из {max}")
    .replace("{score}", String(score)).replace("{max}", String(max));
  const [f, setF] = useState<any>(null);
  const [comment, setComment] = useState("");
  const inFlight = useRef(false);
  const [sending, setSending] = useState<string | null>(null);
  const [notice, setNotice] = useState<{message: string; error: boolean} | null>(null);
  const confirmation = useRef<HTMLParagraphElement>(null);
  const focusFrom = useRef<HTMLButtonElement | null>(null);
  const load = () => request("/api/me/feedback").then(setF).catch(() => setF(null));
  useEffect(() => { load(); }, [request]);
  useLayoutEffect(() => {
    const button = focusFrom.current;
    focusFrom.current = null;
    if (button && (document.activeElement === button || document.activeElement === document.body)) {
      confirmation.current?.focus();
    }
  }, [notice]);
  async function send(path: string, body: any, button: HTMLButtonElement) {
    if (inFlight.current) return;
    inFlight.current = true;
    setSending(button.id);
    setNotice(null);
    try {
      await request(path, {method: "POST", body: JSON.stringify({...body, comment: comment.trim()})});
      if (document.activeElement === button) focusFrom.current = button;
      setComment("");
      setNotice({message: "Спасибо за оценку!", error: false});
      await load();
    } catch (error) {
      setNotice({message: error instanceof Error && error.message ? error.message : "Не получилось сохранить оценку", error: true});
    } finally {
      inFlight.current = false;
      setSending(null);
    }
  }
  const hasRatings = Boolean(f?.tickets?.length || f?.nps);
  if (!hasRatings && !notice) return null;
  function ratingButton(key: string, score: number, max: number, path: string, body: object) {
    const id = `${promptId}-${key}-${score}`;
    return <button type="button" id={id} key={score} className="btn-ghost"
      disabled={sending !== null && sending !== id} aria-disabled={sending === id || undefined}
      aria-label={ratingLabel(score, max)} onClick={e => void send(path, body, e.currentTarget)}>
      {max === 5 ? "★".repeat(score) : score}
    </button>;
  }
  return (
    <div className="workspace-form feedback-prompt">
      {f?.tickets?.slice(0, 2).map((t: any) => <div key={t.id}>
        <h3 id={`${promptId}-ticket-${t.id}`}>{label("Оцените ответ по обращению #{id}").replace("{id}", String(t.id))}</h3>
        <p className="section-sub" id={`${promptId}-subject-${t.id}`}>{t.subject}</p>
        <div className="btn-row rating-row" role="group"
          aria-labelledby={`${promptId}-ticket-${t.id}`}
          aria-describedby={`${promptId}-subject-${t.id}`}>
          {[1, 2, 3, 4, 5].map(s => ratingButton(`ticket-${t.id}`, s, 5, "/api/me/feedback/csat", {ticket_id: t.id, score: s}))}
        </div>
      </div>)}
      {f?.nps && <div>
        <h3 id={`${promptId}-nps`}>{label("Порекомендуете нас другу?")}</h3>
        <p className="section-sub" id={`${promptId}-scale`}>{label("0 — точно нет, 10 — обязательно.")}</p>
        <div className="btn-row rating-row" role="group"
          aria-labelledby={`${promptId}-nps`}
          aria-describedby={`${promptId}-scale`}>
          {Array.from({length: 11}, (_, s) => ratingButton("nps", s, 10, "/api/me/feedback/nps", {score: s}))}
        </div>
      </div>}
      {hasRatings && <label className="field">{label("Комментарий (необязательно)")}<textarea disabled={sending !== null} maxLength={1000} value={comment} onChange={e => setComment(e.target.value)}/></label>}
      {notice?.error
        ? <p role="alert" className="section-sub">{label(notice.message)}</p>
        : (notice || sending !== null) && <p ref={confirmation} role="status" tabIndex={-1} className="section-sub">
          {label(notice?.message ?? "Отправка…")}
        </p>}
    </div>
  );
}
