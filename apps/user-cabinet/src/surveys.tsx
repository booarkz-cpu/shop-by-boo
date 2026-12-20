import React,{useEffect,useId,useLayoutEffect,useRef,useState} from 'react';
import {serverDate} from "./dates";
import {translate,useLang} from "./i18n";
type RequestFn=(path:string,options?:RequestInit)=>Promise<any>;
const labels:Record<string,string>={open:'Доступен',scheduled:'Скоро начнётся',closed:'Завершён'};
export function Surveys({request,reload}:{request:RequestFn;reload:()=>Promise<void>}){
 const {lang}=useLang();
 const label=(source:string)=>translate(lang,source);
 const [rows,setRows]=useState<any[]>([]),[next,setNext]=useState<number|null>(null),[loading,setLoading]=useState(true);
 const [failure,setFailure]=useState<{after:number;message:string}|null>(null);
 const serial=useRef(0);
 const loadingPage=useRef(false);
 const sectionId=useId();
 const focusAfterLoad=useRef<{from:HTMLButtonElement; id:string}|null>(null);
 const titleId=(id:number)=>`${sectionId}-survey-${id}`;
 useLayoutEffect(()=>{
  const target=focusAfterLoad.current;
  focusAfterLoad.current=null;
  if(target&&(document.activeElement===target.from||document.activeElement===document.body)){
   document.getElementById(target.id)?.focus();
  }
 },[rows,loading]);
 async function load(after=0,from?:HTMLButtonElement){
  if(from&&loadingPage.current)return;
  const n=++serial.current;
  loadingPage.current=true;
  setLoading(true);
  if(!from)setFailure(null);
  try{
   const d=await request('/api/me/surveys?after='+after);
   if(n===serial.current){
    const first=d.items[0];
    if(from&&document.activeElement===from&&(first||d.next_after==null)){
     focusAfterLoad.current={from,id:first?titleId(first.id):sectionId};
    }
    setRows(prev=>after?[...prev,...d.items]:d.items);
    setNext(d.next_after);
    setFailure(null);
   }
  }catch(e){
   if(n===serial.current)setFailure({after,message:e instanceof Error&&e.message?e.message:'Не удалось загрузить раздел'});
  }finally{
   if(n===serial.current){
    loadingPage.current=false;
    setLoading(false);
   }
  }
 }
 useEffect(()=>{load();return()=>{serial.current++}},[request]);
 return <section className="stack"><h2 className="section-title" id={sectionId} tabIndex={-1}>{label('Опросы')}</h2><p>{label('Ответы отправляются один раз. Условия участия и награда указаны в карточке.')}</p>
 {!loading&&!failure&&!rows.length&&<p>{label('Опубликованных опросов пока нет.')}</p>}
 {rows.map(row=><SurveyCard key={row.id} titleId={titleId(row.id)} row={row} request={request} onDone={async updated=>{setRows(prev=>prev.map(r=>r.id===updated.id?updated:r));await reload().catch(()=>{})}}/>)}
 {loading&&<p role="status">{label('Загрузка…')}</p>}
 {failure&&!loading&&<p role="alert" className="workspace-alert">{label(failure.message)}</p>}
 {(failure||next!=null)&&<button type="button" className="btn-ghost"
  aria-disabled={loading||undefined} onClick={e=>void load(failure?.after??next??0,e.currentTarget)}>
  {label(failure?'Повторить загрузку':'Показать ещё')}
 </button>}
 </section>
}
export function SurveyCard({row,request,onDone,titleId}:{key?:string|number;row:any;request:RequestFn;onDone:(updated:any)=>Promise<void>;titleId?:string}){
 const {lang}=useLang();
 const label=(source:string)=>translate(lang,source);
 const [answers,setAnswers]=useState<any[]>(()=>row.my_answers||row.questions.map(()=>({choices:[],text:''}))),[busy,setBusy]=useState(false),[error,setError]=useState('');
 const visibleAnswers=row.submitted ? row.my_answers ?? answers : answers;
 const resultRef=useRef<HTMLParagraphElement>(null);
 const submitRef=useRef<HTMLButtonElement>(null);
 const submittedForm=useRef<HTMLFormElement|null>(null);
 useLayoutEffect(()=>{
   if(!row.submitted || !submittedForm.current)return;
   const form=submittedForm.current;
   submittedForm.current=null;
   if(document.activeElement===document.body || form.contains(document.activeElement))resultRef.current?.focus();
 },[row.submitted]);
 const questionId=useId();
 const [invalidQuestion,setInvalidQuestion]=useState<number|null>(null);
 function isUnanswered(i:number){
  const answer=answers[i];
  return row.questions[i].kind==='text' ? !answer?.text?.trim() : !answer?.choices?.length;
 }
 const invalid=invalidQuestion!==null && isUnanswered(invalidQuestion) ? invalidQuestion : null;
 const locked=useRef(false);const canAnswer=!row.submitted&&row.phase==='open';
 function choice(i:number,option:number,multiple:boolean){setAnswers(prev=>prev.map((a,j)=>j!==i?a:{text:'',choices:multiple?(a.choices.includes(option)?a.choices.filter((x:number)=>x!==option):[...a.choices,option]):[option]}))}
 async function submit(e:React.FormEvent<HTMLFormElement>){
  e.preventDefault();
  if(locked.current || !canAnswer)return;
  setError('');
  const missing=row.questions.findIndex((_:unknown,i:number)=>isUnanswered(i));
  if(missing!==-1){
   setInvalidQuestion(missing);
   e.currentTarget.querySelectorAll('fieldset')[missing]?.querySelector('input')?.focus();
   return;
  }
  setInvalidQuestion(null);
  submittedForm.current=e.currentTarget.contains(document.activeElement) ? e.currentTarget : null;
  locked.current=true;
  if(submittedForm.current)submitRef.current?.focus();
  setBusy(true);
  try{
   const surveyPath=`/api/me/surveys/${row.id}`;
   const updated=await request(surveyPath+'/submit',{method:'POST',body:JSON.stringify({answers})}).catch(async cause=>{
    if(cause?.status!==409)throw cause;
    // A previous POST may have succeeded before its response reached the customer.
    const saved=await request(surveyPath).catch(()=>null);
    if(saved?.id===row.id && saved.submitted===true && Array.isArray(saved.my_answers))return saved;
    throw cause;
   });
   await onDone(updated);
  }catch(e:any){
   submittedForm.current=null;
   setError(e.message);
  }finally{
   locked.current=false;
   setBusy(false);
  }
 }
 return <article className="form-card stack"><h3 id={titleId} tabIndex={titleId?-1:undefined}>{row.title}</h3><p style={{whiteSpace:'pre-wrap'}}>{row.description}</p><p>{label(labels[row.phase]||row.phase)} · {label('до')} {serverDate(row.ends_at).toLocaleString(lang)} · {label('ответов')} {row.response_count}/{row.max_responses}</p>
 {Number(row.reward_amount)>0&&<p>{label('Награда: {amount} {currency} на баланс магазина.').replace('{amount}',String(row.reward_amount)).replace('{currency}',row.currency)}</p>}
 {(row.require_verified_email||row.require_subscription)&&<p className="section-sub">{label('Условия')}: {[row.require_verified_email ? label('подтверждённый email'):'',row.require_subscription ? label('действующая подписка'):''].filter(Boolean).join(', ')}.</p>}
 {row.submitted&&<p role="status" tabIndex={-1} ref={resultRef}>{label('Ответ принят.')}{Number(row.my_reward)>0&&" "+label('Начислено {amount} {currency}.').replace('{amount}',String(row.my_reward)).replace('{currency}',row.currency)}</p>}{invalid!==null&&<p role="alert" id={`${questionId}-error`} className="workspace-alert">{label('Ответьте на каждый вопрос')}</p>}{error&&<p role="alert" className="workspace-alert">{label(error)}</p>}
 <form className="stack" noValidate onSubmit={submit}>{row.questions.map((q:any,i:number)=><fieldset className="stack" key={i} aria-invalid={invalid===i||undefined} aria-describedby={invalid===i?`${questionId}-error`:undefined} disabled={!canAnswer||busy}><legend id={`${questionId}-${i}`}>{i+1}. {q.text}</legend>
 {q.kind==='text'?<label className="field"><span id={`${questionId}-${i}-label`}>{label('Ваш ответ')}</span><input aria-labelledby={`${questionId}-${i} ${questionId}-${i}-label`} value={visibleAnswers[i]?.text||''} required maxLength={1000} onChange={e=>setAnswers(prev=>prev.map((a,j)=>j===i?{choices:[],text:e.target.value}:a))}/></label>:q.options.map((option:string,j:number)=><label key={j}><input type={q.kind==='multiple'?'checkbox':'radio'} name={`survey-${row.id}-question-${i}`} checked={visibleAnswers[i]?.choices.includes(j)||false} onChange={()=>choice(i,j,q.kind==='multiple')}/> {option}</label>)}
 </fieldset>)}{canAnswer&&<button ref={submitRef} type="submit" className="btn-primary survey-submit" aria-disabled={busy||undefined} aria-busy={busy||undefined}>{label(busy?'Отправка…':'Отправить ответы')}</button>}</form>
 {row.statistics&&<section aria-label={label('Результаты опроса')}><h4>{label('Результаты')}</h4>{row.questions.map((q:any,i:number)=><div key={i}><strong>{q.text}</strong>{q.kind==='text'?<p>{label('Текстовых ответов: {count}. Тексты доступны только оператору.').replace('{count}',String(row.statistics[String(i)]?.answered||0))}</p>:q.options.map((option:string,j:number)=>{const count=row.statistics[String(i)]?.[String(j)]||0;return <p key={j}>{option}: {count} ({row.response_count?Math.round(100*count/row.response_count):0}%)</p>})}</div>)}</section>}
 </article>
}
