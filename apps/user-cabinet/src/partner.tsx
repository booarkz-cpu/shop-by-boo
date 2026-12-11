import React, {useEffect, useRef, useState} from 'react';
import {serverDate} from "./dates";
import {translate, useLang} from "./i18n";

const commissionStates: Record<string, string> = {credited: "Начислено", reversed: "Отменено возвратом"};
const withdrawalStates: Record<string, string> = {requested: "Запрошена", approved: "Одобрена", paid: "Выплачена", rejected: "Отклонена"};

export function PartnerPortal({request}:{request:(p:string,o?:RequestInit)=>Promise<any>}) {
  const {lang} = useLang();
  const label = (source: string) => translate(lang, source);
  const [data,setData]=useState<any>(null),[message,setMessage]=useState(''),[busy,setBusy]=useState(false);
  const [amount,setAmount]=useState(''),[destination,setDestination]=useState('');
  const submitting = useRef(false);
  const region = useRef<HTMLElement>(null);
  const retry=useRef<{body:string;key:string}|null>(null);
  const [loadError, setLoadError] = useState("");
  const [canReload, setCanReload] = useState(false);
  async function load() {
    setLoadError("");
    setCanReload(false);
    try {
      setData(await request("/api/me/partner"));
    } catch (error: any) {
      setData(null);
      setLoadError(error?.status === 404
        ? "Партнёрский кабинет не подключён. Обратитесь к оператору магазина."
        : "Не удалось загрузить партнёрский кабинет.");
      setCanReload(error?.status !== 404);
    }
  }
  useEffect(()=>{load()},[request]);
  async function withdraw(e:React.FormEvent){
    e.preventDefault();
    if (submitting.current) return;
    submitting.current = true;
    setBusy(true);try{
    const body=JSON.stringify({amount,destination});if(retry.current?.body!==body)retry.current={body,key:crypto.randomUUID()};
    await request('/api/me/partner/withdrawals',{method:'POST',body,headers:{'Idempotency-Key':retry.current!.key}});
    retry.current=null;setAmount('');setDestination('');setData(null);setMessage('Заявка сохранена; сумма зарезервирована. Выплату проведёт оператор.');await load();
  }catch(e:any){setMessage(e.message)}finally{submitting.current=false;setBusy(false)}}
  function reloadFromButton(event: React.MouseEvent<HTMLButtonElement>) {
    if (document.activeElement === event.currentTarget) region.current?.focus();
    void load();
  }
  return <section className="stack" ref={region} tabIndex={-1} aria-label={label("Партнёрский кабинет")}><h2 className="section-title">{label("Партнёрский кабинет")}</h2>
    {!data && !loadError && <p role="status">{label("Загрузка…")}</p>}
    {message && <p role="status">{label(message)}</p>}
    {loadError && <p role={canReload ? "alert" : "status"}>{label(loadError)}</p>}
    {canReload && <button type="button" className="btn-ghost" onClick={reloadFromButton}>{label("Повторить загрузку")}</button>}
    {data&&<><h3 translate="no">{data.name}</h3><p>{label("Комиссия")} {data.commission_percent}% · {label("Доступно")} {data.balance} {data.currency} · {label(data.enabled?'Активен':'Отключён')}</p>
      <label className="field">{label("Партнёрская ссылка")}<input readOnly value={data.link}/></label>
      <p>{label("Начисления появляются после выдачи подписки. Условия фиксируются при заказе; возврат отменяет комиссию. Покупки партнёра самому себе не учитываются.")}</p>
      <form className="workspace-form" onSubmit={withdraw}><label className="field">{label("Сумма")}<input required type="number" min={1} max={10000000} step="0.01" value={amount} onChange={e=>setAmount(e.target.value)}/></label>
        <label className="field">{label("Реквизиты")}<input required minLength={3} maxLength={255} value={destination} onChange={e=>setDestination(e.target.value)}/></label>
        <button className="btn-primary" disabled={busy||!data.enabled}>{label("Запросить выплату")}</button></form>
      <h3>{label("Последние начисления")}</h3><div className="table-wrap"><table><thead><tr><th>{label("Дата")}</th><th>{label("Сумма")}</th><th>{label("Ставка")}</th><th>{label("Состояние")}</th></tr></thead><tbody>{data.commissions.map((x:any)=><tr key={x.id}><td>{serverDate(x.created_at).toLocaleString(lang)}</td><td>{x.amount} {x.currency}</td><td>{x.percent}%</td><td>{label(commissionStates[x.status] ?? x.status)}</td></tr>)}</tbody></table></div>
      <h3>{label("Заявки на выплату")}</h3><div className="table-wrap"><table><thead><tr><th>№</th><th>{label("Сумма")}</th><th>{label("Состояние")}</th><th>{label("Номер выплаты")}</th></tr></thead><tbody>{data.withdrawals.map((x:any)=><tr key={x.id}><td>{x.id}</td><td>{x.amount} {x.currency}</td><td>{label(withdrawalStates[x.status] ?? x.status)}</td><td translate="no">{x.reference||'—'}</td></tr>)}</tbody></table></div>
    </>}
  </section>;
}
