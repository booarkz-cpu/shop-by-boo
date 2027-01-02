import React, {useEffect, useRef, useState} from "react";
import {translate, useLang} from "./i18n";

/** v28.38: connection keys of the subscription (copy, QR), a WireGuard / AmneziaWG config, traffic by day and server. */
type RequestFn = (path: string, options?: RequestInit) => Promise<any>;
const gb = (b: number) => `${(Number(b || 0) / 1024 ** 3).toFixed(2)} ГБ`;

/** «Ключи подключения»: every server of the subscription as its own link, plus WireGuard when the shop hands it out. */
export function ConnectionKeys({request}: {request: RequestFn}) {
  const {lang} = useLang();
  const [data, setData] = useState<any>(null);
  const [qr, setQr] = useState<{title: string; png: string; trigger: HTMLButtonElement} | null>(null);
  const hideQrButton = useRef<HTMLButtonElement>(null);
  const [wg, setWg] = useState<any>(null);
  const [loadingWg, setLoadingWg] = useState(false);
  const wgRequestPending = useRef(false);
  const [msg, setMsg] = useState("");
  const [actionError, setActionError] = useState("");
  useEffect(() => { request("/api/me/subscription/keys").then(setData).catch(() => setData(null)); }, [request]);
  useEffect(() => {
    if (qr && document.activeElement === qr.trigger) hideQrButton.current?.focus();
  }, [qr]);
  if (!data || (!data.keys.length && !data.wireguard)) return null;
  async function copy(text: string, fallback: string) {
    setMsg("");
    setActionError("");
    try {
      await navigator.clipboard.writeText(text);
      setMsg("Скопировано");
    } catch {
      setActionError(fallback);
    }
  }
  const showQr = async (path: string, trigger: HTMLButtonElement, title?: string) => {
    setActionError("");
    try {
      const response = await request(path);
      setQr({title: title ?? response.name, png: response.png, trigger});
    } catch (e: any) {
      setMsg(e.message);
    }
  };
  const getWg = async () => {
    if (wgRequestPending.current) return;
    wgRequestPending.current = true;
    setLoadingWg(true);
    setMsg("");
    setActionError("");
    try {
      setWg(await request("/api/me/wg-config"));
    } catch (error) {
      setActionError(error instanceof Error && error.message
        ? error.message
        : "Не удалось получить конфиг WireGuard.");
    } finally {
      wgRequestPending.current = false;
      setLoadingWg(false);
    }
  };
  const download = () => {
    const url = URL.createObjectURL(new Blob([wg.config], {type: "text/plain"}));
    const a = document.createElement("a"); a.href = url; a.download = wg.filename; a.click(); URL.revokeObjectURL(url);
  };
  return (
    <section className="form-card" aria-label="Ключи подключения">
      <h3>Ключи подключения</h3>
      <p className="muted">Каждый сервер отдельной ссылкой — для приложений, которые не умеют подписки.</p>
      {msg ? <p className="workspace-alert" role="status">{translate(lang, msg)}</p> : null}
      {actionError ? <p className="workspace-alert error" role="alert">{translate(lang, actionError)}</p> : null}
      <ul className="key-list">{data.keys.map((k: any, i: number) => <li key={i}>
        <span><b>{k.name}</b> <small className="muted">{k.protocol}</small></span>
        <span className="btn-row"><button className="btn-ghost" onClick={() => copy(k.link, "Не удалось скопировать. Используйте QR-код.")}>Копировать</button>
          <button className="btn-ghost" onClick={event => showQr(`/api/me/subscription/keys/${i}/qr`, event.currentTarget, k.name)}>QR</button></span></li>)}</ul>
      {qr ? <figure className="connection-qr-wrap">
        <img className="connection-qr" src={qr.png} alt={`${translate(lang, "QR-код")}: ${qr.title}`} width={196} height={196}/>
        <figcaption>{qr.title}</figcaption>
        <button className="btn-ghost" ref={hideQrButton} onClick={event => {
          if (document.activeElement === event.currentTarget) qr.trigger.focus();
          setQr(null);
        }}>{translate(lang, "Скрыть QR-код")}</button>
      </figure> : null}
      {data.wireguard ? <>
        <h4>WireGuard</h4>
        {!wg ? <>
          <button className="btn-primary" onClick={getWg} disabled={loadingWg} aria-busy={loadingWg}>
            {translate(lang, "Получить конфиг WireGuard")}
          </button>
          {loadingWg ? <p className="muted" role="status">{translate(lang, "Загрузка…")}</p> : null}
        </> : <>
          <p className="muted">{wg.name}: конфиг закреплён за этим устройством.</p>
          <div className="btn-row"><button className="btn-primary" onClick={download}>{translate(lang, "Скачать .conf")}</button>
            <button className="btn-ghost" onClick={() => copy(wg.config, "Не удалось скопировать. Скачайте файл .conf или используйте QR-код.")}>Копировать</button>
            <button className="btn-ghost" onClick={event => showQr("/api/me/wg-config/qr", event.currentTarget)}>QR</button></div>
        </>}
      </> : null}
    </section>
  );
}

/** «Трафик по дням»: bars for 7 / 30 / 90 days and the share of each server. */
export function MyTraffic({request}: {request: RequestFn}) {
  const [days, setDays] = useState(30);
  const [data, setData] = useState<any>(null);
  useEffect(() => { request(`/api/me/traffic?days=${days}`).then(setData).catch(() => setData(null)); }, [request, days]);
  if (!Array.isArray(data?.days) || !data.days.length) return null;
  const max = Math.max(1, ...data.days.map((x: any) => x.bytes));
  return (
    <section className="form-card" aria-label="Трафик по дням">
      <h3>Трафик по дням</h3>
      <div className="btn-row">{[7, 30, 90].map((d) => <button key={d} className={d === days ? "btn-primary" : "btn-ghost"} onClick={() => setDays(d)}>{d} дн.</button>)}</div>
      <p>Всего {gb(data.total_bytes)} · в среднем {gb(data.per_day_bytes)} в день{data.peak ? ` · пик ${data.peak.day.slice(5)} — ${gb(data.peak.bytes)}` : ""}</p>
      <div className="traffic-bars" role="img" aria-label="Трафик по дням">{data.days.map((x: any) =>
        <span key={x.day} title={`${x.day}: ${gb(x.bytes)}`} style={{height: `${Math.max(3, (x.bytes * 100) / max)}%`}}/>)}</div>
      {data.nodes?.length ? <ul className="key-list">{data.nodes.map((n: any) => <li key={n.name}><span>{n.name}</span><span>{gb(n.bytes)} · {n.share}%</span></li>)}</ul> : null}
    </section>
  );
}
