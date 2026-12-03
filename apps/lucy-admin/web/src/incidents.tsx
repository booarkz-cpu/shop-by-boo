import React, {useCallback, useEffect, useState, type FormEvent} from "react";
import {serverDate} from "../../../user-cabinet/src/dates";
import {SelectField} from "./components/select-field";
import {translate, useLang} from "./i18n";

const base = "/api/admin/v41/incidents";
const stages = ["detected", "acknowledged", "investigating", "mitigated", "resolved", "postmortem"] as const;
type Stage = typeof stages[number];
const stageNames: Record<Stage, string> = {
  detected: "Обнаружен", acknowledged: "Принят в работу", investigating: "Расследуется",
  mitigated: "Последствия смягчены", resolved: "Устранён", postmortem: "Разбор завершён",
};
const severityNames = {low: "Низкий", medium: "Средний", high: "Высокий", critical: "Критический"};
const fieldNames = {
  owner: "Ответственный", impact: "Влияние на работу сервиса", related_alerts: "Связанные оповещения", postmortem: "Разбор инцидента",
};
type Alert = {key: string; title?: string};
type Incident = {
  id: number; title: string; details: string; category: string; severity: keyof typeof severityNames;
  status: string; stage: Stage; owner: string; impact: string; created_at: string; revision: number;
};
type Detail = Incident & {
  related_alerts: Alert[]; postmortem: string;
  timeline: {stage: Stage; actor: string | null; at: string | null; action: string; changed_fields?: (keyof typeof fieldNames)[]}[];
};
type Request = (path: string, options?: RequestInit) => Promise<any>;
type Msg = (value: string) => string;
type WriteState = {busy: boolean; setBusy: (busy: boolean) => void};

function AlertKeys({value, onChange, request, msg}: {value: string[]; onChange: (value: string[]) => void; request: Request; msg: Msg}) {
  const [open, setOpen] = useState<Alert[]>([]);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  async function load() {
    setLoading(true);
    setMessage("");
    try {
      const alerts = (await request("/api/admin/ops/alerts")).open as Alert[];
      setOpen(alerts);
      if (!alerts.length) setMessage(msg("Открытых оповещений нет"));
    } catch (error) { setMessage(String((error as Error).message)); }
    finally { setLoading(false); }
  }
  return <div>
    <label>{msg("Ключи связанных оповещений, по одному в строке")}
      <textarea value={value.join("\n")} onChange={e => onChange(e.target.value.split("\n"))}/>
    </label>
    <button type="button" disabled={loading} onClick={load}>{msg("Показать открытые оповещения")}</button>
    {message && <p role="status">{message}</p>}
    {open.length > 0 && <ul>{open.map(alert => <li key={alert.key}>
      <button type="button" disabled={value.includes(alert.key)} onClick={() => onChange([...value.filter(Boolean), alert.key])}>
        <span translate="no">{alert.title || alert.key}</span>
      </button>
    </li>)}</ul>}
  </div>;
}

const cleanKeys = (values: string[]) => Array.from(new Set(values.map(value => value.trim()).filter(Boolean)));

function NewIncident({request, onCreated, msg, busy, setBusy}: {request: Request; onCreated: (id: number) => void; msg: Msg} & WriteState) {
  const [severity, setSeverity] = useState("high");
  const [category, setCategory] = useState("manual");
  const isPublic = category.trim() === "service";
  const [alerts, setAlerts] = useState<string[]>([]);
  const [error, setError] = useState("");
  async function create(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    const text = (key: string) => String(data.get(key) || "").trim();
    setBusy(true);
    setError("");
    try {
      const result = await request(base, {method: "POST", body: JSON.stringify({
        title: text("title"), details: text("details"), category: category.trim(), severity,
        ...(text("owner") ? {owner: text("owner")} : {}), impact: text("impact"), related_alerts: cleanKeys(alerts),
      })});
      onCreated(result.id);
    } catch (reason) { setError((reason as Error).message); }
    finally { setBusy(false); }
  }
  return <form className="card" onSubmit={create}>
    <h3>{msg("Новый инцидент")}</h3>
    <fieldset disabled={busy}>
      <label>{msg("Название инцидента")}<input name="title" required maxLength={255}/></label>
      <label>{msg("Категория")}<input name="category" required maxLength={64} value={category}
        onChange={e => setCategory(e.target.value)} aria-describedby={isPublic ? "service-incident-notice" : undefined}/></label>
      {isPublic && <p id="service-incident-notice" role="status">{msg("Название и описание инцидента категории service будут видны на публичной странице статуса.")}</p>}
      <label>{msg("Уровень серьёзности")}<SelectField aria-label={msg("Уровень серьёзности")} value={severity} onChange={e => setSeverity(e.target.value)}>
        {Object.entries(severityNames).map(([key, name]) => <option key={key} value={key}>{msg(name)}</option>)}
      </SelectField></label>
      <label>{msg("Описание инцидента")}<textarea name="details" maxLength={10000}/></label>
      <label>{msg("Ответственный")}<input name="owner"/></label>
      <label>{msg("Влияние на работу сервиса")}<textarea name="impact"/></label>
      <AlertKeys value={alerts} onChange={setAlerts} request={request} msg={msg}/>
      <button className="primary" type="submit">{msg("Зарегистрировать инцидент")}</button>
    </fieldset>
    {error && <p className="error" role="alert" translate="no">{error}</p>}
  </form>;
}

function RecordForm({detail, request, onSaved, reload, msg, busy, setBusy}: {
  detail: Detail; request: Request; onSaved: (detail: Detail) => void; reload: () => void; msg: Msg;
} & WriteState) {
  const [stage, setStage] = useState<Stage>(detail.stage);
  const [owner, setOwner] = useState(detail.owner || "");
  const [impact, setImpact] = useState(detail.impact || "");
  const [alerts, setAlerts] = useState(detail.related_alerts.map(alert => alert.key));
  const [postmortem, setPostmortem] = useState(detail.postmortem || "");
  const [action, setAction] = useState("");
  const [error, setError] = useState("");
  const [conflict, setConflict] = useState(false);
  const current = stages.indexOf(detail.stage);
  const changes: Record<string, unknown> = {};
  if (stage !== detail.stage) changes.stage = stage;
  if (owner.trim() !== (detail.owner || "")) changes.owner = owner.trim();
  if (impact.trim() !== (detail.impact || "")) changes.impact = impact.trim();
  if (postmortem.trim() !== (detail.postmortem || "")) changes.postmortem = postmortem.trim();
  if (action.trim()) changes.action = action.trim();
  const keys = cleanKeys(alerts);
  if (JSON.stringify(keys) !== JSON.stringify(detail.related_alerts.map(alert => alert.key))) changes.related_alerts = keys;
  async function save(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      onSaved(await request(`${base}/${detail.id}`, {method: "PATCH",
        body: JSON.stringify({expected_revision: detail.revision, ...changes})}));
    } catch (reason) {
      setError((reason as Error).message);
      setConflict((reason as {status?: number}).status === 409);
    } finally { setBusy(false); }
  }
  return <form className="card" onSubmit={save}>
    <h3>{msg("Обновить карточку инцидента")}</h3>
    <fieldset disabled={busy}>
      <label>{msg("Этап инцидента")}<SelectField aria-label={msg("Этап инцидента")} value={stage} onChange={e => setStage(e.target.value as Stage)}>
        {stages.slice(current, current + 2).map(value => <option key={value} value={value}>{msg(stageNames[value])}</option>)}
      </SelectField></label>
      <label>{msg("Ответственный")}<input value={owner} onChange={e => setOwner(e.target.value)}/></label>
      <label>{msg("Влияние на работу сервиса")}<textarea value={impact} onChange={e => setImpact(e.target.value)}/></label>
      <AlertKeys value={alerts} onChange={setAlerts} request={request} msg={msg}/>
      <label>{msg("Выполненное действие")}<textarea value={action} onChange={e => setAction(e.target.value)}/></label>
      <label>{msg("Разбор инцидента")}<textarea value={postmortem} required={stage === "postmortem"} onChange={e => setPostmortem(e.target.value)}/></label>
      <button type="submit" className="primary" disabled={conflict || !Object.keys(changes).length}>{msg("Сохранить изменения")}</button>
    </fieldset>
    {error && <p className="error" role="alert" translate="no">{error}</p>}
    {conflict && <button type="button" onClick={reload}>{msg("Загрузить актуальную карточку")}</button>}
  </form>;
}

function RecordView({id, request, onSaved, msg, busy, setBusy}: {
  id: number; request: Request; onSaved: (row: Incident) => void; msg: Msg;
} & WriteState) {
  const [detail, setDetail] = useState<Detail | null>(null);
  const [error, setError] = useState("");
  const [attempt, setAttempt] = useState(0);
  const {lang} = useLang();
  useEffect(() => {
    let active = true;
    setDetail(null);
    setError("");
    request(`${base}/${id}`).then((record: Detail) => {
      if (active) { setDetail(record); onSaved(record); }
    }).catch(reason => { if (active) setError(reason.message); });
    return () => { active = false; };
  }, [request, id, attempt, onSaved]);
  const reload = () => setAttempt(value => value + 1);
  if (error) return <div className="card"><p className="error" role="alert" translate="no">{error}</p><button onClick={reload}>{msg("Повторить загрузку")}</button></div>;
  if (!detail) return <p role="status">{msg("Загрузка…")}</p>;
  return <>
    <section className="card">
      <h3><span translate="no">#{detail.id} · {detail.title}</span></h3>
      <p>{msg(stageNames[detail.stage])} · {msg(severityNames[detail.severity])} · <span translate="no">{detail.category}</span></p>
      {detail.details && <p translate="no">{detail.details}</p>}
      <h4>{msg("Связанные оповещения")}</h4>
      {detail.related_alerts.length ? <ul>{detail.related_alerts.map(alert => <li key={alert.key} translate="no">
        {alert.title ? `${alert.title} (${alert.key})` : alert.key}
      </li>)}</ul> : <p>{msg("Связанных оповещений нет")}</p>}
      <h4>{msg("Хронология инцидента")}</h4>
      <ol>{detail.timeline.map((entry, i) => <li key={i}>
        {entry.at && <time dateTime={entry.at}>{serverDate(entry.at).toLocaleString(lang)}</time>} {msg(stageNames[entry.stage])}
        {entry.actor && <> · <span translate="no">{entry.actor}</span></>}
        {Boolean(entry.changed_fields?.length) && <p>{msg("Изменённые поля")} · {entry.changed_fields
          .filter(field => Object.hasOwn(fieldNames, field)).map(field => msg(fieldNames[field])).join(", ")}</p>}
        {entry.action && <p translate="no">{entry.action}</p>}
      </li>)}</ol>
    </section>
    <RecordForm key={detail.revision} detail={detail} request={request} msg={msg} reload={reload} busy={busy} setBusy={setBusy}
      onSaved={record => {setDetail(record); onSaved(record);}}/>
  </>;
}

export function Incidents({rows, request}: {rows: Incident[]; request: Request}) {
  const {lang} = useLang();
  const msg: Msg = value => translate(lang, value);
  const [busy, setBusy] = useState(false);
  const [selected, setSelected] = useState<number | "new" | null>(null);
  const [changed, setChanged] = useState<Map<number, Incident>>(new Map());
  const remember = useCallback((row: Incident) => setChanged(prior => new Map(prior).set(row.id, row)), []);
  const indexed = new Map(rows.map(row => [row.id, row]));
  for (const [id, row] of changed) {
    if (!indexed.has(id) || row.revision >= indexed.get(id).revision) indexed.set(id, row);
  }
  const items = Array.from(indexed.values()).sort((left, right) => right.id - left.id);
  if (selected !== null) return <div>
    <button type="button" disabled={busy} onClick={() => setSelected(null)}>{msg("К списку инцидентов")}</button>
    {selected === "new" ? <NewIncident request={request} onCreated={setSelected} msg={msg} busy={busy} setBusy={setBusy}/>
      : <RecordView key={selected} id={selected} request={request} onSaved={remember} msg={msg} busy={busy} setBusy={setBusy}/>}
  </div>;
  return <section className="card">
    <div className="toolbar"><h3>{msg("Центр инцидентов")}</h3>
      <button className="primary" onClick={() => setSelected("new")}>{msg("Создать инцидент")}</button>
    </div>
    {!items.length ? <p>{msg("Инцидентов нет")}</p> : <table className="table">
      <thead><tr>{["Название", "Этап инцидента", "Уровень серьёзности", "Ответственный", "Создан"].map(label => <th key={label}>{msg(label)}</th>)}</tr></thead>
      <tbody>{items.map(row => <tr key={row.id}>
        <td><button type="button" onClick={() => setSelected(row.id)} translate="no">#{row.id} · {row.title}</button></td>
        <td>{msg(stageNames[row.stage])}</td><td>{msg(severityNames[row.severity])}</td>
        <td>{row.owner ? <span translate="no">{row.owner}</span> : msg("Не назначен")}</td>
        <td>{serverDate(row.created_at).toLocaleString(lang)}</td>
      </tr>)}</tbody>
    </table>}
  </section>;
}
