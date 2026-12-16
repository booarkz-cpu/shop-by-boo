import {ReferralContest, validPaymentId} from "./insights";
import React, {useEffect, useId, useRef, useState} from "react";
import {SubscriptionCommerce} from "./subscription-commerce";
import {ReferralNetwork} from "./referral-network";
import {SupportConversation} from "./support-conversation";
import {MyReceipts} from "./receipts";
import {TributeTopUp} from "./tribute";
import {FreezeSection} from "./freeze";
import {LoyaltySection} from "./loyalty";
import {FeedbackPrompt} from "./feedback";
import {FilterSection} from "./filter";
import {SessionsList} from "./cabinet-security";
import {subscriptionLimitsLabel} from "./subscription-limits";
import {translate, useLang} from "./i18n";
import {useServerDates} from "./use-server-dates";

type RequestFn = (path: string, options?: RequestInit) => Promise<any>;
type Props = {onLoginChange?: (emailChanged: boolean) => void;syncRevision?:number;key?:string;paymentId?:number;compact?:boolean;withdraw?:boolean;ticketForm?:boolean;kind: string; request: RequestFn; reload: () => Promise<void>; plans: any[]; provider: string; providers: string[]; currency: string; api: string; botUsername?:string};
const LABELS: Record<string,string> = {pending:"Ожидает оплаты",creating:"Создаётся",creation_unknown:"Требует сверки",paid:"Оплачен",fulfilled:"Доступ выдан",failed:"Ошибка",completed:"Завершено",processing:"Обрабатывается",queued:"В очереди",refunded:"Возвращён",active:"Активна",cancel_scheduled:"Отмена запланирована",frozen:"Заморожена",expired:"Истекла",ready:"Готов к передаче",used:"Активирован",requested:"Запрошено",approved:"Одобрено",rejected:"Отклонено",disabled:"Отключено",open:"Открыто",closed:"Закрыто",resolved:"Решено",survey_reward:"Награда за опрос",wallet_import:"Перенос начального баланса",wallet_topup:"Пополнение",wallet_spend:"Покупка подписки",gift_purchase:"Покупка подарка",wallet_topup_refund:"Возврат пополнения",gift_card:"Подарочная карта",wallet_purchase_refund:"Возврат покупки"};
const label = (v:string = "") => /^reward_level_[2-5]$/.test(v)?`Награда, уровень ${v.slice(-1)}`:/^refund_level_[2-5]$/.test(v)?`Отмена награды, уровень ${v.slice(-1)}`:v==="reward"?"Реферальная награда":v.startsWith("refund_reversal:")?"Отмена реферальной награды":LABELS[v] || v || "—";
const CANCEL_REASONS:[string,string][]=[["price","Дорого"],["speed","Низкая скорость"],["stability","Нестабильно работает"],["not_needed","Больше не нужен VPN"],["other_service","Перешёл к другому сервису"],["other","Другое"]];
const partnerSlug=()=>typeof location==="undefined"?"":new URLSearchParams(location.search).get("partner")||"";
const AGENTS:Record<string,string>={yookassa:"YooKassa",rollypay:"RollyPay",platega:"Platega",cryptobot:"Криптовалюта (CryptoBot)",freekassa:"Карта или СБП (Freekassa)",cloudpayments:"Карта или СБП (CloudPayments)",lava:"Карта или СБП (Lava)",pal24:"Карта или СБП (Pal24)",mulenpay:"Карта или СБП (Mulen Pay)",wata:"Карта или СБП (WATA)",antilopay:"Карта или СБП (Antilopay)",aurapay:"Карта или СБП (AuraPay)",anore:"Карта или СБП (Anore)",cashera:"Карта или СБП (Cashera)",paritypay:"Карта или СБП (ParityPay)",sandbox:"Тестовый платёж"};
const PATHS:Record<string,string[]>={wallet:["/api/me/wallet/history"],payments:["/api/me/billing-center"],subscription:["/api/me/billing-center","/api/me/auto-renew"],gifts:["/api/me/gifts"],referral:["/api/me/referral","/api/me/referral/ledger","/api/me/referral/withdrawals","/api/me/referral/network"],security:["/api/me/security-center"],notifications:["/api/me/notifications"],support:["/api/me/support/tickets"]};

export function Workspace({onLoginChange, syncRevision = 0,paymentId,compact,withdraw=true,ticketForm=true,kind,request,reload,plans,provider,providers,currency,api,botUsername}:Props) {
 const {dateTime: date} = useServerDates();
 const {lang}=useLang();
 const [data,setData]=useState<any[]>([]),[loading,setLoading]=useState(true),[error,setError]=useState(""),[notice,setNotice]=useState(""),[busy,setBusy]=useState(false);
 const [amount,setAmount]=useState("500"),[agent,setAgent]=useState(provider),[code,setCode]=useState(""),[plan,setPlan]=useState(""),[destination,setDestination]=useState(""),[subject,setSubject]=useState(""),[message,setMessage]=useState("");
 const [giftNew,setGiftNew]=useState(false);
 const [cancelOpen,setCancelOpen]=useState(false),[reason,setReason]=useState("price"),[comment,setComment]=useState("");
 const [supportTicket,setSupportTicket]=useState<number|null>(null);
 const serial=useRef(0), locked=useRef(false), keys=useRef<Record<string,string>>({});
 useEffect(()=>{setAgent(providers.includes(provider)?provider:providers[0]||"")},[provider,providers.join(",")]);
 const securityHeading = useRef<HTMLHeadingElement>(null);
 const securityRetry = useRef<HTMLButtonElement>(null);
 const focusAfterRetry = useRef(false);
 useEffect(() => {
  if (kind !== "security") {
   focusAfterRetry.current = false;
   return;
  }
  if (!focusAfterRetry.current || loading) return;
  focusAfterRetry.current = false;
  // A refresh unmounts its button. Leave focus alone if the user moved elsewhere.
  if (document.activeElement === document.body) {
   (error ? securityRetry : securityHeading).current?.focus();
  }
 }, [kind, loading, error, data]);
 function retryLoad() {
  focusAfterRetry.current = kind === "security";
  void load();
 }
 async function load(showLoading = true) {
  const requestNumber = ++serial.current;
  if (showLoading) setLoading(true);
  setError("");
  try {
   const values = await Promise.all((PATHS[kind] || []).map(path => {
    const target = kind === "payments" && path === "/api/me/billing-center" && paymentId;
    return request(target ? `${path}?payment_id=${target}` : path);
   }));
   if (kind === "notifications" && !isNotificationPage(values[0])) throw new Error("Invalid notifications");
   if (kind === "payments" && !validHistory(values[0])) throw new Error("Invalid payment history");
   if (requestNumber === serial.current) setData(values);
  } catch (error: any) {
   if (requestNumber === serial.current) {
    setError(kind === "payments" ? "Не удалось загрузить историю платежей."
      : kind === "notifications" ? "Не удалось загрузить уведомления."
      : kind === "security" ? "Не удалось загрузить настройки безопасности." : error.message);
   }
  } finally {
   if (requestNumber === serial.current) setLoading(false);
  }
 }
 function refreshLogin(provider: UnlinkProvider, showLoading: boolean) {
  const emailChanged = provider === "replace";
  onLoginChange?.(emailChanged);
  if (showLoading) retryLoad();
  else void load(false);
  if (emailChanged) void reload().catch(() => setError("Не удалось загрузить настройки безопасности."));
 }
 const securityRevision = kind === "security" ? syncRevision : 0;
 useEffect(()=>{load();return()=>{serial.current++}},[kind, paymentId, securityRevision]);
 async function run(path:string,body:any={},method="POST",idempotent=false){
  if(locked.current)return;locked.current=true;setBusy(true);setError("");setNotice("");
  const fingerprint=path+JSON.stringify(body);if(idempotent&&!keys.current[fingerprint])keys.current[fingerprint]=crypto.randomUUID();
  try{const result=await request(path,{method,body:method==="DELETE"?undefined:JSON.stringify(body),headers:idempotent?{"Idempotency-Key":keys.current[fingerprint]}:{}});
   delete keys.current[fingerprint];
   if(path==="/api/me/security/revoke-all"){location.reload();return true}
   if(result.url){const url=new URL(result.url,location.origin);if(url.protocol!=="https:"&&url.origin!==location.origin)throw Error("Некорректная ссылка оплаты");location.assign(url.href);return}
   setNotice(result.code?`Подарок создан. Код: ${result.code}`:result.already_redeemed?"Этот подарок уже активирован вашим аккаунтом":"Изменения сохранены");setCode("");await reload();await load();return true;
  }catch(e:any){setError(e.message)}finally{locked.current=false;setBusy(false)}
 }
 async function submitSupportTicket(event: React.FormEvent) {
  event.preventDefault();
  if (locked.current) return;
  setError("");
  setNotice("");
  const draft = {subject: subject.trim(), message: message.trim()};
  if (!draft.subject || !draft.message) {
   setError("Укажите тему и сообщение");
   return;
  }
  locked.current = true;
  setBusy(true);
  try {
   await request(PATHS.support[0], {method: "POST", body: JSON.stringify(draft)});
   setSubject("");
   setMessage("");
   setNotice("Обращение отправлено.");
   await load(false);
  } catch (error) {
   setError(error instanceof Error && error.message ? error.message : "Не удалось отправить обращение.");
  } finally {
   locked.current = false;
   setBusy(false);
  }
 }
 async function copy(value:string){try{await navigator.clipboard.writeText(value);setNotice("Скопировано")}catch{setError("Не удалось скопировать. Выделите текст и скопируйте вручную.")}}
 if (kind === "payments") {
  return <PaymentHistory request={request} api={api} paymentId={paymentId} history={data[0]}
    loading={loading} error={error} retry={() => void load()}/>;
 }
 const sub=data[0]?.subscription,renew=data[1]||{},ref=data[0]||{};
 const paymentChoice=<label className="field">Способ оплаты<select value={agent} onChange={e=>setAgent(e.target.value)}>{providers.map(p=><option key={p} value={p}>{AGENTS[p]||p}</option>)}</select>{!providers.length&&<small>Платёжные агенты временно недоступны</small>}</label>;
 return <div className="workspace-section">
  {kind === "notifications" && <AccountPushPreference request={request} revision={syncRevision}/>}
  {error&&<div className="workspace-alert error" role="alert">{(kind === "support" || kind === "notifications" || kind === "security") ? translate(lang, error) : error}<button ref={securityRetry} className="btn-ghost" onClick={retryLoad}>{(kind === "support" || kind === "notifications" || kind === "security") ? translate(lang, "Обновить данные") : "Обновить данные"}</button></div>}{notice&&<div className="workspace-alert" role="status">{kind === "support" || kind === "security" ? translate(lang, notice) : notice}</div>}
  {kind === "security" && !loading && !error && <LoginMethodInventory heading={securityHeading} inventory={data[0]?.login_methods} retained={data[0]?.retained_logins}
    request={request} onRefresh={provider => {
      refreshLogin(provider, true);
    }} onUnlinked={provider => {
      setNotice(UNLINK_TEXT[provider].done);
      refreshLogin(provider, false);
    }}/>}
  {loading?<p role="status">Загрузка…</p>:<>
   {kind==="wallet"&&<>{!compact&&<><div className="workspace-balance"><span>Баланс кошелька</span><strong>{data[0]?.balance||"0.00"} {currency}</strong><p>Пополните баланс для покупки подписки или подарка.</p></div><form className="workspace-form" onSubmit={e=>{e.preventDefault();run("/api/me/wallet/topup",{amount:Number(amount),provider:agent},"POST",true)}}><label className="field">Сумма пополнения<input type="number" min="50" max="100000" step="0.01" required value={amount} onChange={e=>setAmount(e.target.value)}/></label>{paymentChoice}<button className="btn-primary" disabled={busy||!agent}>Пополнить</button></form><TributeTopUp url={data[0]?.tribute?.url} telegramLinked={!!data[0]?.tribute?.telegram_linked}/><h3>Активировать подарочную карту</h3><form className="workspace-form" onSubmit={e=>{e.preventDefault();run("/api/me/payment/gift-card/redeem",{code:code.trim()})}}><label className="field">Код карты<input value={code} onChange={e=>setCode(e.target.value)} required maxLength={128}/></label><button className="btn-primary" disabled={busy}>Зачислить на баланс</button></form></>}<History title="Операции кошелька" rows={data[0]?.items} columns={[["created_at","Дата"],["kind","Операция"],["direction","Направление"],["amount","Сумма"],["currency","Валюта"]]}/></>}
   {kind==="subscription"&&<><div className="workspace-balance"><span>Ваша подписка</span><strong>{label(sub?.status)}</strong><p>Действует до {date(sub?.expires_at)}</p>{sub?.scheduled_cancel_at&&<p>Отмена запланирована на {date(sub.scheduled_cancel_at)}</p>}</div>{sub&&<div className="btn-row"><button className="btn-ghost" disabled={busy} onClick={()=>{if(sub.status==="cancel_scheduled")run("/api/me/subscription/lifecycle",{action:"resume"});else setCancelOpen(!cancelOpen)}}>{sub.status==="cancel_scheduled"?"Возобновить подписку":"Отменить после окончания"}</button></div>}{sub&&cancelOpen&&sub.status!=="cancel_scheduled"&&<form className="workspace-form cancel-survey" onSubmit={async e=>{e.preventDefault();if(await run("/api/me/subscription/lifecycle",{action:"cancel",reason,comment:comment.trim()})){setCancelOpen(false);setComment("")}}}><p className="section-sub">Подписка будет работать до конца оплаченного срока. Подскажите, почему уходите — это поможет нам стать лучше.</p><label className="field">Причина<select value={reason} onChange={e=>setReason(e.target.value)}>{CANCEL_REASONS.map(([k,v])=><option key={k} value={k}>{v}</option>)}</select></label><label className="field">Комментарий (необязательно)<textarea maxLength={500} value={comment} onChange={e=>setComment(e.target.value)}/></label><div className="btn-row"><button className="btn-primary" disabled={busy}>Отменить подписку</button><button type="button" className="btn-ghost" onClick={()=>setCancelOpen(false)}>Остаться</button></div></form>}{sub?null:<p>Выберите тариф, чтобы подключить VPN.</p>}<LoyaltySection request={request}/>
    {Number.isSafeInteger(sub?.id) && sub.id > 0 && (
      <React.Fragment key={sub.id}>
        <FilterSection request={request} subscriptionId={sub.id}/>
        <FreezeSection request={request} reload={reload} subscriptionId={sub.id}/>
      </React.Fragment>
    )}
    <h3>Автопродление</h3>{renew.renewal_terms&&<p>Следующее продление: {renew.renewal_terms.amount} {renew.renewal_terms.currency}, {renew.renewal_terms.days} дней · {subscriptionLimitsLabel(renew.renewal_terms,lang)}</p>}<p>{renew.enabled?"Включено":"Выключено"} · сохранённый способ {renew.configured?"подключён":"отсутствует"}</p><p className="section-sub">Автопродление доступно через YooKassa после сохранения способа оплаты.</p><div className="btn-row"><button className="btn-primary" disabled={busy||(!renew.enabled&&!renew.configured)} onClick={()=>run("/api/me/auto-renew",{enabled:!renew.enabled},"PUT")}>{renew.enabled?"Отключить автопродление":"Включить автопродление"}</button>{renew.configured&&<button className="btn-ghost" disabled={busy} onClick={()=>confirm("Удалить сохранённый способ оплаты?")&&run("/api/me/auto-renew/method",{},"DELETE")}>Удалить способ оплаты</button>}</div>{renew.last_error&&<p className="error">{renew.last_error}</p>}{sub&&["active","cancel_scheduled"].includes(sub.status)&&<SubscriptionCommerce request={request} reload={reload}/>}</>}
   {kind==="gifts"&&<><h3>Активировать подарок</h3><form className="workspace-form" onSubmit={e=>{e.preventDefault();run("/api/me/gifts/redeem",{code:code.trim(),new_subscription:giftNew})}}><label className="field">Подарочный код<input value={code} onChange={e=>setCode(e.target.value)} required maxLength={64} placeholder="GIFT_…"/></label><label><input type="checkbox" checked={giftNew} onChange={e=>setGiftNew(e.target.checked)}/> Создать отдельную подписку для подарка</label><button className="btn-primary" disabled={busy}>Активировать</button></form><h3>Подарить подписку</h3><p className="section-sub">Стоимость списывается с кошелька. Покупатель не может активировать свой подарок.</p><form className="workspace-form" onSubmit={e=>{e.preventDefault();run("/api/me/gifts/purchase",{plan_id:Number(plan),...(partnerSlug()?{reseller_slug:partnerSlug()}:{})},"POST",true)}}><label className="field">Тариф<select value={plan} onChange={e=>setPlan(e.target.value)} required><option value="">Выберите тариф</option>{plans.map(p=><option key={p.id} value={p.id}>{p.name} · {p.price} {currency}</option>)}</select></label><button className="btn-primary" disabled={busy||!plan}>Купить в подарок</button></form><h3>Мои подарки</h3>{!(data[0]||[]).length&&<p className="section-sub">Вы ещё не покупали подарки.</p>}{(data[0]||[]).map((gift:any)=><article className="workspace-record" key={gift.id}><div><strong>{gift.plan}</strong><p>{label(gift.status)} · {date(gift.created_at)}</p>{gift.code&&<code>{gift.code}</code>}</div>{gift.code&&<button className="btn-ghost" onClick={()=>copy(gift.code)}>Скопировать код</button>}</article>)}</>}
   {kind==="referral"&&<><div className="metrics"><div className="metric"><span className="label">Приглашения с оплатой</span><strong className="value">{ref.referred_count||0}</strong></div><div className="metric"><span className="label">Начислено</span><strong className="value">{ref.reward_total||0} {currency}</strong></div><div className="metric"><span className="label">Доступно к выводу</span><strong className="value">{ref.balance||0} {currency}</strong></div></div><h3>Ваш код приглашения</h3><div className="btn-row"><code>{ref.code||"—"}</code><button className="btn-ghost" disabled={!ref.code} onClick={()=>copy(ref.code)}>Скопировать</button></div>{!compact&&botUsername&&<div className="btn-row"><button className="btn-primary" disabled={!ref.code} onClick={()=>copy(`https://t.me/${botUsername}?start=ref_${ref.code}`)}>Скопировать ссылку приглашения</button></div>}{!compact&&<p>Вознаграждение по уровням: {(ref.level_percentages||[ref.reward_percent||0]).join("% / ")}%</p>}<ReferralNetwork data={data[3]}/><ReferralContest request={request}/>{withdraw&&<><h3>Запросить выплату</h3><form className="workspace-form" onSubmit={e=>{e.preventDefault();run("/api/me/referral/withdrawals",{amount:Number(amount),destination},"POST",true)}}><label className="field">Сумма<input type="number" min="1" max={ref.balance||0} step="0.01" value={amount} onChange={e=>setAmount(e.target.value)} required/></label><label className="field">Реквизиты<input value={destination} onChange={e=>setDestination(e.target.value)} required maxLength={255}/></label><button className="btn-primary" disabled={busy||Number(amount)>Number(ref.balance||0)}>Запросить</button></form></>}<History title="Мои выплаты" rows={data[2]} columns={[["id","№"],["amount","Сумма"],["status","Статус"],["created_at","Дата"]]}/><History title="Начисления" rows={data[1]} columns={[["created_at","Дата"],["amount","Сумма"],["kind","Операция"]]}/></>}
   {kind==="security"&&<><h3>Активные сессии</h3><p className="section-sub">После отзыва всех сессий потребуется снова войти в кабинет и приложения.</p><button className="btn-ghost" disabled={busy} onClick={async()=>{if(!confirm("Выйти из всех сессий и приложений?"))return;await run("/api/me/security/revoke-all")}}>Выйти на всех устройствах</button><SessionsList request={request} onCurrentRevoked={()=>location.reload()}/><History title="История входов" rows={data[0]?.sessions} columns={[["ip","IP"],["created_at","Вход"],["last_seen_at","Активность"],["revoked_at","Отозвана"]]}/><History title="События безопасности" rows={data[0]?.events} columns={[["action","Событие"],["created_at","Дата"]]}/></>}
   {kind === "notifications" && !error && <NotificationHistory initial={data[0]} request={request}/>}
   {kind==="support"&&<><FeedbackPrompt request={request}/>{ticketForm&&<>
    <h3>{translate(lang, "Новое обращение")}</h3>
    <form className="workspace-form" onSubmit={submitSupportTicket}>
     <label className="field">{translate(lang, "Тема")}
      <input required value={subject} readOnly={busy} onChange={event => setSubject(event.target.value)} maxLength={255}/>
     </label>
     <label className="field">{translate(lang, "Сообщение")}
      <textarea required value={message} readOnly={busy} onChange={event => setMessage(event.target.value)} maxLength={5000}/>
     </label>
     <button className="btn-primary" disabled={busy} aria-busy={busy}>{translate(lang, "Отправить")}</button>
     {busy && !notice ? <p className="muted" role="status">{translate(lang, "Отправляем обращение…")}</p> : null}
    </form>
   </>}<h3>{translate(lang, "Мои обращения")}</h3>{!(data[0]||[]).length&&<p>{translate(lang, "Обращений пока нет.")}</p>}{(data[0]||[]).map((ticket:any)=><article className="workspace-record" key={ticket.id}><div><strong>#{ticket.id} · {ticket.subject}</strong><p>{ticket.message}</p><span>{label(ticket.status)} · {date(ticket.created_at)}</span>{ticket.admin_reply&&supportTicket!==ticket.id&&<div className="workspace-alert"><b>Последний ответ поддержки</b><p>{ticket.admin_reply}</p></div>}<button className="btn-ghost" onClick={()=>setSupportTicket(supportTicket===ticket.id?null:ticket.id)}>{supportTicket===ticket.id?"Закрыть переписку":"Открыть переписку"}</button>{supportTicket===ticket.id&&<SupportConversation key={ticket.id} ticketId={ticket.id} request={request} onStatusChange={status=>setData(prev=>[prev[0].map((row:any)=>row.id===ticket.id?{...row,status}:row)])}/>}</div></article>)}</>}
  </>}
 </div>;
}
const TONES:Record<string,string>={paid:"ok",fulfilled:"ok",completed:"ok",active:"ok",approved:"ok",resolved:"ok",used:"ok",pending:"warn",processing:"warn",queued:"warn",creating:"warn",requested:"warn",creation_unknown:"warn",cancel_scheduled:"warn",frozen:"warn",failed:"danger",rejected:"danger",expired:"danger",refunded:"danger"};
function toneOf(key:string,value:unknown){return key==="status"||key==="fulfillment_status"?TONES[String(value)]:undefined}
const pushPreferencePath = "/api/me/push/preferences";

async function readPushPreference(request: RequestFn): Promise<boolean | null> {
  try {
    const data = await request(pushPreferencePath);
    return typeof data?.enabled === "boolean" ? data.enabled : null;
  } catch {
    return null;
  }
}

// The account setting is independent of the inbox and each phone's permissions.
function AccountPushPreference({request, revision}: {request: RequestFn; revision: number}) {
  const {lang} = useLang();
  const t = (source: string) => translate(lang, source);
  const description = useId();
  const [enabled, setEnabled] = useState<boolean | null>(null);
  const [phase, setPhase] = useState<"loading" | "ready" | "saving" | "checking" | "rejected">("loading");
  const pending = useRef(false);

  const busy = phase === "saving" || phase === "checking";
  const checkedRevision = useRef(-1);

  // A sync event is a hint. Re-read only the preference, never reset inbox pagination.
  // A local write supersedes a pending read. Process any newer revision after the write.
  useEffect(() => {
    if (busy || checkedRevision.current === revision) return;
    let active = true;
    void readPushPreference(request).then(value => {
      if (!active || pending.current) return;
      checkedRevision.current = revision;
      setEnabled(value);
      setPhase(current => current === "rejected" && value === enabled && value !== null ? current : "ready");
    });
    return () => { active = false; };
  }, [request, revision, busy, enabled]);

  async function change() {
    if (pending.current) return;
    pending.current = true;
    try {
      if (enabled === null) {
        setPhase("checking");
        setEnabled(await readPushPreference(request));
        setPhase("ready");
        return;
      }
      const desired = !enabled;
      setPhase("saving");
      try {
        const saved = await request(pushPreferencePath, {
          method: "PUT", body: JSON.stringify({enabled: desired}),
        });
        if (saved?.enabled === desired) {
          setEnabled(desired);
          setPhase("ready");
          return;
        }
      } catch {
        // The server might have committed the update before the connection failed.
      }
      setPhase("checking");
      const actual = await readPushPreference(request);
      setEnabled(actual);
      setPhase(actual === enabled ? "rejected" : "ready");
    } finally {
      pending.current = false;
    }
  }

  const label = t("Push-уведомления аккаунта");
  return <section className="account-push" aria-label={label}>
    {phase === "loading" ? <span role="status">{t("Загружаем настройку push…")}</span> : <>
      {enabled === null && <strong>{label}</strong>}
      <button key="preference" type="button" className={enabled === null ? "btn-ghost" : "push-switch"}
        role={enabled === null ? undefined : "switch"} aria-checked={enabled ?? undefined}
        aria-describedby={description} aria-disabled={busy} aria-busy={busy} onClick={change}>
        {enabled === null ? t("Проверить настройку") : label}
        {enabled !== null && <span aria-hidden="true" className="push-track" />}
      </button>
      <p id={description}>{t("Управляет push на всех устройствах аккаунта. Настройки отдельных устройств и история уведомлений сохраняются.")}</p>
      {busy && <span role="status">{t(phase === "saving" ? "Сохраняем настройку…" : "Проверяем настройку…")}</span>}
      {enabled === null && !busy && <div className="workspace-alert error" role="alert">
        {t("Не удалось проверить, включены ли push-уведомления.")}
      </div>}
      {phase === "rejected" && <div className="workspace-alert error" role="alert">
        {t("Не удалось изменить настройку. Попробуйте ещё раз.")}
      </div>}
    </>}
  </section>;
}

type InboxRow = {id: number; title: string; body?: string; created_at?: string; read: boolean};
const notificationPageSize = 100;

function isNotificationPage(rows: unknown, before = Infinity): rows is InboxRow[] {
  if (!Array.isArray(rows) || rows.length > notificationPageSize) return false;
  return rows.every((row, i) => Number.isSafeInteger(row?.id) && row.id > 0 && row.id <= 2_147_483_647 &&
    row.id < (i === 0 ? before : rows[i - 1].id) && typeof row.title === "string" &&
    (row.body == null || typeof row.body === "string") && typeof row.read === "boolean");
}

function NotificationHistory({initial, request}: {initial: InboxRow[]; request: RequestFn}) {
  const {lang} = useLang();
  const t = (source: string) => translate(lang, source);
  const {dateTime: date} = useServerDates();
  const headingId = useId();
  const [rows, setRows] = useState(initial);
  const [hasMore, setHasMore] = useState(initial.length === notificationPageSize);
  const [loading, setLoading] = useState(false);
  const [pageFailed, setPageFailed] = useState(false);
  const [marking, setMarking] = useState(false);
  const [readResult, setReadResult] = useState<"ok" | "error" | null>(null);
  const loadingRef = useRef(false);
  const markingRef = useRef(false);
  const focusNext = useRef<number | null>(null);
  const end = useRef<HTMLParagraphElement>(null);

  useEffect(() => {
    if (focusNext.current === 0) {
      end.current?.focus();
      focusNext.current = null;
    }
  }, [hasMore]);

  async function loadOlder(trigger: HTMLButtonElement) {
    if (loadingRef.current || !hasMore) return;
    loadingRef.current = true;
    setLoading(true);
    setPageFailed(false);
    const before = rows[rows.length - 1].id;
    try {
      const page = await request(`/api/me/notifications?before_id=${before}`);
      if (!isNotificationPage(page, before)) throw new Error("Invalid notification page");
      if (trigger.ownerDocument.activeElement === trigger) focusNext.current = page[0]?.id ?? 0;
      setRows(current => [...current, ...page]);
      setHasMore(page.length === notificationPageSize);
    } catch {
      setPageFailed(true);
    } finally {
      loadingRef.current = false;
      setLoading(false);
    }
  }

  async function markRead(id: number, trigger: HTMLButtonElement) {
    if (markingRef.current) return;
    markingRef.current = true;
    setMarking(true);
    setReadResult(null);
    try {
      await request(`/api/me/notifications/${id}/read`, {method: "POST", body: "{}"});
      if (trigger.ownerDocument.activeElement === trigger) trigger.closest("article")?.focus();
      setRows(current => current.map(item => item.id === id ? {...item, read: true} : item));
      setReadResult("ok");
    } catch {
      setReadResult("error");
    } finally {
      markingRef.current = false;
      setMarking(false);
    }
  }

  return <>
    <h3>{t("Уведомления")}</h3>
    {!rows.length && <p>{t("Уведомлений пока нет.")}</p>}
    {readResult === "ok" && <div className="workspace-alert" role="status">{t("Уведомление отмечено прочитанным.")}</div>}
    {readResult === "error" && <div className="workspace-alert error" role="alert">{t("Не удалось отметить уведомление прочитанным.")}</div>}
    {rows.map(item =>
      <article className={`workspace-record ${item.read ? "" : "unread"}`} key={item.id}
        aria-labelledby={`${headingId}-${item.id}`} tabIndex={-1} ref={element => {
          if (element && focusNext.current === item.id) {
            element.focus();
            focusNext.current = null;
          }
        }}>
        <div>
          <strong id={`${headingId}-${item.id}`} translate="no">{item.title}</strong>
          <p translate="no">{item.body}</p>
          <small>{date(item.created_at)}</small>
        </div>
        {!item.read && <button type="button" className="btn-ghost" aria-disabled={marking}
          onClick={event => markRead(item.id, event.currentTarget)}>
          {t("Отметить прочитанным")}
        </button>}
      </article>
    )}
    {pageFailed && <p role="alert" className="workspace-alert error">{t("Не удалось загрузить более ранние уведомления.")}</p>}
    {hasMore && <button type="button" className="btn-ghost" aria-disabled={loading} aria-busy={loading}
      onClick={event => loadOlder(event.currentTarget)}>
      {t(loading ? "Загрузка…" : "Показать более ранние уведомления")}
    </button>}
    {!hasMore && initial.length === notificationPageSize && <p ref={end} tabIndex={-1}>{t("Все уведомления загружены.")}</p>}
  </>;
}

function validHistory(history: any) {
  const validRows = (rows: unknown) => Array.isArray(rows) && rows.every(row =>
    row !== null && typeof row === "object" && !Array.isArray(row));
  return validRows(history?.payments) && history.payments.every((row: {id?: unknown}) => validPaymentId(row.id))
    && (history.imported_payments == null || validRows(history.imported_payments));
}

function PaymentHistory({request, api, paymentId, history, loading, error, retry}: {
  request: RequestFn; api: string; paymentId?: number; loading: boolean; error: string; retry: () => void;
  history?: {payments: any[]; imported_payments?: any[]};
}) {
  const {lang} = useLang();
  const t = (source: string) => translate(lang, source);
  const region = useRef<HTMLElement>(null);
  const retryButton = useRef<HTMLButtonElement>(null);
  useEffect(() => {
    if (error && (paymentId || document.activeElement === region.current)) retryButton.current?.focus();
  }, [error, paymentId]);
  return <div className="workspace-section">
    <p className="section-sub">{t("Оплата и выдача VPN показаны отдельно. Подтверждённый платёж может ожидать обработки.")}</p>
    <MyReceipts request={request}/>
    <section ref={region} tabIndex={-1} aria-label={t("История платежей")} aria-busy={loading}>
      {loading ? <p role="status">{t("Загрузка…")}</p> : error ? (
        <div className="workspace-alert error">
          <p role="alert">{t(error)}</p>
          <button ref={retryButton} type="button" className="btn-ghost" onClick={() => {
            region.current?.focus();
            retry();
          }}>{t("Повторить загрузку")}</button>
        </div>
      ) : history && <>
        <History title={t("История платежей")} targetId={paymentId} rows={history.payments}
          columns={[["id","№"],["created_at","Дата"],["amount","Сумма"],["currency","Валюта"],["status","Оплата"],["fulfillment_status","Доступ"]]}/>
        {!!history.imported_payments?.length && <History title={t("Платежи прежнего сервиса")} rows={history.imported_payments}
          columns={[["paid_at","Дата"],["amount","Сумма"],["currency","Валюта"],["status","Статус"],["description","Описание"]]}/>}
        {history.payments.filter(p => ["paid","fulfilled","refunded"].includes(p.status)).map(p =>
          <a className="btn-ghost" key={p.id} href={`${api}/api/me/payments/${p.id}/invoice`}>
            {t("Квитанция №{id} · PDF").replace("{id}", String(p.id))}
          </a>)}
      </>}
    </section>
  </div>;
}

const LOGIN_METHODS = [
  ["email", "Электронная почта"], ["vk", "VK"], ["yandex", "Яндекс"], ["telegram", "Telegram"],
] as const;

const UNLINK_TEXT = {
  vk: {
    open: "Отключить основную привязку VK", confirm: "Подтвердить отключение VK",
    pending: "Отключаем VK…", done: "Основная привязка VK отключена.",
    refresh: "Не удалось подтвердить отключение VK. Обновите данные.",
  },
  yandex: {
    open: "Отключить основную привязку Яндекса", confirm: "Подтвердить отключение Яндекса",
    pending: "Отключаем Яндекс…", done: "Основная привязка Яндекса отключена.",
    refresh: "Не удалось подтвердить отключение Яндекса. Обновите данные.",
  },
  telegram: {
    open: "Отключить основную привязку Telegram", confirm: "Подтвердить отключение Telegram",
    pending: "Отключаем Telegram…", done: "Основная привязка Telegram отключена.",
    refresh: "Не удалось подтвердить отключение Telegram. Обновите данные.",
  },
  retained: {
    open: "Отключить сохранённую привязку", confirm: "Подтвердить отключение привязки",
    pending: "Отключаем привязку…", done: "Сохранённая привязка отключена.",
    refresh: "Не удалось подтвердить изменение. Обновите данные.",
  },
  replace: {
    open: "Заменить основную почту", confirm: "Подтвердить замену почты",
    pending: "Меняем почту…", done: "Основная почта заменена. Прежний адрес отключён.",
    refresh: "Не удалось подтвердить изменение. Обновите данные.",
  },
} as const;
type UnlinkProvider = keyof typeof UNLINK_TEXT;

type RetainedLink = {
  provider: string; hint: string; merged_at: string; revision: string; replace_revision?: string;
};

function isRevision(value: unknown): value is string {
  return typeof value === "string" && /^[0-9a-f]{64}$/.test(value);
}

function isRetainedLink(value: unknown): value is RetainedLink {
  if (!value || typeof value !== "object") return false;
  const item = value as Partial<RetainedLink>;
  return typeof item.hint === "string" && item.hint.length > 0 && item.hint.length <= 320 &&
    typeof item.merged_at === "string" && Number.isFinite(Date.parse(item.merged_at)) &&
    typeof item.provider === "string" && isRevision(item.revision);
}

function LoginMethodInventory({heading, inventory, retained, request, onRefresh, onUnlinked}: {
  heading: React.RefObject<HTMLHeadingElement | null>;
  retained: unknown;
  inventory: unknown; request: RequestFn; onRefresh: (provider: UnlinkProvider) => void; onUnlinked: (provider: UnlinkProvider) => void;
}) {
  const {lang} = useLang();
  const [active, setActive] = useState<string | null>(null);
  const {dateTime} = useServerDates();
  const links = Array.isArray(retained) ? retained.filter(isRetainedLink) : [];
  if (!inventory || typeof inventory !== "object") return null;
  const values = inventory as Partial<Record<typeof LOGIN_METHODS[number][0], {
    primary_linked?: unknown; merged_links?: unknown; unlink_revision?: unknown;
  }>>;
  const rows = LOGIN_METHODS.flatMap(([provider, name]) => {
    const value = values[provider];
    if (typeof value?.primary_linked !== "boolean" || typeof value.merged_links !== "number" ||
        !Number.isSafeInteger(value.merged_links) || value.merged_links < 0) return [];
    const revision = value.primary_linked && isRevision(value.unlink_revision) ? value.unlink_revision : undefined;
    return [{provider, name, primary: value.primary_linked, merged: value.merged_links, revision}];
  });
  if (rows.length === 0) return null;
  function control(provider: UnlinkProvider, revision: string, context?: string) {
    return <LoginChange key={revision} provider={provider} revision={revision} request={request} context={context}
      blocked={active !== null && active !== revision} onOpen={open => setActive(open ? revision : null)}
      onRefresh={() => onRefresh(provider)} onUnlinked={() => {
        setActive(null);
        heading.current?.focus();
        onUnlinked(provider);
      }}/>;
  }
  const title = translate(lang, "Способы входа");
  return <section aria-label={title}>
    <h3 ref={heading} tabIndex={-1}>{title}</h3>
    <dl>{rows.map(({provider, name, primary, merged, revision}) => <div className="workspace-record" key={provider}>
      <dt>{translate(lang, name)}</dt>
      <dd>
        {primary && <div>{translate(lang, "Основная привязка")}</div>}
        {merged > 0 && <div>{translate(lang, "Сохранено после объединения: {count}").replace("{count}", String(merged))}</div>}
        {!primary && merged === 0 && translate(lang, "Привязок нет")}
        {revision && provider !== "email" && control(provider, revision)}
        {merged > 0 && links.filter(link => link.provider === provider).map(link => {
          const context = [translate(lang, name), link.hint, dateTime(link.merged_at)].join(" · ");
          return <div key={link.revision} className="stack" style={{overflowWrap:"anywhere"}}>
            <bdi>{context}</bdi>
            {control("retained", link.revision, context)}
            {provider === "email" && isRevision(link.replace_revision) &&
              control("replace", link.replace_revision, context)}
          </div>;
        })}
      </dd>
    </div>)}</dl>
  </section>;
}

function LoginChange({provider, revision, request, blocked, onOpen, onRefresh, onUnlinked, context}: {
  context?: string;
  provider: UnlinkProvider; blocked: boolean; onOpen: (open: boolean) => void;
  revision: string; request: RequestFn; onRefresh: () => void; onUnlinked: () => void;
}) {
  const {lang} = useLang();
  const copy = UNLINK_TEXT[provider];
  const [open, setOpen] = useState(false), [password, setPassword] = useState("");
  const [phase, setPhase] = useState<"ready" | "pending" | "confirmed" | "password" | "refresh">("ready");
  const input = useRef<HTMLInputElement>(null), trigger = useRef<HTMLButtonElement>(null), pending = useRef(false);
  const refreshButton = useRef<HTMLButtonElement>(null);
  const formId = useId();
  const guidance = provider === "replace" ? "Выбранный адрес станет основным. Вход и восстановление пароля по прежнему адресу перестанут работать."
    : provider === "retained" ? "Этот способ входа перестанет открывать ваш аккаунт. Остальные привязки сохранятся."
    : provider === "telegram" ? "После отключения входите в этот аккаунт по подтверждённой почте и паролю." : "";
  const guidanceId = guidance ? `${formId}-guidance` : undefined;
  const passwordErrorId = phase === "password" ? `${formId}-password-error` : undefined;
  const passwordDescription = [guidanceId, passwordErrorId].filter(Boolean).join(" ") || undefined;
  useEffect(() => { if (open) input.current?.focus(); }, [open]);
  useEffect(() => {
    if (phase === "password") input.current?.focus();
    if (phase === "refresh") refreshButton.current?.focus();
  }, [phase]);
  function cancel() {
    setOpen(false);
    onOpen(false);
    setPassword("");
    setPhase("ready");
    trigger.current?.focus();
  }
  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!password || pending.current || phase === "refresh" || phase === "confirmed") return;
    pending.current = true;
    setPhase("pending");
    try {
      const operation = provider === "replace" ? "email/replace" : `${provider}/unlink`;
      const result = await request(`/api/me/security/login-methods/${operation}`, {
        method: "POST", body: JSON.stringify({revision, password}),
      });
      if (result?.ok !== true) throw Error("Unexpected unlink response");
      setPhase("confirmed");
      onUnlinked();
    } catch (error) {
      setPhase(error && typeof error === "object" && "status" in error && error.status === 401 ? "password" : "refresh");
    } finally {
      pending.current = false;
      setPassword("");
    }
  }
  if (phase === "confirmed") return null;
  return <>
    <button type="button" ref={trigger} className="btn-ghost"
      aria-label={context ? translate(lang, copy.open) + " · " + context : undefined} aria-expanded={open} aria-controls={open ? formId : undefined}
      disabled={blocked || phase === "pending"} onClick={() => {
        if (open) cancel();
        else { onOpen(true); setOpen(true); }
      }}>
      {translate(lang, copy.open)}
    </button>
    {open && <form id={formId} className="workspace-form" aria-busy={phase === "pending"} onSubmit={submit}>
      {guidanceId && <p id={guidanceId}>{translate(lang, guidance)}</p>}
      <label className="field">{translate(lang, "Текущий пароль")}
        <input ref={input} type="password" autoComplete="current-password" maxLength={128} required
          aria-describedby={passwordDescription} aria-invalid={passwordErrorId ? true : undefined}
          value={password} disabled={phase === "pending" || phase === "refresh"} onChange={event => setPassword(event.target.value)}/>
      </label>
      {passwordErrorId && <p id={passwordErrorId} role="alert">{translate(lang, "Текущий пароль неверен.")}</p>}
      {phase === "refresh" && <p role="alert">{translate(lang, copy.refresh)}</p>}
      <div className="btn-row">
        {phase === "refresh"
          ? <button ref={refreshButton} type="button" className="btn-ghost" onClick={onRefresh}>{translate(lang, "Обновить данные")}</button>
          : <button className="btn-primary" disabled={phase === "pending" || !password}>
            {translate(lang, phase === "pending" ? copy.pending : copy.confirm)}
          </button>}
        <button type="button" className="btn-ghost" disabled={phase === "pending"} onClick={cancel}>{translate(lang, "Отмена")}</button>
      </div>
    </form>}
  </>;
}

function History({title, rows = [], columns, targetId}: {
  title: string; rows?: any[]; columns: string[][]; targetId?: number;
}) {
  const {lang} = useLang();
  const {dateTime: date} = useServerDates();
  const target = useRef<HTMLTableRowElement>(null);
  const missing = useRef<HTMLParagraphElement>(null);
  const selected = targetId === undefined ? -1 : rows.findIndex(row => row.id === targetId);
  useEffect(() => {
    if (targetId === undefined) return;
    const element = target.current ?? missing.current;
    element?.focus({preventScroll: true});
    element?.scrollIntoView?.({block: "center", inline: "nearest"});
  }, [targetId, selected]);
  return <div className="workspace-history">
    <h3>{title}</h3>
    {targetId !== undefined && selected < 0 && <p ref={missing} role="status" tabIndex={-1}>
      {translate(lang, "Платежа №{id} нет в последних операциях.").replace("{id}", String(targetId))}
    </p>}
    <div className="table-scroll"><table>
      <thead><tr>{columns.map(([key, title]) => <th key={key}>{translate(lang, title)}</th>)}</tr></thead>
      <tbody>{rows.map((row, i) => <tr key={row.id || i}
        ref={selected === i ? target : undefined} tabIndex={selected === i ? -1 : undefined}
        aria-current={selected === i ? "true" : undefined}>
        {columns.map(([key]) => {
          const value = row[key];
          const text = key === "description" ? String(value ?? "—")
            : key.endsWith("_at") ? date(value)
            : key === "fulfillment_status" ? ({pending:"Ожидает выдачи",completed:"Выдан",failed:"Ошибка выдачи",processing:"Выдаётся"}[value] || label(value ?? ""))
            : key === "direction" ? (value === "credit" ? "Начисление" : "Списание")
            : label(String(value ?? "—"));
          const isStatus = key === "status" || key === "fulfillment_status";
          return <td key={key} translate={key === "description" ? "no" : undefined} data-tone={toneOf(key, value)}>
            {isStatus ? translate(lang, text) : text}
          </td>;
        })}
      </tr>)}
      {!rows.length && <tr><td colSpan={columns.length}>{translate(lang, "Операций пока нет")}</td></tr>}
      </tbody>
    </table></div>
  </div>;
}
