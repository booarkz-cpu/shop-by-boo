import React, {useEffect, useId, useState} from "react";
import {Smartphone} from "lucide-react";
import {StatusBadge, type Tone} from "./components/ui/status";
import {ADMIN_LOCALES, translate, useLang} from "./i18n";

type Status = {
  providers: {fcm: {configured: boolean; project_id: string | null}; apns: {configured: boolean; environment: string; bundle_id: string | null}};
  devices: {android: number; ios: number};
  revoked_7d: Record<string, number>;
  deliveries_24h: Record<string, number>;
  top_errors_24h: {error: string; count: number}[];
};

const DELIVERY: [string, string, Tone][] = [
  ["sent", "Доставлено", "ok"],
  ["queued", "В очереди", "info"],
  ["sending", "Отправляется", "info"],
  ["failed", "Ошибка", "danger"],
  ["skipped", "Пропущено", "idle"],
  ["expired", "Истекло", "warn"],
];
const REASONS = new Map([
  ["session_ended", "выход из аккаунта"],
  ["invalid_token", "токен недействителен"],
  ["unregistered", "выключено клиентом"],
  ["removed", "удалено клиентом"],
  ["replaced", "токен обновлён"],
  ["reassigned", "вход в другой аккаунт"],
  ["account_closed", "аккаунт закрыт"],
  ["limit", "лимит устройств"],
]);

/** Native push readiness: provider keys, registered devices and 24h delivery outcome. */
export function PushStatus({request}: {request: (path: string, options?: RequestInit) => Promise<any>}) {
  const {lang} = useLang();
  const titleId = useId();
  const label = (source: string) => translate(lang, source);
  const number = new Intl.NumberFormat(ADMIN_LOCALES[lang]);
  const [data, setData] = useState<Status | null>(null);
  const [error, setError] = useState<string | null>(null);
  useEffect(() => {
    let live = true;
    request("/api/admin/push/status")
      .then((value: Status) => live && setData(value))
      .catch((cause: unknown) => live && setError(cause instanceof Error ? cause.message : ""));
    return () => {
      live = false;
    };
  }, [request]);

  const loading = data === null && error === null;
  const provider = (ok: boolean, name: string, detail: React.ReactNode) => (
    <div className="push-provider">
      <StatusBadge tone={ok ? "ok" : "idle"}>{label(ok ? "Настроен" : "Не настроен")}</StatusBadge>
      <strong>{name}</strong>
      <span className="muted">{detail}</span>
    </div>
  );
  const revoked = Object.entries(data?.revoked_7d ?? {});
  return (
    <section className="card push-status" aria-labelledby={titleId}>
      <h2 id={titleId}>
        <Smartphone aria-hidden="true" /> {label("Push-уведомления")}
      </h2>
      {(loading || error !== null) && (
        <p className="muted" role="status">
          {label(loading ? "Загружаем диагностику push-уведомлений…" : "Не удалось загрузить диагностику push-уведомлений.")}
          {error && <> <span translate="no">{error}</span></>}
        </p>
      )}
      {loading && <div aria-busy="true"><div className="ui-skeleton" style={{height: 96}} aria-hidden="true" /></div>}
      {data && (
        <>
          <div className="push-grid">
            {provider(data.providers.fcm.configured, "Android · FCM",
              data.providers.fcm.project_id
                ? <span translate="no">{data.providers.fcm.project_id}</span>
                : label("FCM_PROJECT_ID не задан"))}
            {provider(data.providers.apns.configured, "iOS · APNs",
              <span translate="no">{data.providers.apns.bundle_id || "—"} · {data.providers.apns.environment}</span>)}
            <div className="push-provider">
              <strong>{label("Активные устройства")}</strong>
              <span>
                Android {number.format(data.devices.android)} · iOS {number.format(data.devices.ios)}
              </span>
            </div>
          </div>
          <div className="push-deliveries" role="group" aria-label={label("Доставка за 24 часа")}>
            {DELIVERY.filter(([key]) => data.deliveries_24h[key]).map(([key, source, tone]) => (
              <StatusBadge key={key} tone={tone}>
                {label(source)}: {number.format(data.deliveries_24h[key])}
              </StatusBadge>
            ))}
            {!Object.keys(data.deliveries_24h).length && <span className="muted">{label("За 24 часа отправок не было")}</span>}
          </div>
          {revoked.length > 0 && (
            <p className="muted">
              {label("Отключено за 7 дней")}: {revoked.map(([key, count], index) => {
                const reason = REASONS.get(key);
                return <React.Fragment key={key}>
                  {index > 0 && ", "}
                  {reason ? label(reason) : <span translate="no">{key}</span>} — {number.format(count)}
                </React.Fragment>;
              })}
            </p>
          )}
          {data.top_errors_24h.length > 0 && (
            <ul className="push-errors" aria-label={label("Ошибки доставки за 24 часа")}>
              {data.top_errors_24h.map((row) => (
                <li key={row.error}>
                  <code translate="no">{row.error}</code> × {number.format(row.count)}
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </section>
  );
}
