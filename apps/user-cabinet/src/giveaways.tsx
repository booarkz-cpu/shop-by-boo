import React, {useEffect, useLayoutEffect, useRef, useState} from 'react';
import {serverDate} from "./dates";
import {translate,useLang} from "./i18n";
type RequestFn = (path:string, options?:RequestInit)=>Promise<any>;
const labels:Record<string,string> = {open:'Участие открыто',scheduled:'Скоро',ended:'Участие завершено',full:'Лимит участников',closed:'Акция закрыта',drawn:'Розыгрыш завершён',entered:'Вы участвуете',won:'Вы выиграли',lost:'Без награды',ineligible:'Участие недоступно'};

export function Giveaways({request,reload}:{request:RequestFn;reload:()=>Promise<void>}) {
 const {lang}=useLang();
 const label=(source:string)=>translate(lang,source);
 const [rows,setRows]=useState<any[]>([]),[next,setNext]=useState<number|null>(null),[loading,setLoading]=useState(true),[error,setError]=useState('');
 const pendingPage=useRef<Map<number,any>|null>(null);
 async function load(after=0) {
   const confirmed=new Map<number,any>();
   pendingPage.current=confirmed;
   setLoading(true);
   setError('');
   try {
     const page=await request('/api/me/giveaways?after='+after);
     if(pendingPage.current!==confirmed)return;
     // An entry can be confirmed while a previously requested page is still in flight.
     const items=page.items.map((row:any)=>row.my_entry ? row : confirmed.get(row.id) ?? row);
     setRows(prev=>after?[...prev,...items]:items);
     setNext(page.next_after);
   }catch(e){
     if(pendingPage.current===confirmed)setError(e instanceof Error && e.message ? e.message : 'Не удалось загрузить раздел');
   }finally{
     if(pendingPage.current===confirmed){
       pendingPage.current=null;
       setLoading(false);
     }
   }
 }
 useEffect(()=>{load();return()=>{pendingPage.current=null}},[request]);
 async function onEntry(updated:any){
   pendingPage.current?.set(updated.id,updated);
   setRows(prev=>prev.map(row=>row.id===updated.id?updated:row));
   await reload().catch(()=>{});
 }
 return <section className="stack"><h2 className="section-title">{label('Конкурсы и призы')}</h2><p>{label('Участие бесплатно, один раз на аккаунт. Награда зачисляется на внутренний баланс магазина. Для участия подтвердите email.')}</p>
 {error&&<p role="alert" className="workspace-alert">{label(error)}</p>}{!loading&&!error&&!rows.length&&<p>{label('Опубликованных акций пока нет.')}</p>}
 {rows.map(row=><GiveawayCard key={row.id} row={row} request={request} onDone={onEntry}/>)}
 {loading&&<p role="status">{label('Загрузка…')}</p>}<button className="btn-ghost" disabled={loading} onClick={()=>load()}>{label('Обновить результаты')}</button>{next!=null&&<button className="btn-ghost" disabled={loading} onClick={()=>load(next)}>{label('Показать ещё')}</button>}</section>
}

export function GiveawayCard({row,request,onDone}:{key?:number;row:any;request:RequestFn;onDone:(row:any)=>Promise<void>}) {
 const {lang}=useLang();
 const label=(source:string)=>translate(lang,source);
 const [busy,setBusy]=useState(false),[error,setError]=useState('');const locked=useRef(false);
 const resultRef=useRef<HTMLParagraphElement>(null);
 const returnFocus=useRef(false);
 useLayoutEffect(()=>{
   if(!row.my_entry || !returnFocus.current)return;
   returnFocus.current=false;
   if(document.activeElement===document.body)resultRef.current?.focus();
 },[row.my_entry]);
 async function enter(event:React.MouseEvent<HTMLButtonElement>){
   if(locked.current)return;
   locked.current=true;
   returnFocus.current=document.activeElement===event.currentTarget;
   setBusy(true);
   setError('');
   try{
     const updated=await request(`/api/me/giveaways/${row.id}/enter`,{method:'POST'});
     await onDone(updated);
   }catch(e:any){
     returnFocus.current=false;
     setError(e.message);
   }finally{
     locked.current=false;
     setBusy(false);
   }
 }
 const weights=row.prizes.reduce((total:number,p:any)=>total+p.weight,0);
 return <article className="form-card stack"><h3>{row.title}</h3><p style={{whiteSpace:'pre-wrap'}}>{row.description}</p><p>{label(labels[row.phase]||row.phase)} · {label('{count}/{max} участников').replace('{count}',String(row.entry_count)).replace('{max}',String(row.max_entries))}</p><p>{label('До {date}').replace('{date}',serverDate(row.ends_at).toLocaleString(lang))}{row.require_subscription?' · '+label('нужна действующая подписка'):''}</p>
 {row.kind==='contest'?<p>{label('Победителей: не более {count}. Награда каждому: {amount} {currency}. После окончания оператор проведёт один розыгрыш среди доступных аккаунтов.').replace('{count}',String(row.winners_count)).replace('{amount}',String(row.prizes[0].amount)).replace('{currency}',row.currency)}</p>:<><h4>{label('Колесо призов')}</h4>{row.prizes.map((p:any,i:number)=><p key={i}>{label('{amount} {currency} · вероятность {odds}%').replace('{amount}',String(p.amount)).replace('{currency}',row.currency).replace('{odds}',(100*p.weight/weights).toLocaleString(lang,{minimumFractionDigits:2,maximumFractionDigits:2}))}</p>)}<p>{label('Награду определяет сервер. Повтор запроса возвращает тот же результат.')}</p></>}
 {row.my_entry&&<p role="status" tabIndex={-1} ref={resultRef}>{label(labels[row.my_entry.outcome]||row.my_entry.outcome)}{Number(row.my_entry.reward_amount)>0?(' · '+label('начислено {amount} {currency}').replace('{amount}',String(row.my_entry.reward_amount)).replace('{currency}',row.currency)):''}</p>}
 {error&&<p role="alert" className="workspace-alert">{label(error)}</p>}{!row.my_entry&&row.phase==='open'&&<button type="button" className="btn-primary giveaway-entry" aria-disabled={busy||undefined} aria-busy={busy||undefined} onClick={enter}>{label(busy?'Отправка…':row.kind==='wheel'?'Получить результат колеса':'Участвовать бесплатно')}</button>}</article>
}
