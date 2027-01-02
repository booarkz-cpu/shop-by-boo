import React from "react";
import {serverDate} from "../../../user-cabinet/src/dates";
import {StatusBadge, StatusDot, type Tone} from "./components/ui/status";
import {EmptyState} from "./components/ui/state";
import {ADMIN_LOCALES, translate, useLang} from "./i18n";
import {sectionInfo} from "./sections";

const TONE: Record<string, Tone> = {ok: "ok", warn: "warn", error: "danger", off: "idle"};
const LABEL: Record<string, string> = {ok: "в норме", warn: "внимание", error: "ошибка", off: "не настроено"};
const OVERALL: Record<string, [Tone, string]> = {
  ok: ["ok", "Все системы работают"],
  attention: ["warn", "Работает, но есть что проверить"],
  degraded: ["danger", "Есть неработающие части"],
};

type SystemCheck = {
  key: string;
  name: string;
  status: string;
  detail?: string;
  error?: string;
  latency_ms?: number | null;
  tab?: string;
};

type SystemSummary = {
  status?: string;
  checks?: SystemCheck[];
  incident_mode?: boolean;
  payments_paused?: boolean;
  checked_at?: string;
};

/** Read-only GET /api/admin/health/summary. Each row links to the section that manages the check. */
export function SystemStatus({d, navigate, reload}: {
  d: SystemSummary; navigate: (tab: string) => void; reload: () => void;
}) {
  const {lang} = useLang();
  const label = (source: string) => translate(lang, source);
  const titleId = React.useId();
  const locale = ADMIN_LOCALES[lang];
  const countFormat = new Intl.NumberFormat(locale);
  const latency = new Intl.NumberFormat(locale, {style: "unit", unit: "millisecond", maximumFractionDigits: 1});
  const time = new Intl.DateTimeFormat(locale, {timeStyle: "medium"});
  const checks = d?.checks ?? [];
  const [tone, title] = OVERALL[d?.status ?? ""] ?? ["idle", "Нет данных"];
  const counts = ["error", "warn", "ok", "off"]
    .map(status => [status, checks.filter(check => check.status === status).length] as const)
    .filter(([, count]) => count);
  const checkedAt = serverDate(d?.checked_at);
  const incident = d?.incident_mode == null ? "нет данных" : d.incident_mode ? "включён" : "выключен";
  const payments = d?.payments_paused == null ? "нет данных" : d.payments_paused ? "приостановлены" : "принимаются";
  return <section className="card" data-system-status={d?.status || "unknown"} aria-labelledby={titleId}>
    <h3 id={titleId}>{label("Состояние системы")}</h3>
    <p><StatusBadge tone={tone}>{label(title)}</StatusBadge>{" "}
      <span className="muted">{counts.map(([status, count]) => `${label(LABEL[status])}: ${countFormat.format(count)}`).join(" · ")}</span></p>
    {checks.length === 0 ? <EmptyState title={label("Проверок нет")}
      hint={label("Сервер не вернул ни одной проверки. Обновите страницу.")}
      action={<button onClick={reload}>{label("Повторить")}</button>}/> :
      <div className="health-list">
        {checks.map(({key, name, status, detail, error, latency_ms: latencyMs, tab}) =>
          <div className="health-row" key={key || name} data-check={key} data-status={status}>
            <StatusDot tone={TONE[status] || "danger"}/>
            <div><b>{label(name)}</b><small translate="no">{detail || error || ""}</small></div>
            <div className="health-actions">
              <em>{label(LABEL[status] || status)}{latencyMs != null && <> · {latency.format(latencyMs)}</>}</em>
              {tab && <button onClick={() => navigate(tab)}>{label(sectionInfo(tab).item?.label || "Открыть")}</button>}
            </div>
          </div>)}
      </div>}
    <p className="muted">{label("Режим инцидента: ")}{label(incident)} · {label("Платежи")}: {label(payments)}
      {!Number.isNaN(checkedAt.getTime()) && <> · {label("Проверено: ")}<time dateTime={checkedAt.toISOString()}>{time.format(checkedAt)}</time></>}</p>
    <button className="primary" onClick={reload}>{label("Проверить снова")}</button>
  </section>;
}
