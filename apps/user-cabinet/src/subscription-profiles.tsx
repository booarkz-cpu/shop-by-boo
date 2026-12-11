import React,{useState} from 'react';
import {serverDate} from "./dates";
import {translate,useLang} from "./i18n";
import {subscriptionLimitsLabel} from "./subscription-limits";
type RequestFn=(path:string,options?:RequestInit)=>Promise<any>;
const statusLabels:Record<string,string>={pending:"Ожидает оплаты или выдачи",active:"Активна",expired:"Истекла"};
export function SubscriptionProfiles({profiles,request,reload}:{profiles:any[];request:RequestFn;reload:()=>Promise<void>}){
 const {lang}=useLang();
 const label=(source:string)=>translate(lang,source);
 const [busy,setBusy]=useState(false),[error,setError]=useState(''),[names,setNames]=useState<Record<number,string>>({});
 async function run(path:string,body:any={},method='POST'){if(busy)return;setBusy(true);setError('');try{await request(path,{method,body:JSON.stringify(body)});await reload()}catch(e:any){setError(e.message)}finally{setBusy(false)}}
 return <section className="workspace-history">
  <h3>{label('Мои подписки')}</h3>
  <p className="section-sub">{label("Каждая подписка имеет свой срок, лимиты и ссылку подключения. Выбранная используется в подключении, устройствах и автопродлении. Для отдельной покупки откройте «Тарифы» и выберите «Новая подписка».")}</p>
  {error&&<p className="workspace-alert error" role="alert">{label(error)}</p>}
  {profiles.map(p=>{
   const name=names[p.id]??p.name??'';
   return <article className="workspace-record" key={p.id}><div>
    <strong>{p.name} · {p.plan||label('Тариф №{id}').replace('{id}',String(p.plan_id))}</strong>
    <p>{p.is_primary&&label('Выбрана')+' · '}{label(statusLabels[p.status]||p.status)} · {p.expires_at?serverDate(p.expires_at).toLocaleString(lang):label('Срок не назначен')}</p>
    <p>{subscriptionLimitsLabel(p,lang)}</p>
    <div className="btn-row">
     {!p.is_primary&&<button className="btn-primary" disabled={busy} onClick={()=>run(`/api/me/subscriptions/${p.id}/select`)}>{label('Выбрать подписку')}</button>}
     <label className="field">{label('Название подписки №{id}').replace('{id}',String(p.id))}
      <input maxLength={80} value={name} onChange={e=>setNames({...names,[p.id]:e.target.value})}/>
     </label>
     <button className="btn-ghost" disabled={busy||!name.trim()} onClick={()=>run(`/api/me/subscriptions/${p.id}`,{name:name.trim()},'PUT')}>{label('Сохранить название')}</button>
    </div>
   </div></article>;
  })}
 </section>
}
