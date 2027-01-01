import React, {useEffect, useState} from "react";
import {RefreshCw, Trash2, Zap} from "lucide-react";
import {StatusBadge} from "./components/ui/status";
import {ADMIN_LOCALES, translate, useLang} from "./i18n";
import {serverDate} from "../../../user-cabinet/src/dates";

type RequestFn = (path: string, options?: RequestInit) => Promise<any>;
type Host = {
  uuid: string; name: string; address: string; country: string | null;
  in_pool: boolean; hidden: boolean; disabled: boolean; online: boolean | null; users_online: number | null;
  nodes: string[];
  node_tiles?: {name: string | null; visible: boolean | null}[];
  inbound_in_pool?: boolean | null;
  distributed?: boolean | null;
};
type View = {
  enabled: boolean;
  name: string;
  algorithm: string;
  hide_nodes: boolean;
  tile_host?: string | null;
  applied_at: string | null;
  checked_at: string;
  algorithms: Record<string, string>;
  tile: {exists: boolean; name: string | null; visible: boolean; formats_excluded: string[]};
  stats: {hosts_total: number; in_subscription: number; distributed?: number | null; pool_total: number; pool_served: number; pool_online: number; pool_offline: number; pool_unknown: number; excluded: number; missing: string[]};
  json_at_base: boolean | null;
  hosts: Host[];
};

const API = "/api/admin/rw/autoselect";
const flag = (code: string | null) => (code && /^[A-Z]{2}$/.test(code) ? String.fromCodePoint(...[...code].map((c) => 127397 + c.charCodeAt(0))) : "🌐");

/** «Пул автовыбора»: one tile in the customer's list that picks a node; every figure is the panel's own data. */
export function AutoSelect({request, toast}: {request: RequestFn; toast: (m: string) => void}) {
  const {lang} = useLang();
  const label = (source: string) => translate(lang, source);
  const answer = (value: boolean | null | undefined) => label(value == null ? "нет данных" : value ? "да" : "нет");
  const number = new Intl.NumberFormat(ADMIN_LOCALES[lang]);
  const counts = (source: string, values: Record<string, number>) =>
    label(source).replace(/\{([a-z]+)\}/g, (_, key) => number.format(values[key]));
  const dateFormat = new Intl.DateTimeFormat(ADMIN_LOCALES[lang], {dateStyle: "short", timeStyle: "medium"});
  function timestamp(value: string) {
    const date = serverDate(value);
    return Number.isNaN(date.getTime()) ? label("нет данных") : <time dateTime={date.toISOString()}>{dateFormat.format(date)}</time>;
  }
  const [view, setView] = useState<View | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [name, setName] = useState("⚡ Автовыбор");
  const [algorithm, setAlgorithm] = useState("leastPing");
  const [hide, setHide] = useState(false);
  const [picked, setPicked] = useState<string[]>([]);

  function show(next: View) {
    setView(next);
    setName(next.name);
    setAlgorithm(next.algorithm || "leastPing");
    setHide(next.hide_nodes);
    setPicked(next.hosts.filter((h) => h.in_pool).map((h) => h.uuid));
  }
  async function load() {
    try {
      show(await request(API));
      setError("");
    } catch (e: any) {
      setError(e.message || "Панель Remnawave не отвечает");
    }
  }
  useEffect(() => {
    load();
  }, []);

  // One request at a time: a second click while the panel is being changed does nothing.
  async function run(action: () => Promise<View>, done: string | ((answer: any) => string)) {
    if (busy) return;
    setBusy(true);
    try {
      const answer = await action();
      show(answer);
      toast(typeof done === "function" ? done(answer) : done);
    } catch (e: any) {
      toast(e.message || "Не удалось выполнить");
      await load();
    } finally {
      setBusy(false);
    }
  }
  const save = () => run(() => request(API, {method: "PUT", body: JSON.stringify({name, algorithm, hide_nodes: hide, hosts: picked})}), view?.enabled ? "Пул обновлён" : "Плитка «Автовыбор» включена");
  const refresh = () => run(() => request(`${API}/refresh`, {method: "POST"}), "Пул обновлён по сохранённому выбору");
  const resetTemplate = () => {
    if (!window.confirm(label("Сбросить шаблон пула? Ручные правки шаблона в панели будут заменены шаблоном Default и выбранными узлами. Плитка и скрытые узлы не меняются."))) return;
    run(() => request(`${API}/reset-template`, {method: "POST"}),
      (answer) => answer?.template_changed ? "Шаблон пула записан заново" : "Шаблон пула уже совпадал с сохранённым выбором");
  };
  const remove = () => {
    if (!window.confirm(label("Убрать плитку «Автовыбор»? Скрытые узлы вернутся в список клиентов, плитка и её шаблон будут удалены из панели."))) return;
    run(() => request(API, {method: "DELETE"}), "Плитка убрана, узлы возвращены в список");
  };

  if (error) return (
    <section className="card" data-autoselect aria-label={label("Пул автовыбора")}>
      <h2><Zap aria-hidden="true" /> {label("Пул автовыбора — «быстрейшая нода клиенту»")}</h2>
      <p className="muted">{label("В списке серверов клиента появляется одна плитка «⚡ Автовыбор»: узел за ней выбирается по задержке, по нагрузке, по кругу или случайно. Узлы пула можно скрыть из списка.")}</p>
      <p role="status"><StatusBadge tone="warn">{label("Нет связи с панелью")}</StatusBadge> <span translate="no">{error}</span></p>
      <p className="muted">{label("Узлы пула берутся из панели Remnawave. Подключите магазин к панели (адрес и токен в настройках Remnawave), затем нажмите «Повторить».")}</p>
      <button type="button" className="secondary" onClick={load}>{label("Повторить")}</button>
    </section>
  );
  if (!view) return <p className="muted card">{label("Загрузка…")}</p>;
  const s = view.stats;
  const target = view.hosts.find((h) => h.uuid === view.tile_host);
  const selectable = view.hosts.filter((h) => !h.disabled);
  const toggle = (uuid: string) => setPicked((p) => (p.includes(uuid) ? p.filter((u) => u !== uuid) : [...p, uuid]));

  return (
    <div className="network-intel autoselect" data-autoselect>
      <section className="card" aria-label={label("Пул автовыбора")}>
        <h2><Zap aria-hidden="true" /> {label("Пул автовыбора — «быстрейшая нода клиенту»")}</h2>
        <p className="muted">
          {label("В списке серверов клиента появляется одна плитка. Узел за ней выбирает приложение клиента по алгоритму, который вы задаёте здесь. Это отдельная плитка рядом с обычными узлами; чтобы клиент видел только её, включите «Скрыть узлы пула».")}
        </p>
        <ul className="intel-warnings">
          <li>
            <StatusBadge tone={view.enabled && view.tile.visible ? "ok" : "idle"}>{label(view.enabled && view.tile.visible ? "Плитка включена" : "Плитки нет")}</StatusBadge>{" "}
            {view.applied_at ? <>{label("Применено")} {timestamp(view.applied_at)}.</> : label("Пул ещё не включали.")}{" "}
            {label("Данные панели на")} {timestamp(view.checked_at)}.
          </li>
          <li data-stat="subscription"><strong>{counts("Видны в подписке: {visible}/{total}", {visible: s.in_subscription, total: s.hosts_total})}</strong> — {label("включённые хосты, которые клиент видит в списке.")}</li>
          <li data-stat="distributed">
            <strong>{label("Раздаются клиентам через Xray JSON")} {s.distributed == null ? label("нет данных") : `${number.format(s.distributed)}/${number.format(s.hosts_total)}`}</strong>
            {" "}{label("Учитываются включённые хосты из шаблона доступной плитки.")}
          </li>
          <li data-stat="pool">
            <strong>{counts("В пуле: {served}/{total}", {served: s.pool_served, total: s.pool_total})}</strong>
            {" — "}{counts("на связи {online}, не на связи {offline}", {online: s.pool_online, offline: s.pool_offline})}
            {s.pool_unknown ? counts(", нет данных {unknown}", {unknown: s.pool_unknown}) : ""}
            {counts("; вне пула {excluded}.", {excluded: s.excluded})}
          </li>
          {view.enabled && view.hide_nodes && view.tile.visible && (
            <li data-stat="tile-host">
              <strong>{label("Узел для форматов без балансировщика")}</strong>{" "}
              {target ? <span translate="no">{target.name || target.address}</span> : label("не определён")}.{" "}
              {!target || target.disabled || target.online === false
                ? <StatusBadge tone="warn">{label("Проверьте узлы и обновите пул")}</StatusBadge>
                : target.online === null && <StatusBadge tone="warn">{label("Нет данных о связи с панелью")}</StatusBadge>}
            </li>
          )}
          {s.missing.length > 0 && <li><StatusBadge tone="warn">{counts("Удалены в панели: {count}", {count: s.missing.length})}</StatusBadge>{" "}{label("Нажмите «Обновить пул», чтобы убрать их из пула.")}</li>}
          {view.json_at_base === false && <li><StatusBadge tone="warn">{label("Формат Xray JSON не основной")}</StatusBadge>{" "}{label("В настройках подписки панели выключено «JSON по основной ссылке»: плитку увидят только приложения, которые сами запрашивают Xray JSON.")}</li>}
        </ul>
      </section>

      <section className="card" aria-label={label("Настройки плитки")}>
        <h3>{label("Плитка")}</h3>
        <label>{label("Имя плитки")}
          <input value={name} maxLength={40} onChange={(e) => setName(e.target.value)} />
        </label>
        <label>{label("Алгоритм")}
          <select value={algorithm} onChange={(e) => setAlgorithm(e.target.value)}>
            {Object.entries(view.algorithms).map(([key, title]) => <option key={key} value={key}>{label(title)} ({key})</option>)}
          </select>
        </label>
        <label className="checkbox"><input type="checkbox" checked={hide} onChange={(e) => setHide(e.target.checked)} /> {label("Скрыть узлы пула из списка приложения")}</label>
        <p className="muted">
          {label(hide
            ? "Клиент увидит только плитку. Настоящий выбор узла есть лишь в формате Xray JSON. В Clash, Mihomo, Stash, sing-box и Base64 балансировщика нет. При сохранении или обновлении пула плитка получает адрес первого узла на связи с панелью. Если таких узлов нет, возможен выбор узла без данных о связи. Чтобы получить новый адрес, обновите подписку."
            : "Клиент увидит плитку и обычные узлы. В Clash, Mihomo, sing-box и Base64 плитка не показывается: в этих форматах нет балансировщика, клиент выбирает узел сам.")}
          {" "}{label("После выключения скрытия узлы возвращаются, когда клиент обновит подписку.")}
        </p>
      </section>

      <section className="card" aria-label={label("Узлы пула")}>
        <h3>{label("Узлы пула")}</h3>
        <p>
          <button type="button" className="secondary" onClick={() => setPicked(selectable.map((h) => h.uuid))}>{label("Выбрать все")}</button>{" "}
          <button type="button" className="secondary" onClick={() => setPicked([])}>{label("Снять все")}</button>
        </p>
        <div className="table-scroll">
          <table aria-label={label("Узлы пула")}>
            <thead><tr>
              <th scope="col">{label("В пуле")}</th>
              <th scope="col">{label("Узел")}</th>
              <th scope="col">{label("Состояние")}</th>
              <th scope="col">{label("Клиентов")}</th>
              <th scope="col">{label("В списке клиента")}</th>
              <th scope="col">{label("Входящее подключение в пуле")}</th>
            </tr></thead>
            <tbody>
              {view.hosts.map((h, i) => (
                <tr key={h.uuid} data-host={h.uuid}>
                  <td><input type="checkbox" aria-label={label("В пуле: {name}").replace("{name}", () => h.name)} checked={picked.includes(h.uuid)} disabled={h.disabled} onChange={() => toggle(h.uuid)} /></td>
                  <td>
                    {i + 1}. {flag(h.country)} <span translate="no">{h.name}</span><br />
                    <small className="muted" translate="no">{h.address}</small>
                    {h.node_tiles?.length ? h.node_tiles.map((node, index) => (
                      <div key={index} data-node-tile><small><span translate="no">{node.name || "—"}</span> · {label("Открытая плитка")} — {answer(node.visible)}</small></div>
                    )) : <div><small><span translate="no">{h.nodes.join(", ")}</span> {label("Открытая плитка")} — {label("нет данных")}</small></div>}
                  </td>
                  <td>{h.disabled ? <StatusBadge tone="idle">{label("выключен")}</StatusBadge> : h.online === null ? <StatusBadge tone="idle">{label("нет данных")}</StatusBadge> : <StatusBadge tone={h.online ? "ok" : "danger"}>{label(h.online ? "на связи" : "не на связи")}</StatusBadge>}</td>
                  <td>{h.users_online ?? "—"}</td>
                  <td>
                    {label(h.disabled ? "выключен" : h.hidden ? "скрыт" : "виден")}
                    <div data-distributed>{label("Через пул")} — {answer(h.distributed)}</div>
                  </td>
                  <td data-inbound>{answer(h.inbound_in_pool)}</td>
                </tr>
              ))}
              {view.hosts.length === 0 && <tr><td colSpan={6} className="muted">{label("В панели нет хостов. Сначала добавьте узел и хост.")}</td></tr>}
            </tbody>
          </table>
        </div>
        <p>
          <button type="button" disabled={busy || picked.length === 0} onClick={save}>{busy ? label("Выполняется…") : view.enabled ? label("Сохранить и обновить пул") : label("Включить {algorithm}").replace("{algorithm}", () => algorithm)}</button>{" "}
          {view.enabled && <button type="button" className="secondary" disabled={busy} onClick={refresh}><RefreshCw aria-hidden="true" /> {label("Обновить пул")}</button>}{" "}
          {view.enabled && <button type="button" className="secondary" disabled={busy} onClick={resetTemplate}>{label("Сбросить шаблон")}</button>}{" "}
          {(view.enabled || view.tile.exists) && <button type="button" className="danger" disabled={busy} onClick={remove}><Trash2 aria-hidden="true" /> {label("Убрать плитку")}</button>}
        </p>
        {picked.length === 1 && <p className="muted">{label("В пуле один узел: выбирать будет не из чего. Добавьте хотя бы второй.")}</p>}
      </section>
    </div>
  );
}
