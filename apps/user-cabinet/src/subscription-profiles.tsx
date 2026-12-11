import React,{useState} from 'react';
import {serverDate} from "./dates";
import {useLang} from "./i18n";
import {subscriptionLimitsLabel} from "./subscription-limits";
type RequestFn=(path:string,options?:RequestInit)=>Promise<any>;
export function SubscriptionProfiles({profiles,request,reload}:{profiles:any[];request:RequestFn;reload:()=>Promise<void>}){
 const {lang}=useLang();
 const [busy,setBusy]=useState(false),[error,setError]=useState(''),[names,setNames]=useState<Record<number,string>>({});
 async function run(path:string,body:any={},method='POST'){if(busy)return;setBusy(true);setError('');try{await request(path,{method,body:JSON.stringify(body)});await reload()}catch(e:any){setError(e.message)}finally{setBusy(false)}}
 return <section className="workspace-history"><h3>Мои подписки</h3><p className="section-sub">Каждая подписка имеет свой срок, лимиты и ссылку подключения. Выбранная используется в подключении, устройствах и автопродлении. Для отдельной покупки откройте «Тарифы» и выберите «Новая подписка».</p>{error&&<p className="workspace-alert error" role="alert">{error}</p>}{profiles.map(p=><article className="workspace-record" key={p.id}><div><strong>{p.name} · {p.plan||`Тариф №${p.plan_id}`}</strong><p>{p.is_primary?'Выбрана · ':''}{p.status==='pending'?'Ожидает оплаты или выдачи':p.status==='active'?'Активна':p.status==='expired'?'Истекла':p.status} · {p.expires_at?serverDate(p.expires_at).toLocaleString():'Срок не назначен'}</p><p>{subscriptionLimitsLabel(p,lang)}</p><div className="btn-row">{!p.is_primary&&<button className="btn-primary" disabled={busy} onClick={()=>run(`/api/me/subscriptions/${p.id}/select`)}>Выбрать подписку</button>}<label className="field">Название подписки №{p.id}<input maxLength={80} value={names[p.id]??p.name} onChange={e=>setNames({...names,[p.id]:e.target.value})}/></label><button className="btn-ghost" disabled={busy||!(names[p.id]??p.name).trim()} onClick={()=>run(`/api/me/subscriptions/${p.id}`,{name:(names[p.id]??p.name).trim()},'PUT')}>Сохранить название</button></div></div></article>)}</section>
}
