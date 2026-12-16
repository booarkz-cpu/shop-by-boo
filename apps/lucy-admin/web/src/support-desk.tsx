import {translate,useLang} from "./i18n";
import {SelectField} from "./components/select-field";
import {SupportTopology} from "./support-topology";
import {AttachmentUpload,AttachmentFiles,MAX_MESSAGE_ATTACHMENTS} from "../../../user-cabinet/src/support-attachments";
import React, {useEffect, useRef, useState} from "react";
import {serverDate} from "../../../user-cabinet/src/dates";
export function SupportDesk({rows,request,reload}:{rows:any[];request:(p:string,o?:RequestInit)=>Promise<any>;reload:()=>void}){
 const {lang}=useLang();
 const label=(source:string)=>translate(lang,source);
 const [filter,setFilter]=useState("open"),[selected,setSelected]=useState<any>(null),[reply,setReply]=useState(""),[thread,setThread]=useState<any>(null),[error,setError]=useState("");
 const [loading,setLoading]=useState(false),[sending,setSending]=useState(false);
 const busy=loading||sending;
 const [attachments,setAttachments]=useState<any[]>([]),[uploadBusy,setUploadBusy]=useState(false);
 const tooManyAttachments=attachments.length>MAX_MESSAGE_ATTACHMENTS;
 const canSend=!!thread&&!thread.merged_into_id&&!busy&&!uploadBusy&&!tooManyAttachments&&!!reply.trim();
 const [aiBusy,setAiBusy]=useState(false),[aiNote,setAiNote]=useState<{source:"llm"|"knowledge";match?:string}|null>(null);
 const draftRequest=useRef(0);
 function invalidateDraft(){
  draftRequest.current++;
  setAiBusy(false);
  setAiNote(null);
 }
 async function aiDraft(ticketId:number){
  const current=++draftRequest.current;
  setAiBusy(true);
  setAiNote(null);
  try{
   const d=await request(`/api/admin/support/tickets/${ticketId}/draft`,{method:"POST"});
   if(current!==draftRequest.current)return;
   setReply(d.draft);
   setAiNote(d.source==="llm"?{source:"llm"}:{source:"knowledge",match:d.matched?.[0]});
  }catch(e:any){
   if(current===draftRequest.current){setFailedPage(undefined);setError(e.message)}
  }finally{
   if(current===draftRequest.current)setAiBusy(false);
  }
 }
 const [failedPage,setFailedPage]=useState<number|null|undefined>(undefined);
 const serial=useRef(0),locked=useRef(false),retry=useRef<{body:string;fingerprint:string;key:string}|null>(null);
 const visible=rows.filter(x=>filter==="all"||x.status===filter);
 async function load(ticketId:number,after:number|null=null){
  const n=++serial.current;setFailedPage(undefined);setLoading(true);setError("");
  try{const value=await request(`/api/admin/support/tickets/${ticketId}/messages`+(after===null?"":`?after=${after}`));if(n===serial.current)setThread(after!==null?{...value,messages:[...thread.messages,...value.messages]}:value)}
  catch(e:any){if(n===serial.current){setFailedPage(after);setError(e.message)}}finally{if(n===serial.current)setLoading(false)}
 }
 useEffect(()=>{if(selected)load(selected.id);return()=>{serial.current++}},[selected?.id]);
 function open(ticket:any){invalidateDraft();serial.current++;setSelected(ticket);setFailedPage(undefined);setThread(null);setReply("");setAttachments([]);retry.current=null;setError("")}
 async function send(e:React.FormEvent){
  e.preventDefault();
  if(locked.current||!canSend)return;
  invalidateDraft();
  locked.current=true;
  setSending(true);
  setError("");
  try{
   const body=reply.trim(),ticketId=selected.id,ids=attachments.map(x=>x.id);
   const fingerprint=JSON.stringify({body,ids});
   if(retry.current?.fingerprint!==fingerprint)retry.current={body,fingerprint,key:crypto.randomUUID()};
   await request(`/api/admin/support/tickets/${ticketId}/reply`,{
    method:"POST",body:JSON.stringify({reply:body,attachment_ids:ids}),
    headers:{"Idempotency-Key":retry.current.key}
   });
   setReply("");
   setAttachments([]);
   retry.current=null;
   setSending(false);
   await load(ticketId);
   reload();
  }catch(e:any){setSending(false);setFailedPage(undefined);setError(e.message)}
  finally{locked.current=false}
 }
 return <div className="customer-desk"><div className="card"><h2>Обращения клиентов</h2><p>Ответ появится в кабинете, Mini App и уведомлениях клиента. Новый ответ клиента снова открывает обращение.</p><label>Показать<SelectField value={filter} onChange={e=>setFilter(e.target.value)}><option value="open">Открытые</option><option value="resolved">Решённые</option><option value="all">Все</option></SelectField></label>{error&&<p className="error" role="alert">{error}{selected&&failedPage!==undefined&&<button type="button" disabled={busy} onClick={()=>load(selected.id,failedPage)}>{label("Повторить загрузку")}</button>}</p>}</div>
 {selected?<form className="card" onSubmit={send}><div className="toolbar"><h3>#{selected.id} · <span translate="no">{selected.subject}</span></h3><button type="button" disabled={busy||uploadBusy} onClick={()=>open(null)}>{label("К списку")}</button></div><p>{label("Клиент")} #{selected.user_id}</p>{thread?<><p>{label(thread.status==="resolved"?"Решено":"Открыто")}</p><div className="support-messages">{thread.messages.map((m:any)=><div className={`support-message ${m.role}`} key={m.id}><strong>{label(m.role==="admin"?"Поддержка":"Клиент")}</strong><small>{serverDate(m.created_at).toLocaleString(lang)}</small><p translate="no">{m.body}</p><AttachmentFiles label={label} files={m.attachments} prefix="admin" request={request}/></div>)}</div>{thread.next_cursor!==null&&<button type="button" disabled={busy} onClick={()=>load(selected.id,thread.next_cursor)}>{label("Загрузить следующие сообщения")}</button>}</>:!error&&<p role="status">{label("Загрузка переписки…")}</p>}{thread?.merged_into_id?<p>{label("Обращение объединено с #{id}. Откройте его из списка.").replace("{id}",String(thread.merged_into_id))}</p>:<SupportTopology ticket={selected} thread={thread} request={request} onComplete={()=>{load(selected.id);reload()}}/>}<div className="toolbar"><span className="muted">{aiNote && label(aiNote.source==="llm"?"Черновик от ИИ — проверьте перед отправкой":"Черновик из базы знаний")}{aiNote?.match && <>: «<span translate="no">{aiNote.match}</span>»</>}</span><button type="button" disabled={busy||aiBusy} onClick={()=>aiDraft(selected.id)}>{label(aiBusy?"Готовлю черновик…":"Черновик ответа (ИИ)")}</button></div><label>{label("Ответ")}<textarea required maxLength={10000} value={reply} onChange={e=>{invalidateDraft();setReply(e.target.value)}} disabled={busy}/></label><AttachmentUpload label={label} key={selected.id} ticketId={selected.id} prefix="admin" request={request} value={attachments} onChange={setAttachments} onBusyChange={setUploadBusy} disabled={busy}/>
  <button type="submit" className="primary" disabled={!canSend}>{label(sending?"Отправка…":"Отправить ответ")}</button>
 </form>:<div className="card table-card"><div className="table-wrap"><table><thead><tr><th>№</th><th>{label("Клиент")}</th><th>{label("Тема")}</th><th>{label("Статус")}</th><th/></tr></thead><tbody>{visible.map(x=><tr key={x.id}><td>{x.id}</td><td>{x.user_id}</td><td translate="no">{x.subject}</td><td>{label(x.status==="resolved"?"Решено":"Открыто")}</td><td><button onClick={()=>open(x)}>{label("Открыть")}</button></td></tr>)}{!visible.length&&<tr><td colSpan={5} className="empty-state">{label("Обращений пока нет")}</td></tr>}</tbody></table></div></div>}</div>
}
