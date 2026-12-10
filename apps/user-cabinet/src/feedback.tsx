import React, {useEffect, useId, useRef, useState} from "react";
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
  const [sending, setSending] = useState(false);
  const [done, setDone] = useState("");
  const load = () => request("/api/me/feedback").then(setF).catch(() => setF(null));
  useEffect(() => { load(); }, [request]);
  async function send(path: string, body: any) {
    if (inFlight.current) return;
    inFlight.current = true;
    setSending(true);
    setDone("");
    try {
      await request(path, {method: "POST", body: JSON.stringify({...body, comment: comment.trim()})});
      setComment("");
      setDone("Спасибо за оценку!");
      await load();
    } catch (e: any) {
      setDone(e.message || "Не получилось сохранить оценку");
    } finally {
      inFlight.current = false;
      setSending(false);
    }
  }
  if (!f || (!f.tickets?.length && !f.nps)) return done ? <p role="status" className="section-sub">{label(done)}</p> : null;
  return (
    <div className="workspace-form feedback-prompt">
      {f.tickets?.slice(0, 2).map((t: any) => <div key={t.id}>
        <h3 id={`${promptId}-ticket-${t.id}`}>{label("Оцените ответ по обращению #{id}").replace("{id}", String(t.id))}</h3>
        <p className="section-sub" id={`${promptId}-subject-${t.id}`}>{t.subject}</p>
        <div className="btn-row rating-row" role="group"
          aria-labelledby={`${promptId}-ticket-${t.id}`}
          aria-describedby={`${promptId}-subject-${t.id}`}>
          {[1, 2, 3, 4, 5].map(s => <button type="button" disabled={sending} key={s} className="btn-ghost" aria-label={ratingLabel(s, 5)} onClick={() => send("/api/me/feedback/csat", {ticket_id: t.id, score: s})}>{"★".repeat(s)}</button>)}
        </div>
      </div>)}
      {f.nps && <div>
        <h3 id={`${promptId}-nps`}>{label("Порекомендуете нас другу?")}</h3>
        <p className="section-sub" id={`${promptId}-scale`}>{label("0 — точно нет, 10 — обязательно.")}</p>
        <div className="btn-row rating-row" role="group"
          aria-labelledby={`${promptId}-nps`}
          aria-describedby={`${promptId}-scale`}>
          {Array.from({length: 11}, (_, s) => <button type="button" disabled={sending} key={s} className="btn-ghost" aria-label={ratingLabel(s, 10)} onClick={() => send("/api/me/feedback/nps", {score: s})}>{s}</button>)}
        </div>
      </div>}
      <label className="field">{label("Комментарий (необязательно)")}<textarea disabled={sending} maxLength={1000} value={comment} onChange={e => setComment(e.target.value)}/></label>
      {done && <p role="status" className="section-sub">{label(done)}</p>}
    </div>
  );
}
