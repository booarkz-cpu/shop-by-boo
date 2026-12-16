import {AttachmentUpload,AttachmentFiles,MAX_MESSAGE_ATTACHMENTS} from "./support-attachments";
import React, {useEffect, useLayoutEffect, useRef, useState} from "react";
import {translate,useLang} from "./i18n";
import {serverDate} from "./dates";

export function SupportConversation({ticketId,request,onStatusChange}:{key?:string|number;ticketId:number;request:(path:string,options?:RequestInit)=>Promise<any>;onStatusChange?:(status:string)=>void}) {
 const {lang}=useLang();
 const label=(source:string)=>translate(lang,source);
 const [thread,setThread]=useState<any>(null),[body,setBody]=useState(""),[busy,setBusy]=useState(false),[notice,setNotice]=useState("");
 const [error,setError]=useState<{kind:"load"|"send";message:string}|null>(null);
 const [attachments,setAttachments]=useState<any[]>([]),[uploadBusy,setUploadBusy]=useState(false);
 const [sending,setSending]=useState(false);
 const tooManyAttachments=attachments.length>MAX_MESSAGE_ATTACHMENTS;
 const [retryCursor,setRetryCursor]=useState<number|null>(null);
 const serial=useRef(0),locked=useRef(false),retry=useRef<{body:string;fingerprint:string;key:string}|null>(null);
 const submitButton=useRef<HTMLButtonElement>(null),sentNotice=useRef<HTMLParagraphElement>(null);
 const focusSentNotice=useRef(false);
 const canSend=Boolean(!uploadBusy&&!tooManyAttachments&&thread&&!thread.merged_into_id&&body.trim());
 const path=`/api/me/support/tickets/${ticketId}/messages`;
 async function load(after:number|null=null) {
  const n=++serial.current;
  setRetryCursor(null);
  setError(null);
  setBusy(true);
  try {
   const result=await request(after===null ? path : path+`?after=${after}`);
   if(n!==serial.current)return;
   setThread(after===null ? result : {...result,messages:[...thread.messages,...result.messages]});
   onStatusChange?.(result.status);
  }catch(error){
   if(n===serial.current){
    setRetryCursor(after);
    setError({kind:"load",message:error instanceof Error && error.message ? error.message : "Ошибка"});
   }
  }finally{
   if(n===serial.current)setBusy(false);
  }
 }
 useEffect(()=>{load();return()=>{serial.current++}},[ticketId]);
 useLayoutEffect(()=>{
  if(!notice||!focusSentNotice.current)return;
  focusSentNotice.current=false;
  if(document.activeElement===submitButton.current||document.activeElement===document.body)sentNotice.current?.focus();
 },[notice]);
 async function send(e:React.FormEvent) {
  e.preventDefault();
  if(locked.current||busy||!canSend)return;
  locked.current=true;
  setSending(true);
  setBusy(true);
  setRetryCursor(null);
  setError(null);
  setNotice("");
  const submitted=body.trim(),ids=attachments.map(x=>x.id),fingerprint=JSON.stringify({body:submitted,ids});if(retry.current?.fingerprint!==fingerprint)retry.current={body:submitted,fingerprint,key:crypto.randomUUID()};
  try {
   await request(path,{method:"POST",body:JSON.stringify({message:submitted,attachment_ids:ids}),headers:{"Idempotency-Key":retry.current!.key}});
   retry.current=null;
   focusSentNotice.current=document.activeElement===submitButton.current;
   setAttachments([]);
   setBody("");
   setNotice("Сообщение отправлено");
   await load();
  }
  catch(error){
   setError({kind:"send",message:error instanceof Error && error.message ? error.message : "Не удалось отправить сообщение."});
  }finally{locked.current=false;setSending(false);setBusy(false)}
 }
 const submitLabel=error?.kind==="send"?"Повторить отправку":"Отправить сообщение";
 return <section className="support-conversation" aria-label={label("Переписка по обращению {id}").replace("{id}",String(ticketId))}>
  {error&&<div className="workspace-alert error" role="alert">{label(error.message)}{error.kind==="load"&&<button className="btn-ghost" disabled={busy} onClick={()=>load(retryCursor)}>{label("Повторить загрузку")}</button>}</div>}
  {notice&&<p ref={sentNotice} role="status" tabIndex={-1}>{label(notice)}</p>}
  {!thread&&!error&&<p role="status">{label("Загрузка переписки…")}</p>}
  {thread&&<><p>{label(thread.status==="open"?"Ожидает ответа поддержки":"Ответ получен")}</p><div className="support-messages">{thread.messages.map((m:any)=><div className={`support-message ${m.role}`} key={m.id}><strong>{label(m.role==="admin"?"Поддержка":"Вы")}</strong><small>{serverDate(m.created_at).toLocaleString(lang)}</small><p translate="no">{m.body}</p><AttachmentFiles label={label} files={m.attachments} request={request}/></div>)}</div>{thread.next_cursor!==null&&<button className="btn-ghost" disabled={busy} onClick={()=>load(thread.next_cursor)}>{label("Загрузить следующие сообщения")}</button>}</>}
  {thread?.merged_into_id?<p role="status">{label("Обращение объединено с #{id}. Вернитесь к списку и откройте итоговое обращение.").replace("{id}",String(thread.merged_into_id))}</p>:<form className="workspace-form" aria-busy={sending} onSubmit={send}><label className="field">{label("Ответ в обращение #{id}").replace("{id}",String(ticketId))}<textarea required maxLength={5000} value={body} onChange={e=>setBody(e.target.value)} disabled={busy}/></label><AttachmentUpload label={label} ticketId={ticketId} request={request} value={attachments} onChange={setAttachments} onBusyChange={setUploadBusy} disabled={busy}/><p className="section-sub">{label("Ваш ответ снова откроет обращение. Переписка сохранится.")}</p>
   <button ref={submitButton} className="btn-primary support-reply-submit" disabled={!sending&&!canSend} aria-disabled={busy||undefined}>{label(sending?"Отправка…":submitLabel)}</button>
  </form>}
 </section>;
}
