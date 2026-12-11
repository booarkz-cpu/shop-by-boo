import {translate, useLang} from "./i18n";
import {SelectField} from "./components/select-field";
import React, {useState} from 'react';

export function SupportTopology({ticket, thread, request, onComplete}:{ticket:any;thread:any;
  request:(p:string,o?:RequestInit)=>Promise<any>;onComplete:()=>void}) {
  const {lang} = useLang();
  const label = (source: string) => translate(lang, source);
  const [kind,setKind]=useState('merge'),[target,setTarget]=useState(''),[subject,setSubject]=useState('');
  const [ids,setIds]=useState<number[]>([]),[preview,setPreview]=useState<any>(null);
  const [busy,setBusy]=useState(false),[message,setMessage]=useState('');
  const [key,setKey]=useState('');
  const [completedTarget,setCompletedTarget]=useState<number|null>(null);
  const payload={kind,source_id:ticket.id,target_id:kind==='merge'?Number(target)||null:null,
    subject:kind==='split'?subject:'',message_ids:kind==='split'?ids:[]};
  function changed(){setPreview(null);setKey('');setMessage('');setCompletedTarget(null)}
  async function inspect(){setBusy(true);setMessage('');setCompletedTarget(null);try{
    const result=await request('/api/admin/support/topology/preview',{method:'POST',body:JSON.stringify(payload)});
    setPreview(result);setKey(crypto.randomUUID());
  }catch(e:any){setMessage(e.message)}finally{setBusy(false)}}
  async function apply(){setBusy(true);setMessage('');setCompletedTarget(null);try{
    const result=await request('/api/admin/support/topology/apply',{method:'POST',
      body:JSON.stringify({...payload,fingerprint:preview.fingerprint}),headers:{'Idempotency-Key':key}});
    setCompletedTarget(result.target_id);setPreview(null);onComplete();
  }catch(e:any){setMessage(e.message)}finally{setBusy(false)}}
  return <details><summary>{label("Объединить или разделить обращение")}</summary>
    <p>{label("Можно перемещать историю только внутри одного клиентского аккаунта. Вложения сохраняют ID. Перед применением проверьте preview.")}</p>
    <label>{label("Операция")}<SelectField value={kind} disabled={busy} onChange={e=>{setKind(e.target.value);changed()}}>
      <option value="merge">{label("Объединить в другое обращение")}</option><option value="split">{label("Выделить сообщения в новое")}</option></SelectField></label>
    {kind==='merge'?<label>{label("Номер итогового обращения")}<input type="number" min={1} value={target} disabled={busy} onChange={e=>{setTarget(e.target.value);changed()}}/></label>:<>
      <label>{label("Тема нового обращения")}<input maxLength={255} value={subject} disabled={busy} onChange={e=>{setSubject(e.target.value);changed()}}/></label>
      <p>{label("Выберите сообщения из загруженной истории; при необходимости загрузите следующую страницу.")}</p>
      {(thread?.messages||[]).filter((m:any)=>m.id>0).map((m:any)=><label key={m.id}>
        <input type="checkbox" checked={ids.includes(m.id)} disabled={busy} onChange={e=>{setIds(e.target.checked?[...ids,m.id]:ids.filter(x=>x!==m.id));changed()}}/>
        #{m.id} · {label(m.role==='admin'?'Поддержка':'Клиент')} · <span translate="no">{m.body.slice(0,120)}</span></label>)}
    </>}
    <button type="button" disabled={busy} onClick={inspect}>{label("Показать preview")}</button>
    {preview&&<div role="status"><p>{label('Клиент')} #{preview.user_id}. {label('Будут перемещены сообщения')}: {preview.moving_messages.join(', ')||label('нет')}; {label('вложения')}: {preview.moving_attachments.length}.</p>
      {preview.initial_message_copied&&<p>{label("Первое сообщение исходного обращения также будет сохранено. Исходное обращение станет архивным.")}</p>}
      <button type="button" disabled={busy} onClick={apply}>{label("Применить проверенную операцию")}</button></div>}
    {completedTarget!==null&&<p role="status">{label('Готово. Итоговое обращение')} #{completedTarget}</p>}
    {message&&<p role="status">{message}</p>}
  </details>;
}
