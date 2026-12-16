import React, {useEffect, useRef, useState} from "react";
import {EmptyState, LoadState} from "./components/ui/state";
import {t, translate, useLang} from "./i18n";
import {sectionInfo} from "./sections";

type Request = (path: string, options?: RequestInit) => Promise<any>;

const OPS: [string, string][] = [
  ["read", "Чтение"], ["create", "Создание"], ["update", "Изменение"], ["delete", "Удаление"],
  ["search", "Поиск/фильтр"], ["settings", "Настройки"], ["diagnostics", "Проверка"], ["audit", "Журнал"],
];

/** «Система → Админ-центр» (v28.60.0, stage 6): the 30 modules of the platform and how the panel manages them.
 *  The operations come from the API routes (GET /api/admin/control-center), not from this file. */
export function ControlCenter({request, navigate}: {request: Request; navigate: (tab: string) => void}) {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState("");
  const load = () => { setError(""); request("/api/admin/control-center").then(setData).catch((e: any) => setError(e.message)); };
  useEffect(load, []);
  if (!data) return <LoadState error={error} onRetry={load}/>;
  const ready = data.modules.filter((m: any) => !m.missing).length;
  return <div className="card table-card" data-control-center>
    <h3>Админ-центр</h3>
    <p className="muted">{ready} из {data.modules.length} модулей управляются из панели. {data.note} Модули без раздела появятся на указанных этапах; до тех пор в панели нет их кнопок.</p>
    <div className="table-wrap">
      <table>
        <thead><tr><th>№</th><th>Модуль</th><th>Разделы панели</th>{OPS.map(([key, label]) => <th key={key}>{label}</th>)}<th>Права</th></tr></thead>
        <tbody>
          {data.modules.map((m: any) => <tr key={m.number} data-module={m.module} data-status={m.status}>
            <td>{m.number}</td>
            <td><b>{m.module}</b>{m.missing && <div className="muted">{m.missing}</div>}</td>
            <td>{m.tabs.length ? m.tabs.map((tab: string) => <button key={tab} onClick={() => navigate(tab)}>{sectionInfo(tab).item?.label || tab}</button>) : <span className="muted">нет раздела</span>}</td>
            {OPS.map(([key]) => <td key={key} aria-label={m.operations[key] ? "есть" : "нет"}>{m.missing ? "—" : m.operations[key] ? "✓" : "·"}</td>)}
            <td className="muted">{m.permissions.join(", ") || "—"}</td>
          </tr>)}
        </tbody>
      </table>
    </div>
  </div>;
}

/** «Безопасность → Роли и администраторы»: which role holds which permission (read-only; roles are part of the code). */
export function RolesMatrix({request}: {request: Request}) {
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState("");
  const load = () => { setError(""); request("/api/admin/roles").then(setData).catch((e: any) => setError(e.message)); };
  useEffect(load, []);
  if (!data) return <LoadState error={error} onRetry={load} label="Загрузка прав ролей…"/>;
  return <div className="card table-card" data-roles-matrix>
    <h3>Права ролей</h3>
    <p className="muted">Роль администратора выбирается выше, в списке администраторов. Набор прав каждой роли задан в коде магазина и одинаков на всех установках. Ваша роль: <b>{data.your_role}</b>.</p>
    <div className="table-wrap">
      <table>
        <thead><tr><th>Право</th>{data.roles.map((r: any) => <th key={r.role}>{r.role}</th>)}</tr></thead>
        <tbody>
          {data.permissions.map((p: any) => <tr key={p.key}>
            <td>{p.label} <code className="muted">{p.key}</code></td>
            {data.roles.map((r: any) => <td key={r.role}>{r.permissions.includes(p.key) ? "✓" : ""}</td>)}
          </tr>)}
        </tbody>
      </table>
    </div>
  </div>;
}

/** «Безопасность → Журнал действий»: search by administrator, action, target and period, page by page. */
export function AuditLog({request}: {request: Request}) {
  const {lang} = useLang();
  const tr = (value: string) => translate(lang, value);
  const [filters, setFilters] = useState({actor: "", action: "", target: "", since: "", until: ""});
  const [{page, rows, appliedFilters}, setResults] = useState({page: 1, rows: [] as any[], appliedFilters: filters});
  const [error, setError] = useState("");
  const lastRequest = useRef(0);
  const size = 50;

  function queryFor(requestedFilters: typeof filters, nextPage: number) {
    const query = new URLSearchParams({page: String(nextPage), page_size: String(size)});
    for (const [key, value] of Object.entries(requestedFilters)) {
      if (value.trim()) query.set(key, value.trim());
    }
    return query.toString();
  }

  const [pendingQuery, setPendingQuery] = useState<string | null>(() => queryFor(filters, 1));
  const pending = pendingQuery !== null;
  const searchPending = pendingQuery === queryFor(filters, 1);
  const canGoBack = !pending && page > 1;
  const canGoNext = !pending && rows.length === size;

  async function load(requestedFilters: typeof filters, nextPage: number) {
    const requestId = ++lastRequest.current;
    const query = queryFor(requestedFilters, nextPage);
    setError("");
    setPendingQuery(query);
    try {
      const result = await request(`/api/admin/audit?${query}`);
      if (requestId === lastRequest.current) {
        setResults({page: nextPage, rows: result, appliedFilters: requestedFilters});
      }
    } catch (e: any) {
      if (requestId === lastRequest.current) setError(e.message);
    } finally {
      if (requestId === lastRequest.current) setPendingQuery(null);
    }
  }

  useEffect(() => {
    void load(filters, 1);
    return () => { lastRequest.current++; };
  }, []);
  const search = () => { if (!searchPending) void load(filters, 1); };
  const field = (key: keyof typeof filters, label: string, type = "text", placeholder = "") =>
    <label className="field">{tr(label)}<input type={type} value={filters[key]} placeholder={tr(placeholder)}
      onChange={(e) => setFilters({...filters, [key]: e.target.value})} onKeyDown={(e) => { if (e.key === "Enter") search(); }}/></label>;
  return <div className="card table-card" data-audit-log translate="no">
    <h3>{tr("Журнал действий")}</h3>
    <p className="muted">{tr("Каждое изменение администратора: кто, когда, что и над чем. Если действие записало изменения, видны результат и поля «было → стало». Записи не изменяются и не удаляются.")}</p>
    <div className="filters">
      {field("actor", "Администратор", "text", "email или часть")}
      {field("action", "Действие начинается с", "text", "например, payment.")}
      {field("target", "Цель", "text", "ID или ключ")}
      {field("since", "С даты", "date")}
      {field("until", "По (не включая)", "date")}
      <button className="primary" aria-disabled={searchPending} onClick={search}>{tr("Найти")}</button>
    </div>
    {error && <div role="alert" className="error">{error}</div>}
    <div className="table-wrap" aria-busy={pending}>
      <table>
        <thead><tr><th>{tr("Время")}</th><th>{tr("Администратор")}</th><th>{tr("Действие")}</th><th>{tr("Цель")}</th><th>{tr("Результат")}</th><th>{tr("Изменения")}</th><th>{tr("Запрос")}</th></tr></thead>
        <tbody>{rows.map((x: any) => <tr key={x.id}><td>{x.created_at}</td><td>{x.actor}</td><td><code>{x.action}</code></td><td>{x.target || "—"}</td><td>{x.result === "ok" ? tr("выполнено") : x.result === "failed" ? tr("не выполнено") : "—"}</td><td>{Array.isArray(x.changes) && x.changes.length ? x.changes.map((c: any) => `${c.field}: ${c.before ?? "—"} → ${c.after ?? "—"}`).join("; ") : "—"}</td><td>{x.request_id || "—"}</td></tr>)}</tbody>
      </table>
    </div>
    {!pending && !rows.length && !error && <EmptyState title={tr("Ничего не найдено.")} hint={tr("Измените условия поиска или очистите поля.")}/>}
    <div className="btn-row">
      <button aria-disabled={!canGoBack} onClick={() => { if (canGoBack) void load(appliedFilters, page - 1); }}>{tr("Назад")}</button>
      <span className="muted" role="status">{pending
        ? tr("Загрузка журнала…")
        : tr("Страница {page}").replace("{page}", String(page))}</span>
      <button aria-disabled={!canGoNext} onClick={() => { if (canGoNext) void load(appliedFilters, page + 1); }}>{tr("Дальше")}</button>
    </div>
  </div>;
}
