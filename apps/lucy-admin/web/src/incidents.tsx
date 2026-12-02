import React, {useEffect, useRef, useState} from "react";
import {SelectField} from "./components/select-field";
import {StatusBadge, type Tone} from "./components/ui/status";
import {translate, useLang} from "./i18n";
import "./incidents.css";

type Requester = (path: string, options?: RequestInit) => Promise<any>;
type Owner = {id: number; label: string; active?: boolean};
type Incident = {
  id: number; title: string; category: string; severity: string; details: string | null;
  status: string; phase: string; phase_inferred: boolean; owner: Owner | null; impact: string | null;
  version: number; state_token: string; created_at: string; resolved_at: string | null;
  updated_at: string | null; allowed_transitions: string[]; postmortem_state: string;
};
type Entry = {id: number; version: number; kind: string; recorded_at: string;
  actor: {kind: string; id: number | null; label: string}; data: Record<string, any>};
type Link = {id: number; kind: string; source_ref: string; label: string;
  snapshot: Record<string, any>; source_available: boolean; created_at: string};
type Detail = Incident & {postmortem: string | null; timeline: Entry[];
  timeline_next_before_id: number | null; linked_alerts: Link[]; actions: Link[]};
type Metadata = {phases: string[]; severities: string[]; owners: Owner[];
  link_kinds: string[]; current_admin_id: number};
type Draft = {title: string; category: string; severity: string; details: string;
  owner_admin_id: number | null; impact: string};
type DraftKey = keyof Draft;

const BASE = "/api/admin/v41/incidents";
const PHASES: Record<string, string> = {detected: "Обнаружен", acknowledged: "Принят в работу",
  investigating: "Расследуется", mitigated: "Влияние снижено", resolved: "Устранён", postmortem: "Разбор инцидента"};
const TRANSITIONS: Record<string, string> = {acknowledged: "Принять в работу", investigating: "Начать расследование",
  mitigated: "Подтвердить снижение влияния", resolved: "Подтвердить устранение", postmortem: "Начать разбор"};
const SEVERITIES: Record<string, string> = {low: "Низкий", medium: "Средний", high: "Высокий", critical: "Критический"};
const FIELDS: Record<string, string> = {title: "Название инцидента", severity: "Уровень серьёзности",
  details: "Описание инцидента", owner_admin_id: "Владелец инцидента", impact: "Влияние на сервис"};
const KINDS: Record<string, string> = {created: "Создание", phase_changed: "Переход стадии",
  metadata_changed: "Изменение карточки", note_added: "Внутренняя заметка", postmortem_saved: "Разбор сохранён",
  link_added: "Запись связана с инцидентом", link_removed: "Связь удалена", legacy_status_observed: "Наблюдение прежнего статуса"};
const SOURCES: Record<string, string> = {ops_alert: "Операционное оповещение", job: "Задание", audit_action: "Действие в аудите"};
const emptyDraft = (): Draft => ({title: "", category: "manual", severity: "high", details: "", owner_admin_id: null, impact: ""});
const draftOf = (record: Incident): Draft => ({title: record.title, category: record.category, severity: record.severity,
  details: record.details || "", owner_admin_id: record.owner?.id ?? null, impact: record.impact || ""});
const text = (value: unknown) => value == null || value === "" ? "—" : typeof value === "object" ? JSON.stringify(value) : String(value);
const phaseTone = (phase: string): Tone => phase === "resolved" || phase === "postmortem" ? "ok" : phase in PHASES ? "warn" : "idle";

function isDetail(value: any): value is Detail {
  return value && Number.isInteger(value.id) && Number.isInteger(value.version) && value.version > 0 &&
    typeof value.state_token === "string" && /^[a-f0-9]{64}$/.test(value.state_token) &&
    Array.isArray(value.timeline) && Array.isArray(value.allowed_transitions) &&
    Array.isArray(value.linked_alerts) && Array.isArray(value.actions);
}

export function IncidentCenter({request, initialRows, refreshToken = 0, onUnauthorized}: {
  request: Requester; initialRows: Incident[]; refreshToken?: number; onUnauthorized: () => void;
}) {
  const {lang} = useLang();
  const tr = (value: string) => translate(lang, value);
  const [rows, setRows] = useState(initialRows);
  const [metadata, setMetadata] = useState<Metadata | null>(null);
  const [metadataError, setMetadataError] = useState("");
  const [detail, setDetail] = useState<Detail | null>(null);
  const [creating, setCreating] = useState(false);
  const [draft, setDraft] = useState<Draft>(emptyDraft);
  const [metadataDirty, setMetadataDirty] = useState(false);
  const [note, setNote] = useState("");
  const [transitionNote, setTransitionNote] = useState("");
  const [postmortem, setPostmortem] = useState("");
  const [linkKind, setLinkKind] = useState("ops_alert");
  const [linkRef, setLinkRef] = useState("");
  const [filter, setFilter] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [conflict, setConflict] = useState(false);
  const mounted = useRef(false);
  const busyRef = useRef(false);
  const epoch = useRef(0);
  const metadataEpoch = useRef(0);
  const detailRef = useRef<Detail | null>(null);
  const pendingConfirmedId = useRef<number | null>(null);
  const draftRef = useRef<Draft>(draft);
  const baseline = useRef<Draft>(draft);
  const postmortemRef = useRef("");
  const postmortemBaseline = useRef("");
  const dirtyFields = useRef(new Set<DraftKey>());
  // An unconfirmed intention retains its exact key AND original preconditions,
  // including across read-only refreshes. Changed user payload is a new intent;
  // a definite 409 clears the old attempt before an explicit reconfirmation.
  const operations = useRef(new Map<string, {key: string; data: Record<string, unknown>}>());
  const previousRefresh = useRef(refreshToken);

  useEffect(() => {mounted.current = true; return () => {mounted.current = false; epoch.current++; metadataEpoch.current++;};}, []);
  useEffect(() => {setRows(initialRows);}, [initialRows]);

  async function call(path: string, options: RequestInit = {}, current: () => boolean = () => true) {
    const requestEpoch = epoch.current;
    try {
      return await request(path, {...options, headers: {...Object.fromEntries(new Headers(options.headers)), "Accept-Language": lang}});
    } catch (failure: any) {
      // Fetches can finish after navigation, a new sign-in, StrictMode cleanup,
      // or a newer metadata request. Only the current view may expire auth.
      if (failure?.status === 401 && mounted.current && requestEpoch === epoch.current && current()) onUnauthorized();
      throw failure;
    }
  }

  async function loadMetadata() {
    const number = ++metadataEpoch.current;
    setMetadataError("");
    try {
      const value = await call(`${BASE}/metadata`, {}, () => number === metadataEpoch.current);
      if (!Array.isArray(value?.phases) || !Array.isArray(value?.owners) || !Array.isArray(value?.severities) || !Array.isArray(value?.link_kinds))
        throw Error(tr("Сервер вернул неполные данные инцидента"));
      if (mounted.current && number === metadataEpoch.current) setMetadata(value);
    } catch (failure: any) {
      if (mounted.current && number === metadataEpoch.current) setMetadataError(failure.message);
    }
  }

  useEffect(() => {void loadMetadata();}, [lang, request]);
  useEffect(() => {
    if (previousRefresh.current !== refreshToken) {previousRefresh.current = refreshToken; void refresh();}
  }, [refreshToken]);

  function setWorking(value: boolean) {busyRef.current = value; setBusy(value);}
  function rememberDraft(value: Draft) {
    draftRef.current = value;
    dirtyFields.current = new Set((Object.keys(value) as DraftKey[]).filter(key => value[key] !== baseline.current[key]));
    setDraft(value);
    setMetadataDirty(dirtyFields.current.size > 0);
  }
  function edit<K extends DraftKey>(key: K, value: Draft[K]) {rememberDraft({...draftRef.current, [key]: value}); setMessage("");}
  function editPostmortem(value: string) {postmortemRef.current = value; setPostmortem(value); setMessage("");}
  function applyDetail(value: Detail, replaceDraft: boolean, replaceReport = false) {
    const preserveReport = !replaceReport && postmortemRef.current !== postmortemBaseline.current;
    const next = draftOf(value);
    const retained = replaceDraft ? {} : Object.fromEntries([...dirtyFields.current].map(key => [key, draftRef.current[key]]));
    baseline.current = next;
    rememberDraft({...next, ...retained});
    postmortemBaseline.current = value.postmortem || "";
    if (!preserveReport) {postmortemRef.current = postmortemBaseline.current; setPostmortem(postmortemRef.current);}
    detailRef.current = value;
    pendingConfirmedId.current = null;
    setDetail(value);
    setCreating(false);
    setRows(current => [value, ...current.filter(row => row.id !== value.id)].sort((a, b) => b.id - a.id).slice(0, 100));
  }
  const hasDraft = metadataDirty || !!note || !!transitionNote || !!linkRef || postmortem !== postmortemBaseline.current;
  function mayLeave() {return !hasDraft || window.confirm(tr("Отменить несохранённые изменения?"));}
  function clearAuxiliaryDrafts() {setNote(""); setTransitionNote(""); setLinkRef(""); operations.current.clear();}

  function createNew() {
    if (busyRef.current || !mayLeave()) return;
    epoch.current++;
    const blank = emptyDraft();
    baseline.current = blank;
    rememberDraft(blank);
    detailRef.current = null;
    pendingConfirmedId.current = null;
    setDetail(null);
    postmortemRef.current = "";
    postmortemBaseline.current = "";
    setPostmortem("");
    clearAuxiliaryDrafts();
    setCreating(true);
    setError(""); setMessage(""); setConflict(false);
  }

  async function choose(id: number) {
    if (busyRef.current || !mayLeave()) return;
    const number = ++epoch.current;
    setWorking(true); setError(""); setMessage("");
    try {
      const value = await call(`${BASE}/${id}`);
      if (!isDetail(value)) throw Error(tr("Сервер вернул неполные данные инцидента"));
      if (mounted.current && number === epoch.current) {applyDetail(value, true, true); clearAuxiliaryDrafts(); setConflict(false);}
    } catch (failure: any) {
      if (mounted.current && number === epoch.current) setError(failure.message);
    } finally {if (mounted.current && number === epoch.current) setWorking(false);}
  }

  async function refresh() {
    if (busyRef.current) return;
    const number = ++epoch.current;
    const id = pendingConfirmedId.current || detailRef.current?.id;
    setWorking(true); setError(""); setMessage("");
    try {
      const [nextRows, nextDetail] = await Promise.all([call(BASE), id ? call(`${BASE}/${id}`) : Promise.resolve(null)]);
      if (!Array.isArray(nextRows) || (id && !isDetail(nextDetail))) throw Error(tr("Сервер вернул неполные данные инцидента"));
      if (mounted.current && number === epoch.current) {
        setRows(nextRows);
        if (nextDetail) applyDetail(nextDetail, false);
        setConflict(false);
        setMessage(tr("Актуальное состояние загружено. Черновик сохранён; проверьте его перед отправкой."));
      }
    } catch (failure: any) {
      if (mounted.current && number === epoch.current) setError(failure.message);
    } finally {if (mounted.current && number === epoch.current) setWorking(false);}
  }

  async function mutate(path: string, method: string, payload: Record<string, unknown>, success: string,
    clear: "metadata" | "note" | "transition" | "postmortem" | "link" | "none" = "none", isCreate = false) {
    if (busyRef.current || conflict || !metadata || (!isCreate && !detailRef.current)) return;
    const current = detailRef.current;
    const fingerprint = JSON.stringify({path, method, payload});
    let attempt = operations.current.get(fingerprint);
    if (!attempt) {
      // Confirming a different command replaces the pending intention. Retain
      // only one attempt, not old keys that could absorb a future new action.
      operations.current.clear();
      attempt = {key: crypto.randomUUID(), data: {...payload, ...(!isCreate && current ? {
        expected_version: current.version, expected_state_token: current.state_token,
      } : {})}};
      operations.current.set(fingerprint, attempt);
    }
    const {key, data} = attempt;
    const number = epoch.current;
    setWorking(true); setError(""); setMessage("");
    try {
      const result = await call(path, {method, body: JSON.stringify({...data, operation_key: key})});
      if (result?.ok !== true || !isDetail(result.incident)) throw Error(tr("Сервер вернул неполные данные инцидента"));
      operations.current.delete(fingerprint);
      if (!mounted.current || number !== epoch.current) return;
      // The write is acknowledged even if reading current state later fails.
      // Consume only the submitted draft; never leave it ready for an accidental
      // new-key repeat after refresh. Other, unsent drafts remain untouched.
      if (clear === "note") setNote("");
      if (clear === "transition") setTransitionNote("");
      if (clear === "link") setLinkRef("");
      if (clear === "metadata" || isCreate) {
        const accepted = draftOf(result.incident);
        const keys = (Object.keys(payload) as DraftKey[]).filter(field => field in accepted);
        const consumed = Object.fromEntries(keys.map(field => [field, accepted[field]]));
        baseline.current = {...baseline.current, ...consumed};
        rememberDraft({...draftRef.current, ...consumed});
      }
      if (clear === "postmortem") {
        postmortemBaseline.current = result.incident.postmortem || "";
        postmortemRef.current = postmortemBaseline.current;
        setPostmortem(postmortemRef.current);
      }
      let confirmed = result.incident;
      if (result.replayed) {
        // A replay contains the immutable original result. It may predate another
        // administrator's accepted write, so obtain current state before editing.
        try {
          confirmed = await call(`${BASE}/${confirmed.id}`);
          if (!isDetail(confirmed)) throw Error(tr("Сервер вернул неполные данные инцидента"));
        } catch (failure: any) {
          if (mounted.current && number === epoch.current) {
            pendingConfirmedId.current = result.incident.id;
            setCreating(false);
            setMessage(tr("Запрос уже выполнен. Обновите карточку, чтобы увидеть актуальное состояние."));
            setError(failure.message); setConflict(true);
          }
          return;
        }
      }
      if (!mounted.current || number !== epoch.current) return;
      applyDetail(confirmed, isCreate || clear === "metadata", isCreate);
      setConflict(false);
      setMessage(tr(success));
    } catch (failure: any) {
      if (!mounted.current || number !== epoch.current) return;
      if (failure?.status === 409) {
        operations.current.delete(fingerprint);
        setConflict(true);
        setError(`${failure.message} ${tr("Инцидент изменён другим действием. Черновик сохранён. Обновите состояние перед повторной отправкой.")}`);
      } else {
        if (failure?.status && failure.status < 500) operations.current.delete(fingerprint);
        setError(`${failure.message}${!failure?.status || failure.status >= 500 ? ` ${tr("Не удалось подтвердить изменение. Повторная отправка того же запроса безопасна.")}` : ""}`);
      }
    } finally {if (mounted.current && number === epoch.current) setWorking(false);}
  }

  async function saveMetadata(event: React.FormEvent) {
    event.preventDefault();
    if (creating) return mutate(BASE, "POST", draft, "Инцидент создан", "metadata", true);
    const patch = Object.fromEntries([...dirtyFields.current].filter(key => key !== "category").map(key => [key, draftRef.current[key]]));
    if (detail && Object.keys(patch).length) await mutate(`${BASE}/${detail.id}`, "PUT", patch, "Карточка сохранена", "metadata");
  }

  async function moreHistory() {
    const current = detailRef.current;
    if (!current?.timeline_next_before_id || busyRef.current) return;
    const number = epoch.current;
    setWorking(true); setError("");
    try {
      const value = await call(`${BASE}/${current.id}?before_id=${current.timeline_next_before_id}`);
      if (!isDetail(value)) throw Error(tr("Сервер вернул неполные данные инцидента"));
      if (mounted.current && number === epoch.current) {
        const seen = new Set(current.timeline.map(item => item.id));
        const next = {...current, timeline: [...current.timeline, ...value.timeline.filter(item => !seen.has(item.id))],
          timeline_next_before_id: value.timeline_next_before_id};
        detailRef.current = next; setDetail(next);
      }
    } catch (failure: any) {if (mounted.current && number === epoch.current) setError(failure.message);}
    finally {if (mounted.current && number === epoch.current) setWorking(false);}
  }

  function date(value: string | null) {
    if (!value) return "—";
    const parsed = new Date(/(?:Z|[+-]\d\d:\d\d)$/.test(value) ? value : value + "Z");
    return Number.isNaN(parsed.valueOf()) ? value : parsed.toLocaleString(lang === "en" ? "en-GB" : "ru-RU");
  }
  const phaseLabel = (phase: string) => tr(PHASES[phase] || "Неизвестная стадия");
  const writeDisabled = busy || conflict || !metadata;
  const availableOwners = [...(metadata?.owners || [])];
  if (detail?.owner && !availableOwners.some(owner => owner.id === detail.owner!.id)) availableOwners.push(detail.owner);

  function linkedRecords(items: Link[], title: string) {
    return <section aria-label={tr(title)}><h4>{tr(title)}</h4>
      {!items.length ? <p className="muted">{tr("Связанных записей пока нет")}</p> : <ul className="incident-links">{items.map(link =>
        <li className="incident-link" key={link.id} data-incident-link={link.id}>
          <strong translate="no">{link.label}</strong><p>{tr(SOURCES[link.kind] || link.kind)} · <code translate="no">{link.source_ref}</code></p>
          <p>{tr("Время привязки")}: <time dateTime={link.created_at}>{date(link.created_at)}</time></p>
          {!link.source_available && <p>{tr("Текущее состояние источника недоступно; сохранена историческая ссылка.")}</p>}
          {link.snapshot.status && <p>{tr("Сохранённое состояние")}: <span translate="no">{text(link.snapshot.status)}</span></p>}
          <button type="button" disabled={writeDisabled} onClick={() => mutate(`${BASE}/${detail!.id}/links/${link.id}/remove`, "POST", {}, "Связь удалена")}>{tr("Удалить связь")}</button>
        </li>)}</ul>}
    </section>;
  }

  function timelineContent(entry: Entry) {
    const data = entry.data || {};
    if (entry.kind === "phase_changed") return <><p>{phaseLabel(data.from)} → {phaseLabel(data.to)}</p>{data.note && <p translate="no">{data.note}</p>}</>;
    if (entry.kind === "created") return <p>{phaseLabel(data.phase)}</p>;
    if (entry.kind === "note_added") return <p translate="no">{data.note}</p>;
    if (entry.kind === "metadata_changed") return <ul>{Object.entries(data.changes || {}).map(([field, change]: [string, any]) => <li key={field}>{tr(FIELDS[field] || field)}: <span translate="no">{text(change.before)} → {text(change.after)}</span></li>)}</ul>;
    if (entry.kind === "postmortem_saved") return <details><summary>{tr("Текст разбора")}</summary><p translate="no">{text(data.after)}</p></details>;
    if (entry.kind === "link_added" || entry.kind === "link_removed") return <p translate="no">{text(data.label)} · {text(data.source_ref)}</p>;
    return <p translate="no">{Object.entries(data).map(([key, value]) => `${key}: ${text(value)}`).join(" · ")}</p>;
  }

  return <section className="incident-center" aria-label={tr("Центр инцидентов")} aria-busy={busy}>
    <div className="incident-toolbar"><h2>{tr("Центр инцидентов")}</h2><div className="incident-actions">
      <button type="button" disabled={busy} onClick={refresh}>{tr("Обновить инциденты")}</button>
      <button type="button" className="primary" disabled={busy || !metadata} onClick={createNew}>{tr("Создать инцидент")}</button>
    </div></div>
    {metadataError && <div className="incident-notice error" role="alert">{metadataError}<button type="button" onClick={loadMetadata}>{tr("Повторить загрузку")}</button></div>}
    {error && <div className="incident-notice error" role="alert">{error}</div>}
    {message && <p className="incident-notice" role="status">{message}</p>}
    {conflict && <button type="button" disabled={busy} onClick={refresh}>{tr("Обновить состояние, сохранив черновик")}</button>}
    <div className="incident-layout">
      <aside className="card" aria-label={tr("Инциденты")}>
        <label>{tr("Стадия инцидента")}<SelectField aria-label={tr("Фильтр по стадии")} value={filter} onChange={event => setFilter(event.target.value)}>
          <option value="">{tr("Все стадии")}</option>{(metadata?.phases || []).map(phase => <option key={phase} value={phase}>{phaseLabel(phase)}</option>)}
        </SelectField></label>
        <p className="muted">{tr("Показаны последние инциденты")}: {rows.length}</p>
        <div className="incident-list">{rows.filter(record => !filter || record.phase === filter).map(record =>
          <button type="button" key={record.id} disabled={busy} aria-current={detail?.id === record.id ? "true" : undefined} onClick={() => choose(record.id)} data-incident-id={record.id}>
            <span className="incident-list-title" translate="no">#{record.id} · {record.title}</span>
            <span className="incident-list-meta">{phaseLabel(record.phase)} · {tr(SEVERITIES[record.severity] || record.severity)}</span>
            <span className="incident-list-meta" translate="no">{record.owner?.label || tr("Не назначен")}</span>
          </button>)}</div>
        {!rows.length && <p className="incident-empty">{tr("Инцидентов пока нет")}</p>}
      </aside>
      <div className="incident-detail">
        {!creating && !detail ? <div className="card incident-empty">{busy ? tr("Загрузка карточки…") : tr("Выберите инцидент или создайте новый.")}</div> : <>
          <section className="card" aria-label={tr("Карточка инцидента")} data-incident-detail={detail?.id || "new"}>
            <div className="incident-toolbar"><h3>{creating ? tr("Новый инцидент") : <span translate="no">#{detail!.id} · {detail!.title}</span>}</h3>
              {detail && <StatusBadge tone={phaseTone(detail.phase)}>{phaseLabel(detail.phase)}</StatusBadge>}
            </div>
            {detail && <dl className="incident-summary" aria-label={tr("Загруженное состояние")}>
              <div><dt>{tr("Версия записи")}</dt><dd data-incident-version={detail.version}>{detail.version}</dd></div>
              <div><dt>{tr("Владелец инцидента")}</dt><dd translate="no">{detail.owner?.label || tr("Не назначен")}</dd></div>
              <div><dt>{tr("Создан")}</dt><dd>{date(detail.created_at)}</dd></div>
              <div><dt>{tr("Время устранения")}</dt><dd>{date(detail.resolved_at)}</dd></div>
              <div className="incident-wide"><dt>{tr("Влияние на сервис")}</dt><dd translate="no">{detail.impact || tr("Не указано")}</dd></div>
            </dl>}
            <p className="incident-private-note">{tr("Владелец, влияние, история, связанные записи и разбор доступны только администраторам с правом работы с инцидентами.")}</p>
            <form onSubmit={saveMetadata}>
              <fieldset disabled={busy} className="incident-fields">
                <label className="incident-wide">{tr("Название инцидента")}<input value={draft.title} onChange={event => edit("title", event.target.value)} maxLength={255} required/></label>
                <label>{tr("Категория инцидента")}<SelectField aria-label={tr("Категория инцидента")} value={draft.category} disabled={busy || !creating} onChange={event => edit("category", event.target.value)}>
                  <option value="manual">{tr("Ручной")}</option><option value="service">{tr("Сервис")}</option><option value="security">{tr("Безопасность")}</option>
                  {!["manual", "service", "security"].includes(draft.category) && <option value={draft.category}>{draft.category}</option>}
                </SelectField></label>
                <label>{tr("Уровень серьёзности")}<SelectField aria-label={tr("Уровень серьёзности")} value={draft.severity} disabled={busy} onChange={event => edit("severity", event.target.value)}>
                  {(metadata?.severities || [draft.severity]).map(severity => <option key={severity} value={severity}>{tr(SEVERITIES[severity] || severity)}</option>)}
                </SelectField></label>
                <label>{tr("Владелец инцидента")}<SelectField aria-label={tr("Владелец инцидента")} value={draft.owner_admin_id == null ? "none" : String(draft.owner_admin_id)} disabled={busy} onChange={event => edit("owner_admin_id", event.target.value === "none" ? null : Number(event.target.value))}>
                  <option value="none">{tr("Не назначен")}</option>{availableOwners.map(owner => <option key={owner.id} value={String(owner.id)} disabled={owner.active === false}>{owner.label}</option>)}
                </SelectField></label>
                <label className="incident-wide">{tr("Влияние на сервис")}<textarea value={draft.impact} onChange={event => edit("impact", event.target.value)} maxLength={10000}/></label>
                {draft.category === "service" && <p className="incident-wide incident-public-note">{tr("Название и сообщение сервисного инцидента видны на странице статуса и отправляются подписчикам.")}</p>}
                <label className="incident-wide">{tr(draft.category === "service" ? "Публичное сообщение" : "Описание инцидента")}<textarea value={draft.details} onChange={event => edit("details", event.target.value)} maxLength={10000}/></label>
              </fieldset>
              <div className="incident-actions"><button className="primary" type="submit" disabled={writeDisabled || !draft.title.trim() || (!creating && !metadataDirty)}>{tr(creating ? "Создать инцидент" : "Сохранить карточку")}</button>
                {metadataDirty && <span>{tr("Есть несохранённые изменения")}</span>}
              </div>
            </form>
          </section>
          {detail && <>
            <section className="card" aria-label={tr("Доступные переходы")}><h3>{tr("Доступные переходы")}</h3>
              <label>{tr("Комментарий к переходу")}<textarea value={transitionNote} onChange={event => setTransitionNote(event.target.value)} disabled={busy} maxLength={10000}/></label>
              <div className="incident-actions">{detail.allowed_transitions.filter(phase => phase in TRANSITIONS).map(phase => <button key={phase} type="button" disabled={writeDisabled || metadataDirty} onClick={() => mutate(`${BASE}/${detail.id}/transition`, "POST", {phase, note: transitionNote}, "Переход подтверждён сервером", "transition")}>{tr(TRANSITIONS[phase])}</button>)}</div>
              {metadataDirty && <p>{tr("Сначала сохраните изменения карточки.")}</p>}
              {!detail.allowed_transitions.length && <p className="muted">{tr("Переходы недоступны для текущего состояния.")}</p>}
            </section>
            <section className="card" aria-label={tr("Разбор инцидента")}><h3>{tr("Разбор инцидента")}</h3>
              <p>{tr(detail.postmortem_state === "documented" ? "Отчёт заполнен" : "Черновик разбора")}</p>
              {detail.phase === "postmortem" && !detail.postmortem?.trim() && <p>{tr("Разбор начат, но отчёт ещё не заполнен.")}</p>}
              {detail.phase === "postmortem" ? <form onSubmit={event => {event.preventDefault(); void mutate(`${BASE}/${detail.id}/postmortem`, "PUT", {postmortem}, "Разбор сохранён", "postmortem");}}>
                <label>{tr("Текст разбора")}<textarea value={postmortem} onChange={event => editPostmortem(event.target.value)} disabled={busy} maxLength={10000}/></label>
                <div className="incident-actions"><button type="submit" disabled={writeDisabled || postmortem === postmortemBaseline.current}>{tr("Сохранить разбор")}</button></div>
              </form> : <p className="muted">{tr("Разбор доступен после устранения инцидента.")}</p>}
            </section>
            <section className="card" aria-label={tr("Связанные записи")}><h3>{tr("Связанные записи")}</h3>
              {linkedRecords(detail.linked_alerts, "Связанные оповещения")}{linkedRecords(detail.actions, "Связанные действия")}
              <p className="muted">{tr("Связывание записи не запускает действие.")}</p>
              <form onSubmit={event => {event.preventDefault(); void mutate(`${BASE}/${detail.id}/links`, "POST", {kind: linkKind, source_ref: linkRef.trim()}, "Запись связана", "link");}}>
                <fieldset disabled={busy} className="incident-link-form">
                  <label>{tr("Источник записи")}<SelectField aria-label={tr("Источник записи")} value={linkKind} disabled={busy} onChange={event => setLinkKind(event.target.value)}>{(metadata?.link_kinds || []).map(kind => <option key={kind} value={kind}>{tr(SOURCES[kind] || kind)}</option>)}</SelectField></label>
                  <label>{tr("Идентификатор записи")}<input value={linkRef} onChange={event => setLinkRef(event.target.value)} maxLength={255} required/></label>
                </fieldset>
                <div className="incident-actions"><button type="submit" disabled={writeDisabled || !linkRef.trim()}>{tr("Связать запись")}</button></div>
              </form>
            </section>
            <section className="card" aria-label={tr("История инцидента")}><h3>{tr("История инцидента")}</h3>
              <form onSubmit={event => {event.preventDefault(); void mutate(`${BASE}/${detail.id}/notes`, "POST", {note}, "Заметка сохранена", "note");}}>
                <label>{tr("Внутренняя заметка")}<textarea value={note} onChange={event => setNote(event.target.value)} disabled={busy} maxLength={10000}/></label>
                <div className="incident-actions"><button type="submit" disabled={writeDisabled || !note.trim()}>{tr("Добавить заметку")}</button></div>
              </form>
              {!detail.timeline.length && <p>{tr("История пока пуста")}</p>}
              <ol className="incident-timeline">{detail.timeline.map(entry => <li key={entry.id} data-incident-event={entry.kind}>
                <strong>{tr(KINDS[entry.kind] || "Системное наблюдение")}</strong><p><time dateTime={entry.recorded_at}>{date(entry.recorded_at)}</time> · <span translate="no">{entry.actor?.label || tr("Автор не указан")}</span></p>
                {timelineContent(entry)}
              </li>)}</ol>
              {detail.timeline_next_before_id && <button type="button" disabled={busy} onClick={moreHistory}>{tr("Загрузить предыдущие события")}</button>}
            </section>
          </>}
        </>}
      </div>
    </div>
  </section>;
}
