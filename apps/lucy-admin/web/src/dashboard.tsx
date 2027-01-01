import React, {useEffect, useMemo, useRef, useState} from "react";
import {translate, useLang} from "./i18n";
import {serverDate} from "../../../user-cabinet/src/dates";
import {Activity, ArrowUpRight, ChevronDown, CircleDollarSign, CreditCard, DatabaseBackup, FileText, Gauge, RefreshCw, Server, ShieldAlert, TriangleAlert, Users, Zap} from "lucide-react";
import {Button} from "./components/ui/button";
import {DropdownMenu, DropdownMenuContent, DropdownMenuItem, DropdownMenuLabel, DropdownMenuSeparator, DropdownMenuTrigger} from "./components/ui/dropdown-menu";
import {SearchInput} from "./components/ui/search-input";
import {Segmented} from "./components/ui/segmented";
import {StatusBadge, StatusDot, type Tone} from "./components/ui/status";

const DASHBOARD_LOCALES = {ru: "ru-RU", en: "en-GB", uk: "uk-UA"} as const;

type NodeFilter = "all" | "online" | "offline" | "disabled";
type Node = {name: string; country: string; status: string; users_online: number | null};

function numeric(value: unknown): number | null {
  if (typeof value === "string" && /^-?\d+(?:\.\d+)?$/.test(value.trim())) value = Number(value);
  return typeof value === "number" && Number.isFinite(value) ? value : null;
}

function quantity(value: unknown): number | null {
  const n = numeric(value);
  return n !== null && Number.isSafeInteger(n) && n >= 0 ? n : null;
}

function nodeTone(status: string): Tone {
  if (status === "online") return "ok";
  if (status === "offline") return "danger";
  if (status === "disabled") return "idle";
  return "warn";
}

function nodeLabel(status: string) {
  if (status === "online") return "Онлайн";
  if (status === "offline") return "Офлайн";
  if (status === "disabled") return "Отключён";
  return "Неизвестно";
}

function flag(country: string) {
  const code = country.trim().toUpperCase();
  if (!/^[A-Z]{2}$/.test(code)) return "";
  return String.fromCodePoint(...[...code].map((c) => 0x1f1a5 + c.charCodeAt(0)));
}

export function Dashboard({d, navigate, reload, reconcile, reconciling, brandName}: {d: any; navigate?: (tab: string) => void; reload: () => void; reconcile: () => Promise<void>; reconciling: boolean; brandName: string}) {
  const {lang} = useLang();
  const label = (value: string) => translate(lang, value);
  const locale = DASHBOARD_LOCALES[lang];
  const {count, money} = useMemo(() => ({
    count: new Intl.NumberFormat(locale),
    money: new Intl.NumberFormat(locale, {maximumFractionDigits: 2}),
  }), [locale]);
  const formatCount = (n: number | null) => n === null ? "—" : count.format(n);
  const rubles = (n: number | null) => n === null ? "—" : `${money.format(n)} ₽`;
  const lastDay = (value: string) => label("{value} за 24 часа").replace("{value}", value);
  const onlineText = (value: number | null) => value === null ? "—" : label("{value} онлайн").replace("{value}", count.format(value));
  const [query, setQuery] = useState("");
  const [filter, setFilter] = useState<NodeFilter>("all");
  const actionsTrigger = useRef<HTMLButtonElement>(null);
  const restoreActionsFocus = useRef(false);
  useEffect(() => {
    if (reconciling || !restoreActionsFocus.current) return;
    restoreActionsFocus.current = false;
    if (document.activeElement === document.body) actionsTrigger.current?.focus();
  }, [reconciling]);
  const a = d?.analytics || {};
  const health = d?.health || {};
  const nodesAvailable = !d?.nodes?.error && Array.isArray(d?.nodes?.nodes);
  const nodes: Node[] = nodesAvailable ? d.nodes.nodes : [];
  const users = quantity(a?.users?.total);
  const newUsers = quantity(a?.users?.new_24h);
  const active = quantity(a?.subscriptions?.active);
  const revenue = {day: numeric(a?.revenue?.["24h"]), week: numeric(a?.revenue?.["7d"]), month: numeric(a?.revenue?.["30d"])};
  const failed = quantity(a?.payments?.fulfillment_failed);
  const pending = quantity(a?.payments?.pending);
  const online = nodes.filter((n) => n.status === "online").length;
  const offline = nodes.filter((n) => n.status === "offline").length;
  const disabled = nodes.filter((n) => n.status === "disabled").length;
  const nodeCount = (message: string) => label(message)
    .replace("{online}", count.format(online))
    .replace("{total}", count.format(nodes.length));
  const payments = quantity(d?.payments);
  const plans = quantity(d?.plans);
  const onlineUsers = nodesAvailable ? nodes.reduce<number | null>((sum, node) => {
    const n = quantity(node.users_online);
    return sum === null || n === null ? null : quantity(sum + n);
  }, 0) : null;
  const incomplete = [users, newUsers, active, revenue.day, revenue.week, revenue.month,
    failed, pending, payments, plans, onlineUsers].includes(null);
  const checks: {name: string; ok: boolean; hint: string}[] = [
    {name: "API", ok: Boolean(health.version), hint: health.version ? `v${health.version}` : "—"},
    {name: "База данных", ok: health.database === true, hint: "PostgreSQL"},
    {name: "Redis", ok: health.redis === true, hint: "Очереди и лимиты"},
    {name: "Remnawave", ok: nodesAvailable, hint: nodeCount("Узлы на связи: {online}/{total}")},
  ];
  const attention = checks.filter((x) => !x.ok).length + (failed !== null && failed > 0 ? 1 : 0) + (offline > 0 ? 1 : 0);
  const visible = useMemo(() => {
    const q = query.trim().toLowerCase();
    return nodes.filter((n) => (filter === "all" || n.status === filter) && (!q || n.name.toLowerCase().includes(q) || n.country.toLowerCase().includes(q)));
  }, [nodes, query, filter]);

  const metrics: {key: string; label: string; value: string; hint: string; icon: React.ReactNode; tone: Tone; to: string}[] = [
    {key: "users", label: "Пользователи", value: formatCount(users), hint: newUsers !== null ? lastDay(`+${count.format(newUsers)}`) : "Нет данных за 24 часа", icon: <Users aria-hidden="true" />, tone: "info", to: "crm"},
    {key: "subs", label: "Активные подписки", value: formatCount(active), hint: active === null ? "Нет данных" : "На момент запроса", icon: <Zap aria-hidden="true" />, tone: active === null ? "idle" : "ok", to: "subscriptionOperations"},
    {key: "revenue", label: "Выручка · 30 дней", value: rubles(revenue.month), hint: revenue.day === null ? "Нет данных за 24 часа" : lastDay(rubles(revenue.day)), icon: <CircleDollarSign aria-hidden="true" />, tone: "info", to: "analytics"},
    {key: "failed", label: "Ошибки выдачи", value: formatCount(failed), hint: failed === null ? "Нет данных" : failed ? "Требуют внимания" : "Очередь чистая", icon: <TriangleAlert aria-hidden="true" />, tone: failed === null ? "idle" : failed ? "danger" : "ok", to: "payments"},
  ];

  return (
    <div className="dash">
      <section className="dash-banner" aria-label={label("Состояние магазина")}>
        <div className="dash-banner-main">
          <div className="dash-banner-icon">
            <Gauge aria-hidden="true" />
          </div>
          <div>
            <div className="eyebrow"><span translate="no">{brandName}</span>{` · ${label("панель управления")}`}</div>
            <h2>{label(attention ? "Есть пункты, требующие внимания" : incomplete ? "Часть данных недоступна" : "Все системы работают штатно")}</h2>
            <p>{label("Продажи и подписки из магазина, узлы из Remnawave. Прочерк означает, что данных нет.")}</p>
          </div>
        </div>
        <div className="dash-banner-meta">
          <StatusBadge tone={attention || incomplete ? "warn" : "ok"}>{attention ? label("Внимание: {count}").replace("{count}", count.format(attention)) : label(incomplete ? "Неполные данные" : "Онлайн")}</StatusBadge>
          {d?.receivedAt && <span className="dash-version"><span>{label("Получено")}</span> <time dateTime={d.receivedAt}>{serverDate(d.receivedAt).toLocaleString(locale, {dateStyle: "short", timeStyle: "medium"})}</time></span>}
          <span className="dash-version">API {health.version || "—"}</span>
          {d?.role && <span className="dash-version">{label("Роль: {role}").replace("{role}", () => d.role)}</span>}
        </div>
      </section>

      <div className="dash-metrics">
        {metrics.map((m) => (
          <button type="button" className="dash-metric" data-tone={m.tone} key={m.key} onClick={() => navigate?.(m.to)}>
            <span className="dash-metric-icon">{m.icon}</span>
            <span className="dash-metric-label">{label(m.label)}</span>
            <strong>{m.value}</strong>
            <small>{label(m.hint)}</small>
            <ArrowUpRight className="dash-metric-go" aria-hidden="true" />
          </button>
        ))}
      </div>

      <section className="dash-strip" aria-label={label("Ключевые показатели")}>
        <div><span>{label("Выручка · 24 ч")}</span><b>{rubles(revenue.day)}</b></div>
        <div><span>{label("Выручка · 7 дн")}</span><b>{rubles(revenue.week)}</b></div>
        <div><span>{label("Ожидают оплаты")}</span><b data-tone={pending ? "warn" : undefined}>{formatCount(pending)}</b></div>
        <div><span>{label("Платежей всего")}</span><b>{formatCount(payments)}</b></div>
        <div><span>{label("Тарифов")}</span><b>{formatCount(plans)}</b></div>
        <div><span>{label("Онлайн на узлах")}</span><b>{formatCount(onlineUsers)}</b></div>
      </section>

      <div className="dash-controls">
        <div className="dash-controls-title">
          <h3>{label("Серверы")}</h3>
          <span className="muted">{nodesAvailable ? nodeCount("{online} из {total} онлайн") : label("Remnawave недоступен")}</span>
        </div>
        <div className="dash-controls-actions">
          <Button variant="default" onClick={reload}>
            <RefreshCw aria-hidden="true" />
            {label("Обновить")}
          </Button>
          <DropdownMenu>
            <DropdownMenuTrigger asChild>
              <Button ref={actionsTrigger} variant="secondary" isLoading={reconciling}>
                {label("Действия")}
                <ChevronDown aria-hidden="true" />
              </Button>
            </DropdownMenuTrigger>
            <DropdownMenuContent align="end">
              <DropdownMenuLabel className="px-2 py-1 text-xs text-muted-foreground">{translate(lang, "Операции")}</DropdownMenuLabel>
              <DropdownMenuItem onSelect={() => {
                restoreActionsFocus.current = true;
                void reconcile();
              }}>
                <CreditCard aria-hidden="true" />
                {translate(lang, "Сверить платежи")}
              </DropdownMenuItem>
              <DropdownMenuItem onSelect={() => navigate?.("nodes")}>
                <Server aria-hidden="true" />
                {translate(lang, "Управление серверами")}
              </DropdownMenuItem>
              <DropdownMenuItem onSelect={() => navigate?.("jobs")}>
                <Activity aria-hidden="true" />
                {translate(lang, "Очередь задач")}
              </DropdownMenuItem>
              <DropdownMenuSeparator />
              <DropdownMenuItem onSelect={() => navigate?.("backups")}>
                <DatabaseBackup aria-hidden="true" />
                {translate(lang, "Резервные копии")}
              </DropdownMenuItem>
              <DropdownMenuItem onSelect={() => navigate?.("audit")}>
                <FileText aria-hidden="true" />
                {translate(lang, "Журнал действий")}
              </DropdownMenuItem>
            </DropdownMenuContent>
          </DropdownMenu>
        </div>
      </div>

      <div className="dash-filters">
        <SearchInput
          value={query}
          onValueChange={setQuery}
          label={label("Поиск сервера")}
          placeholder={label("Поиск по названию или стране")}
          clearLabel={label("Очистить поиск")}
        />
        <Segmented<NodeFilter>
          label={label("Фильтр по статусу")}
          value={filter}
          onChange={setFilter}
          options={[
            {value: "all", label: label("Все"), count: nodesAvailable ? nodes.length : undefined},
            {value: "online", label: label("Онлайн"), count: nodesAvailable ? online : undefined},
            {value: "offline", label: label("Офлайн"), count: nodesAvailable ? offline : undefined},
            {value: "disabled", label: label("Отключены"), count: nodesAvailable ? disabled : undefined},
          ]}
        />
      </div>

      <div className="dash-columns">
        <section className="card dash-nodes" aria-label={label("Список серверов")}>
          {visible.map((n, index) => (
            <article className="dash-node" key={`${n.name}-${index}`}>
              <StatusDot tone={nodeTone(n.status)} pulse={n.status === "online"} />
              <div className="dash-node-name">
                <strong>
                  {flag(n.country) && <span aria-hidden="true">{flag(n.country)} </span>}
                  <span translate="no">{n.name}</span>
                </strong>
                <small>{n.country || "—"}</small>
              </div>
              <span className="dash-node-users">{onlineText(quantity(n.users_online))}</span>
              <StatusBadge tone={nodeTone(n.status)}>{label(nodeLabel(n.status))}</StatusBadge>
            </article>
          ))}
          {!visible.length && (
            <div className="dash-empty">
              <Server aria-hidden="true" />
              <p>{label(nodesAvailable ? "Нет серверов под выбранный фильтр" : "Remnawave не ответил. Проверьте URL и токен в настройках.")}</p>
            </div>
          )}
        </section>

        <aside className="dash-side">
          <section className="card">
            <h3>{label("Состояние платформы")}</h3>
            <div className="dash-checks">
              {checks.map((x) => (
                <div className="dash-check" key={x.name}>
                  <StatusDot tone={x.ok ? "ok" : "danger"} />
                  <span>{label(x.name)}</span>
                  <small>{label(x.ok ? x.hint : "Проблема")}</small>
                </div>
              ))}
            </div>
          </section>
          <section className="card">
            <h3>{label("Быстрые действия")}</h3>
            <div className="quick-actions">
              <button type="button" onClick={() => navigate?.("payments")}><CreditCard aria-hidden="true" /><b>{label("Платежи")}</b><small>{label("Проверить транзакции")}</small></button>
              <button type="button" onClick={() => navigate?.("crm")}><Users aria-hidden="true" /><b>{label("Клиенты")}</b><small>{label("Поиск и карточка")}</small></button>
              <button type="button" onClick={() => navigate?.("support")}><Activity aria-hidden="true" /><b>{label("Обращения")}</b><small>{label("Ответы клиентам")}</small></button>
              <button type="button" onClick={() => navigate?.("security")}><ShieldAlert aria-hidden="true" /><b>{label("Безопасность")}</b><small>{label("2FA и сессии")}</small></button>
            </div>
          </section>
        </aside>
      </div>
    </div>
  );
}
