import React,{useLayoutEffect,useRef,useState} from 'react';
type Label=(source:string)=>string;
const originalLabel:Label=source=>source;

export const MAX_MESSAGE_ATTACHMENTS=3;
type RequestFn=(path:string,options?:RequestInit)=>Promise<any>;
export function AttachmentUpload({ticketId,prefix='me',request,value,onChange,onBusyChange,disabled=false,label=originalLabel}:{label?:Label;key?:string|number;ticketId:number;prefix?:string;request:RequestFn;value:any[];onChange:(items:any[])=>void;onBusyChange?:(busy:boolean)=>void;disabled?:boolean}){
 const [busy,setBusy]=useState(false),[error,setError]=useState('');
 // Retry only an unconfirmed upload. A sent message owns its attachments permanently.
 const pendingKeys=useRef(new Map<string,string>()),locked=useRef(false);
 const recoverButton=useRef<HTMLButtonElement>(null);
 const restoreFocus=useRef(false);
 useLayoutEffect(()=>{
  if(busy||!restoreFocus.current)return;
  restoreFocus.current=false;
  const target=recoverButton.current;
  if(target&&!target.disabled&&document.activeElement===document.body)target.focus();
 },[busy,disabled,value]);

 async function upload(files:FileList|null){
  if(!files||locked.current)return;locked.current=true;setBusy(true);onBusyChange?.(true);setError('');const next=[...value];
  try{for(const file of Array.from(files)){
   if(file.size>2*1024*1024)throw Error('Файл должен быть не более 2 МБ');
   if(next.length>=MAX_MESSAGE_ATTACHMENTS)throw Error('К сообщению можно прикрепить до трёх файлов');
   const bytes=await file.arrayBuffer();const digest=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))).map(b=>b.toString(16).padStart(2,'0')).join('');
   if(next.some(x=>x.sha256===digest&&x.name===file.name))continue;
   const fingerprint=file.name+digest;
   const key=pendingKeys.current.get(fingerprint)??crypto.randomUUID();
   pendingKeys.current.set(fingerprint,key);
   const content=await new Promise<string>((resolve,reject)=>{const reader=new FileReader();reader.onload=()=>resolve(String(reader.result).split(',')[1]);reader.onerror=()=>reject(Error('Не удалось прочитать файл'));reader.readAsDataURL(file)});
   const item=await request(`/api/${prefix}/support/tickets/${ticketId}/attachments`,{method:'POST',headers:{'Idempotency-Key':key},body:JSON.stringify({name:file.name,content_base64:content})});
   pendingKeys.current.delete(fingerprint);
   next.push(item);onChange([...next]);
  }}catch(e:any){setError(e.message)}finally{locked.current=false;setBusy(false);onBusyChange?.(false)}
 }
 async function recover(){
  if(locked.current)return;locked.current=true;setBusy(true);onBusyChange?.(true);setError('');
  try{const items=await request(`/api/${prefix}/support/tickets/${ticketId}/attachments/drafts`);
   // A restored draft also confirms an upload whose response was lost.
   for(const item of items)pendingKeys.current.delete(item.name+item.sha256);
   onChange(items);
  }catch(e:any){setError(e.message)}finally{locked.current=false;setBusy(false);onBusyChange?.(false)}
 }
 async function remove(id:number,control:HTMLButtonElement){
  if(disabled||locked.current)return;
  locked.current=true;setBusy(true);onBusyChange?.(true);setError('');
  try{
   await request(`/api/${prefix}/support/attachments/${id}`,{method:'DELETE'});
   restoreFocus.current=document.activeElement===control;
   onChange(value.filter(v=>v.id!==id));
  }catch(e:any){setError(e.message)}finally{locked.current=false;setBusy(false);onBusyChange?.(false)}
 }
 return <div className="support-attachments">
  <button ref={recoverButton} type="button" disabled={disabled||busy} onClick={recover}>{label("Восстановить загруженные файлы")}</button>
  <label>{label("Вложения · PNG, JPEG, PDF, TXT · до 2 МБ")}<input type="file" accept=".png,.jpg,.jpeg,.pdf,.txt" multiple disabled={disabled||busy||value.length>=MAX_MESSAGE_ATTACHMENTS} onChange={e=>{upload(e.target.files);e.target.value=''}}/></label>
  {busy&&<p role="status">{label("Загрузка вложений…")}</p>}
  {error&&<p role="alert">{label(error)}</p>}
  {value.length>MAX_MESSAGE_ATTACHMENTS&&<p role="alert">{label("Удалите лишние файлы: к сообщению можно прикрепить до трёх вложений")}</p>}
  {value.map(x=><div key={x.id}>{x.name} · {Math.ceil(x.size/1024)} {label("КБ")} <button type="button" disabled={disabled} aria-disabled={busy||undefined} aria-label={label("Убрать из сообщения")+" "+x.name} onClick={e=>remove(x.id,e.currentTarget)}>{label("Убрать из сообщения")}</button></div>)}
 </div>;
}
export function AttachmentFiles({files=[],prefix='me',request,label=originalLabel}:{label?:Label;files?:any[];prefix?:string;request:RequestFn}){
 const [error,setError]=useState(''),[busy,setBusy]=useState(false);
 async function download(id:number){if(busy)return;setBusy(true);setError('');try{
  const item=await request(`/api/${prefix}/support/attachments/${id}`);const raw=atob(item.content_base64);
  const bytes=Uint8Array.from(raw,c=>c.charCodeAt(0));const url=URL.createObjectURL(new Blob([bytes],{type:'application/octet-stream'}));
  const link=document.createElement('a');link.href=url;link.download=item.name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
 }catch(e:any){setError(e.message)}finally{setBusy(false)}}
 return <div>{files.map(x=><button type="button" className="btn-ghost" key={x.id} disabled={busy} onClick={()=>download(x.id)}>{x.name} · {Math.ceil(x.size/1024)} {label("КБ")}</button>)}{error&&<p role="alert">{label(error)}</p>}</div>;
}
