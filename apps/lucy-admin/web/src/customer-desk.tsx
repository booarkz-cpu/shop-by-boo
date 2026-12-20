import React, {useEffect, useRef, useState} from "react";
import {serverDate} from "../../../user-cabinet/src/dates";
import {translate, useLang} from "./i18n";
type RequestFn = (path: string, options?: RequestInit) => Promise<any>;
const date = (v: string) => v ? serverDate(v).toLocaleString() : "—";
const status = (v: string) => ({active:"Активна",cancel_scheduled:"Отмена запланирована",expired:"Истекла",fulfilled:"Выдан",paid:"Оплачен",pending:"Ожидается",failed:"Ошибка",completed:"Завершено",open:"Открыто",closed:"Закрыто",requested:"Запрошено"}[v] || v || "—");
export function CustomerDesk({request, initialRows}: {request: RequestFn; initialRows: any[]}) {
 const {lang} = useLang();
 const label = (source: string) => translate(lang, source);
 const [results, setResults] = useState({rows: initialRows, page: 1, filter: ""});
 const [query, setQuery] = useState("");
 const [customer, setCustomer] = useState<any>(null);
 const [busy, setBusy] = useState(false);
 const [error, setError] = useState("");
 const serial = useRef(0);
 const {rows, page, filter} = results;

 useEffect(() => { setResults({rows: initialRows, page: 1, filter: ""}); }, [initialRows]);
 useEffect(() => () => { serial.current++; }, []);

 async function search(next: number, requestedFilter: string) {
  if (busy) return;
  const n = ++serial.current;
  setBusy(true);
  setError("");
  try {
   const params = new URLSearchParams({q: requestedFilter, page: String(next), page_size: "50"});
   const data = await request(`/api/admin/v41/crm/users?${params}`);
   if (n !== serial.current) return;
   setResults({rows: Array.isArray(data) ? data : [], page: next, filter: requestedFilter});
   setCustomer(null);
  } catch (e: any) {
   if (n === serial.current) setError(e.message);
  } finally {
   if (n === serial.current) setBusy(false);
  }
 }
 async function open(id:number){const n=++serial.current;setBusy(true);setError("");try{const data=await request(`/api/admin/customers/${id}/360`);if(n===serial.current)setCustomer(data)}catch(e:any){if(n===serial.current)setError(e.message)}finally{if(n===serial.current)setBusy(false)}}
 return <div className="customer-desk">
 <div className="card">
  <h2>{label("Клиенты магазина")}</h2>
  <p>{label("Найдите клиента по ID, Telegram ID, имени или email.")}</p>
  <form className="inline" onSubmit={e=>{ e.preventDefault(); void search(1, query.trim()); }}>
   <input aria-label={label("Поиск клиента")} value={query} onChange={e=>setQuery(e.target.value)}
    placeholder="ID, Telegram ID, имя или email"/>
   <button className="primary" aria-disabled={busy || undefined}>{label("Найти")}</button>
  </form>
  {error && <p role="alert" className="error">{error}</p>}
  {busy && <p role="status">{label("Загрузка данных…")}</p>}
 </div>
 {customer?<><div className="card"><div className="toolbar"><div><h2>{customer.user?.username||`Клиент #${customer.user?.id}`}</h2><p>ID {customer.user?.id} · Telegram {customer.user?.telegram_id||"—"} · создан {date(customer.user?.created_at)}</p></div><button onClick={()=>setCustomer(null)}>К списку</button></div><div className="stats"><div className="metric"><span>Подписка</span><strong>{status(customer.subscription?.status)}</strong></div><div className="metric"><span>Окончание</span><strong>{date(customer.subscription?.expires_at)}</strong></div><div className="metric"><span>Платежи</span><strong>{customer.payments?.length||0}</strong></div><div className="metric"><span>Устройства</span><strong>{customer.devices?.length||0}</strong></div></div></div>
 <Records title="Все подписки" rows={customer.subscriptions} columns={[["id","№"],["name","Название"],["plan_id","Тариф"],["status","Статус"],["expires_at","Окончание"]]}/>
 <Records title="Платежи" rows={customer.payments} columns={[["id","№"],["amount","Сумма"],["currency","Валюта"],["status","Оплата"],["fulfillment_status","Выдача"],["created_at","Дата"]]}/>
 <div className="grid2"><Records title="Устройства" rows={customer.devices} columns={[["name","Название"],["status","Статус"],["last_seen_at","Активность"]]}/><Records title="Обращения" rows={customer.tickets} columns={[["subject","Тема"],["status","Статус"],["created_at","Дата"]]}/></div>
 <div className="grid2"><Records title="Возвраты" rows={customer.refunds} columns={[["payment_id","Платёж"],["amount","Сумма"],["status","Статус"]]}/><Records title="Реферальные операции" rows={customer.referrals} columns={[["amount","Сумма"],["kind","Операция"]]}/></div><Records title="Сигналы антифрода" rows={customer.fraud} columns={[["kind","Сигнал"],["score","Оценка"],["status","Статус"]]}/>
 </>:<div className="card table-card"><div className="table-wrap"><table><thead><tr><th>ID</th><th>Имя</th><th>Email</th><th>Telegram</th><th>Автопродление</th><th/></tr></thead><tbody>{rows.map(x=><tr key={x.id}><td>{x.id}</td><td>{x.username||"—"}</td><td>{x.email||"—"}</td><td>{x.telegram_id||"—"}</td><td>{x.auto_renew?"Включено":"Выключено"}</td><td><button disabled={busy} onClick={()=>open(x.id)}>Открыть</button></td></tr>)}{!rows.length&&<tr><td colSpan={6} className="empty-state">Клиенты не найдены</td></tr>}</tbody></table></div><nav className="table-pagination" aria-label={label("Страницы клиентов")}>
  <button type="button" aria-disabled={busy || page === 1 || undefined}
   onClick={()=>{ if (page > 1) void search(page - 1, filter); }}>{label("Назад")}</button>
  <span aria-live="polite">
   {label("Страница {page}").replace("{page}", String(page))}
   {filter && <> · <span translate="no">{filter}</span></>}
  </span>
  <button type="button" aria-disabled={busy || rows.length < 50 || undefined}
   onClick={()=>{ if (rows.length >= 50) void search(page + 1, filter); }}>{label("Далее")}</button>
 </nav></div>}</div>
}
function Records({title,rows=[],columns}:{title:string;rows?:any[];columns:string[][]}){return <div className="card table-card"><h3>{title}</h3><div className="table-wrap"><table><thead><tr>{columns.map(([key,label])=><th key={key}>{label}</th>)}</tr></thead><tbody>{rows.map((x,i)=><tr key={x.id||i}>{columns.map(([key])=><td key={key}>{key.endsWith("_at")?date(x[key]):key.includes("status")?status(x[key]):String(x[key]??"—")}</td>)}</tr>)}{!rows.length&&<tr><td colSpan={columns.length}>Записей пока нет</td></tr>}</tbody></table></div></div>}
