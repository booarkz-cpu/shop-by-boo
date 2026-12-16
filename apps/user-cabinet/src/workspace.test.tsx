import React from "react";
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn, restoreAllMocks} from "@vitest/spy";
import {act, cleanup, fireEvent, render, screen, waitFor, within} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import {LangProvider} from "./i18n";
import {FeedbackPrompt} from "./feedback";
import {ProfileCard} from "./profile";
import {Workspace} from "./workspace";
afterEach(()=>{cleanup();restoreAllMocks()});
const base={reload:async()=>{},plans:[{id:3,name:"Месяц",price:100}],provider:"yookassa",providers:["yookassa","rollypay","platega"],currency:"RUB",api:""};

const signInLinks = {
  email: {primary_linked: true, merged_links: 0},
  vk: {primary_linked: true, merged_links: 2},
  yandex: {primary_linked: false, merged_links: 1},
  telegram: {primary_linked: false, merged_links: 0},
};

for (const [locale, title, primary, kept, noLinks] of [
  ["ru", "Способы входа", "Основная привязка", "Сохранено после объединения: 2", "Привязок нет"],
  ["en", "Sign-in methods", "Primary link", "Kept after merging: 2", "No links"],
  ["uk", "Способи входу", "Основний зв’язок", "Збережено після об’єднання: 2", "Зв’язків немає"],
] as const) {
  it("shows primary and merged login links in " + locale, async () => {
    localStorage.setItem("rw_lang", locale);
    try {
      const request = fn(async (path: string) => path === "/api/me/security-center"
        ? {sessions: [], events: [], login_methods: signInLinks} : []);
      render(<LangProvider><Workspace {...base} kind="security" request={request}/></LangProvider>);
      const inventory = within(await screen.findByRole("region", {name: title}));
      expect(inventory.getAllByRole("term")).to.have.lengthOf(4);
      expect(inventory.getAllByText(primary)).to.have.lengthOf(2);
      expect(inventory.getByText(kept)).to.exist;
      expect(inventory.getByText(noLinks)).to.exist;
      expect(request.mock.calls.filter(([path]) => path === "/api/me/security-center")).to.have.lengthOf(1);
    } finally {
      localStorage.removeItem("rw_lang");
    }
  });
}

it("hides stale login links on a failed refresh and recovers using the existing retry", async () => {
  let fetches = 0;
  const request = fn(async (path: string) => {
    if (path !== "/api/me/security-center") return [];
    if (++fetches === 2) throw Error("offline");
    return fetches === 1 ? {login_methods: signInLinks} : {sessions: [], events: []};
  });
  const {rerender} = render(<Workspace {...base} kind="security" request={request}/>);
  await screen.findByRole("region", {name: "Способы входа"});
  rerender(<Workspace {...base} kind="security" request={request} syncRevision={1}/>);
  const alert = await screen.findByRole("alert");
  expect(alert.textContent).to.include("Не удалось загрузить настройки безопасности.");
  expect(screen.queryByRole("region", {name: "Способы входа"})).to.be.null;
  fireEvent.click(within(alert).getByRole("button", {name: "Обновить данные"}));
  await screen.findByText("Активные сессии");
  expect(screen.queryByRole("alert")).to.be.null;
  expect(screen.queryByRole("region", {name: "Способы входа"})).to.be.null;
  expect(fetches).to.equal(3);
});

for (const [provider, label, name] of [
  ["vk", "VK", "VK"], ["yandex", "Яндекс", "Яндекса"], ["telegram", "Telegram", "Telegram"],
] as const) {
  it(`confirms primary ${provider} unlink with the freshly entered password and keeps the merged alias`, async () => {
    const revision = "a".repeat(64);
    let settle!: () => void;
    const pending = new Promise<void>(resolve => { settle = resolve; });
    let unlinked = false;
    const request = fn(async (path: string, options?: RequestInit) => {
      if (options?.method === "POST") {
        expect(path).to.equal(`/api/me/security/login-methods/${provider}/unlink`);
        expect(JSON.parse(String(options.body))).to.deep.equal({revision, password:"current-password"});
        await pending;
        unlinked = true;
        return {ok:true};
      }
      if (path === "/api/me/security-center") return {login_methods: {...signInLinks, vk: {primary_linked:false, merged_links:0}, [provider]: unlinked
        ? {primary_linked:false, merged_links:2}
        : {primary_linked:true, merged_links:2, unlink_revision:revision}}};
      return [];
    });
    render(<Workspace {...base} kind="security" request={request}/>);
    const section = within(await screen.findByRole("region", {name:"Способы входа"}));
    const trigger = section.getByRole("button", {name:`Отключить основную привязку ${name}`});
    fireEvent.click(trigger);
    expect(request.mock.calls.filter(([, options]) => options?.method === "POST")).to.have.lengthOf(0);
    const password = section.getByLabelText("Текущий пароль");
    expect(document.activeElement).to.equal(password);
    if (provider === "telegram") {
      const guidance = section.getByText("После отключения входите в этот аккаунт по подтверждённой почте и паролю.");
      expect(password.getAttribute("aria-describedby")).to.equal(guidance.id);
    }
    fireEvent.click(section.getByRole("button", {name:"Отмена"}));
    expect(document.activeElement).to.equal(trigger);

    fireEvent.click(trigger);
    fireEvent.change(section.getByLabelText("Текущий пароль"), {target:{value:"current-password"}});
    const form = section.getByRole("button", {name:`Подтвердить отключение ${name}`}).closest("form")!;
    try {
      fireEvent.submit(form);
      fireEvent.submit(form);
      expect(request.mock.calls.filter(([, options]) => options?.method === "POST")).to.have.lengthOf(1);
      expect(section.getByRole("button", {name:`Отключаем ${label}…`}).hasAttribute("disabled")).to.equal(true);
    } finally {
      settle();
    }
    await screen.findByText(`Основная привязка ${name} отключена.`);
    await waitFor(() => expect(section.getAllByText("Основная привязка")).to.have.lengthOf(1));
    const row = section.getByText(label).closest<HTMLElement>(".workspace-record")!;
    expect(within(row).getByText("Сохранено после объединения: 2")).to.exist;
    expect(section.queryByRole("button", {name:`Отключить основную привязку ${name}`})).to.be.null;
    expect(document.activeElement).to.equal(section.getByRole("heading", {name:"Способы входа"}));
  });
}

for (const [locale, open, confirmLabel, success] of [
  ["ru", "Отключить основную привязку Яндекса", "Подтвердить отключение Яндекса", "Основная привязка Яндекса отключена."],
  ["en", "Unlink primary Yandex account", "Confirm Yandex unlinking", "The primary Yandex account was unlinked."],
  ["uk", "Від’єднати основний обліковий запис Яндекса", "Підтвердити від’єднання Яндекса", "Основний обліковий запис Яндекса від’єднано."],
] as const) {
  it("unlinks only Yandex and refreshes the profile without losing a name edit in " + locale, async () => {
    localStorage.setItem("rw_lang", locale);
    const revision = "c".repeat(64);
    let linked = true;
    const request = fn(async (path: string, options?: RequestInit) => {
      if (path === "/api/me/profile") return {username:"Initial", providers:{yandex:linked, vk:true}};
      if (path === "/api/me/security-center") return {login_methods: {
        ...signInLinks, vk:{...signInLinks.vk, unlink_revision:"a".repeat(64)},
        yandex:{primary_linked:linked, merged_links:1, unlink_revision:revision},
      }};
      if (options?.method === "POST") {
        expect(path).to.equal("/api/me/security/login-methods/yandex/unlink");
        expect(JSON.parse(String(options.body))).to.deep.equal({revision, password:"current-password"});
        linked = false;
        return {ok:true};
      }
      return [];
    });
    function Security() {
      const [version, setVersion] = React.useState(0);
      return <LangProvider>
        <ProfileCard request={request} loginRevision={version} onSaved={() => {}}/>
        <Workspace {...base} kind="security" request={request} onLoginChange={() => setVersion(v => v + 1)}/>
      </LangProvider>;
    }
    try {
      render(<Security/>);
      fireEvent.click(await screen.findByRole("button", {name:"Изменить имя"}));
      const draft = screen.getByLabelText("Имя в кабинете") as HTMLInputElement;
      fireEvent.change(draft, {target:{value:"Edited name"}});
      const status = screen.getByText("Яндекс ID");
      expect(status.getAttribute("data-on")).to.equal("true");
      fireEvent.click(await screen.findByRole("button", {name:open}));
      const vk = screen.getByRole("button", {name:/VK/});
      expect(vk.hasAttribute("disabled")).to.equal(true);
      const submit = screen.getByRole("button", {name:confirmLabel});
      fireEvent.change(submit.closest("form")!.querySelector("input")!, {target:{value:"current-password"}});
      fireEvent.click(submit);
      await screen.findByText(success);
      await waitFor(() => expect(status.hasAttribute("data-on")).to.equal(false));
      expect(vk.hasAttribute("disabled")).to.equal(false);
      expect(screen.queryByRole("button", {name:open})).to.be.null;
      expect(draft.value).to.equal("Edited name");
      expect(request.mock.calls.filter(([, options]) => options?.method === "POST")).to.have.lengthOf(1);
    } finally {
      localStorage.removeItem("rw_lang");
    }
  });
}

it("offers a fresh read without a second unlink request after a stale VK revision", async () => {
  let reads = 0;
  const request = fn(async (path: string, options?: RequestInit) => {
    if (options?.method === "POST") throw Object.assign(Error("stale revision"), {status:409});
    if (path === "/api/me/security-center") return {login_methods: {...signInLinks, vk: ++reads === 1
      ? {...signInLinks.vk, unlink_revision:"b".repeat(64)} : signInLinks.vk}};
    return [];
  });
  render(<Workspace {...base} kind="security" request={request}/>);
  fireEvent.click(await screen.findByRole("button", {name:"Отключить основную привязку VK"}));
  fireEvent.change(screen.getByLabelText("Текущий пароль"), {target:{value:"current-password"}});
  fireEvent.click(screen.getByRole("button", {name:"Подтвердить отключение VK"}));
  await screen.findByText("Не удалось подтвердить отключение VK. Обновите данные.");
  fireEvent.click(screen.getByRole("button", {name:"Обновить данные"}));
  await screen.findByRole("region", {name:"Способы входа"});
  expect(reads).to.equal(2);
  expect(request.mock.calls.filter(([, options]) => options?.method === "POST")).to.have.lengthOf(1);
  expect(screen.queryByRole("button", {name:"Отключить основную привязку VK"})).to.be.null;
  expect(screen.queryByText("Основная привязка VK отключена.")).to.be.null;
});

it("sends a top-up with only configured agents and an idempotency key",async()=>{
 const request=fn(async(p:string,o?:RequestInit)=>p.endsWith("history")?{balance:"75.00",items:[]}:{});
 render(<Workspace {...base} kind="wallet" request={request}/>);await screen.findByText("75.00 RUB");
 expect(screen.getAllByRole("option").map(x=>x.textContent)).to.deep.equal(["YooKassa","RollyPay","Platega"]);
 fireEvent.change(screen.getByLabelText("Сумма пополнения"),{target:{value:"600"}});fireEvent.click(screen.getByRole("button",{name:"Пополнить"}));
 await waitFor(()=>expect(request.mock.calls).to.satisfy((calls: unknown[][]) => calls.some(args => args.length === 2 && args[0] === "/api/me/wallet/topup" && (args[1] as RequestInit)?.method === "POST")));
 const options=request.mock.calls.find(([p])=>p==="/api/me/wallet/topup")![1]!;
 expect(JSON.parse(String(options.body))).to.deep.equal({amount:600,provider:"yookassa"});expect((options.headers as any)["Idempotency-Key"]).to.match(/^[a-f0-9-]{36}$/);
});
it("keeps the gift purchase key after an uncertain result",async()=>{
 const request=fn(async(p:string,o?:RequestInit)=>{if(p.endsWith("purchase"))throw Error("Результат не определён");return []});
 render(<Workspace {...base} kind="gifts" request={request}/>);await screen.findByText("Подарить подписку");
 fireEvent.change(screen.getByLabelText("Тариф"),{target:{value:"3"}});fireEvent.click(screen.getByRole("button",{name:"Купить в подарок"}));await screen.findByRole("alert");
 await waitFor(()=>expect((screen.getByRole("button",{name:"Купить в подарок"}) as HTMLButtonElement).disabled).to.equal(false));fireEvent.click(screen.getByRole("button",{name:"Купить в подарок"}));
 await waitFor(()=>expect(request.mock.calls.filter(([p])=>p.endsWith("purchase"))).to.have.lengthOf(2));const calls=request.mock.calls.filter(([p])=>p.endsWith("purchase"));expect((calls[0][1]!.headers as any)["Idempotency-Key"]).to.deep.equal((calls[1][1]!.headers as any)["Idempotency-Key"]);
});
it("preserves the support draft if delivery fails",async()=>{
 const request=fn(async(p:string,o?:RequestInit)=>{if(o?.method==="POST")throw Error("Нет соединения");return []});render(<Workspace {...base} kind="support" request={request}/>);await screen.findByText("Новое обращение");
 fireEvent.change(screen.getByLabelText("Тема"),{target:{value:"Помощь с VPN"}});fireEvent.change(screen.getByLabelText("Сообщение"),{target:{value:"Не подключается"}});fireEvent.click(screen.getByRole("button",{name:"Отправить"}));await screen.findByRole("alert");
 expect((screen.getByLabelText("Тема") as HTMLInputElement).value).to.equal("Помощь с VPN");expect((screen.getByLabelText("Сообщение") as HTMLInputElement).value).to.equal("Не подключается");
});
const preferencePath = "/api/me/push/preferences";
const withPush = (inbox: (path: string, options?: RequestInit) => Promise<unknown>) =>
  (path: string, options?: RequestInit) => path === preferencePath ? Promise.resolve({enabled: true})
    : options ? inbox(path, options) : inbox(path);

it("marks a notification and updates its state",async()=>{
 let read=false;const request=fn(async(p:string,o?:RequestInit)=>{if(p.endsWith("/read")){read=true;return {ok:true}}return [{id:9,title:"Ответ",body:"Проверьте настройки",read,created_at:"2026-10-01T10:00:00Z"}]});render(<Workspace {...base} kind="notifications" request={withPush(request)}/>);await screen.findByText("Ответ");fireEvent.click(screen.getByRole("button",{name:"Отметить прочитанным"}));await waitFor(()=>expect(screen.queryByRole("button",{name:"Отметить прочитанным"})).to.be.null);expect(request.mock.calls).to.satisfy((calls: unknown[][]) => calls.some(args => args.length === 2 && args[0] === "/api/me/notifications/9/read" && (args[1] as RequestInit)?.method === "POST"));
});
it("keeps a marked notification read when the account summary is unavailable", async () => {
  const snapshot = [{id: 9, title: "Тестовое уведомление", body: "Проверьте настройки", read: false, created_at: "2026-10-01T10:00:00Z"}];
  const request = fn(async (_path: string, options?: RequestInit) => options?.method === "POST" ? {ok: true} : snapshot);
  const reload = fn(async () => { throw Error("Сводка аккаунта недоступна"); });
  render(<Workspace {...base} reload={reload} kind="notifications" request={withPush(request)} />);
  const title = await screen.findByText("Тестовое уведомление");
  const article = title.closest("article")!;
  const button = within(article).getByRole("button");
  button.focus();
  fireEvent.click(button);

  await waitFor(() => expect(within(article).queryByRole("button")).to.be.null);
  expect(article.classList.contains("unread")).to.equal(false);
  expect(document.activeElement).to.equal(article);
  expect(screen.queryByRole("alert")).to.be.null;
  expect(screen.getByRole("status").textContent).to.equal("Уведомление отмечено прочитанным.");
  expect(reload.mock.calls).to.have.lengthOf(0);
  expect(request.mock.calls.map(([path]) => path)).to.deep.equal([
    "/api/me/notifications", "/api/me/notifications/9/read",
  ]);
});

it("keeps an unread notification retryable when marking it fails", async () => {
  let complete!: () => void;
  let writes = 0;
  const reply = new Promise<void>(resolve => { complete = resolve; });
  const request = fn(async (_path: string, options?: RequestInit) => {
    if (options?.method !== "POST") return [{id: 10, title: "Проверка повтора", body: "", read: false}];
    if (++writes === 1) {
      await reply;
      throw new Error("Сеть недоступна");
    }
    return {ok: true};
  });
  render(<Workspace {...base} kind="notifications" request={withPush(request)} />);
  const title = await screen.findByText("Проверка повтора");
  const article = title.closest("article")!;
  const button = within(article).getByRole("button");
  button.focus();
  fireEvent.click(button);
  fireEvent.click(button);
  expect(button.getAttribute("aria-disabled")).to.equal("true");
  complete();
  await screen.findByRole("alert");
  await waitFor(() => expect(button.getAttribute("aria-disabled")).to.equal("false"));
  expect(article.classList.contains("unread")).to.equal(true);
  expect(document.activeElement).to.equal(button);
  expect(writes).to.equal(1);

  fireEvent.click(button);
  await waitFor(() => expect(within(article).queryByRole("button")).to.be.null);
  expect(article.classList.contains("unread")).to.equal(false);
  expect(writes).to.equal(2);
});

it("distinguishes payment confirmation from pending VPN fulfillment",async()=>{
 const request=fn(async()=>({payments:[{id:1,amount:"100.00",currency:"RUB",status:"paid",fulfillment_status:"pending",created_at:"2026-10-01T10:00:00Z"}]}));render(<Workspace {...base} kind="payments" request={request}/>);await screen.findByText("Оплачен");expect(screen.getByText("Ожидает выдачи")).to.be.ok;expect((screen.getByRole("link",{name:/Квитанция/}) as HTMLAnchorElement).getAttribute("href")).to.equal("/api/me/payments/1/invoice");
});
it("opens a support conversation and retries the same follow-up safely",async()=>{
 let attempt=0;const request=fn(async(p:string,o?:RequestInit)=>{
  if(p.endsWith("/messages")&&o?.method==="POST"){if(++attempt===1)throw Error("Связь потеряна");return {created:true}}
  if(p.endsWith("/messages"))return {status:attempt>1?"open":"resolved",messages:[{id:0,role:"customer",body:"Вопрос",created_at:"2026-10-02T10:00:00Z"},{id:1,role:"admin",body:"Первый ответ",created_at:"2026-10-02T10:01:00Z"}],next_cursor:null};
  return [{id:4,subject:"VPN",message:"Вопрос",status:"resolved",admin_reply:"Первый ответ"}]
 });
 render(<Workspace {...base} kind="support" request={request}/>);await screen.findByText("Открыть переписку");fireEvent.click(screen.getByRole("button",{name:"Открыть переписку"}));await screen.findByText("Ответ получен");
 const input=screen.getByLabelText("Ответ в обращение #4");fireEvent.change(input,{target:{value:"Нужна ещё помощь"}});fireEvent.click(screen.getByRole("button",{name:"Отправить сообщение"}));await screen.findByText("Связь потеряна");
 expect((input as HTMLTextAreaElement).value).to.equal("Нужна ещё помощь");
 const retry = await screen.findByRole("button", {name: "Повторить отправку"}) as HTMLButtonElement;
 expect(retry.disabled).to.equal(false);
 fireEvent.click(retry);
 await screen.findByText("Ожидает ответа поддержки");
 const calls=request.mock.calls.filter(([p,o])=>p.endsWith("messages")&&o?.method==="POST");expect(calls).to.have.lengthOf(2);expect((calls[0][1]!.headers as any)["Idempotency-Key"]).to.equal((calls[1][1]!.headers as any)["Idempotency-Key"]);expect(JSON.parse(String(calls[1][1]!.body))).to.deep.equal({message:"Нужна ещё помощь",attachment_ids:[]});expect((screen.getByLabelText("Ответ в обращение #4") as HTMLTextAreaElement).value).to.equal("");
});

it("keeps a failed rating editable and prevents extra submissions through the refresh", async () => {
  const snapshot = {tickets: [{id: 42, subject: "Support"}], nps: true};
  let posts = 0;
  let finishRefresh!: () => void;
  const refresh = new Promise<typeof snapshot>(resolve => { finishRefresh = () => resolve(snapshot); });
  const request = async (_path: string, opts?: RequestInit) => {
    if (opts?.method !== "POST") return posts ? refresh : snapshot;
    posts++;
    if (posts === 1) throw new Error("Temporary error");
    return {};
  };
  render(<FeedbackPrompt request={request}/>);
  const score = await screen.findByRole("button", {name: "Оценка 5 из 5"});
  const comment = screen.getByRole("textbox") as HTMLTextAreaElement;
  fireEvent.change(comment, {target: {value: "Keep on retry"}});
  fireEvent.click(score);
  await screen.findByText("Temporary error");
  expect(comment.value).to.equal("Keep on retry");
  fireEvent.click(score);
  await screen.findByText("Спасибо за оценку!");
  const other = screen.getByRole("button", {name: "Оценка 0 из 10"}) as HTMLButtonElement;
  try {
    fireEvent.click(other);
    expect(posts).to.equal(2);
    expect(other.disabled).to.equal(true);
    expect(comment.disabled).to.equal(true);
  } finally { finishRefresh(); }
  await waitFor(() => expect(other.disabled).to.equal(false));
});

for (const [locale, ticketTitle, npsTitle, scale, five] of [
  ["ru", "Оцените ответ по обращению #", "Порекомендуете нас другу?", "0 — точно нет, 10 — обязательно.", "Оценка 5 из 5"],
  ["en", "Rate the reply to ticket #", "Would you recommend us to a friend?", "0 means definitely not, 10 means definitely yes.", "Rating 5 out of 5"],
  ["uk", "Оцініть відповідь на звернення №", "Чи порекомендуєте ви нас другу?", "0 — точно ні, 10 — обов’язково.", "Оцінка 5 з 5"],
]) {
  it("distinguishes two support rating scales and the recommendation scale in " + locale, async () => {
    localStorage.setItem("rw_lang", locale);
    try {
      const snapshot = {tickets: [{id: 42, subject: "Email"}, {id: 47, subject: "VPN"}], nps: true};
      const request = fn(async (_path: string, opts?: RequestInit) => opts?.method === "POST" ? {} : snapshot);
      render(<LangProvider><FeedbackPrompt request={request}/></LangProvider>);
      const first = await screen.findByRole("group", {name: ticketTitle + "42", description: "Email"});
      const second = screen.getByRole("group", {name: ticketTitle + "47", description: "VPN"});
      const nps = screen.getByRole("group", {name: npsTitle, description: scale});
      expect(within(first).getAllByRole("button")).to.have.lengthOf(5);
      expect(within(second).getAllByRole("button")).to.have.lengthOf(5);
      expect(within(nps).getAllByRole("button")).to.have.lengthOf(11);
      fireEvent.click(within(second).getByRole("button", {name: five}));
      await screen.findByRole("status");
      const posts = request.mock.calls.filter(([, opts]) => opts?.method === "POST");
      expect(posts).to.have.lengthOf(1);
      expect(posts[0][0]).to.equal("/api/me/feedback/csat");
      expect(JSON.parse(String(posts[0][1]?.body))).to.deep.equal({ticket_id: 47, score: 5, comment: ""});
    } finally {
      localStorage.removeItem("rw_lang");
    }
  });
}

it("offers tariffs to a customer without a subscription",async()=>{
 const request=async()=>({});
 render(<Workspace {...base} kind="subscription" request={request}/>);
 await screen.findByText("Выберите тариф, чтобы подключить VPN.");
});

for(const [limit,expected] of [[null,"Лимит устройств по настройке сервиса"],[4,"4 устройства"]] as const){
 it("shows the renewal device policy: "+expected,async()=>{
  const request=async(path:string)=>path.endsWith("auto-renew")
   ? {renewal_terms:{amount:50,currency:"RUB",days:30,devices:limit,traffic_gb:1}}
   : {subscription:{status:"expired"}};
  render(<Workspace {...base} kind="subscription" request={request}/>);
  await screen.findByText(new RegExp("Следующее продление:.*"+expected));
 });
}

it("keeps a confirmed support ticket after a failed list refresh", async () => {
  let reads = 0;
  let writes = 0;
  const path = "/api/me/support/tickets";
  const accepted = {id: 42, subject: "Помощь с VPN", message: "Подключение не устанавливается", status: "open"};
  const request = fn(async (url: string, options?: RequestInit) => {
    if (url !== path) return {tickets: [], nps: false};
    if (options?.method === "POST") {
      writes++;
      expect(JSON.parse(String(options.body))).to.deep.equal({subject: accepted.subject, message: accepted.message});
      return {id: accepted.id, status: accepted.status};
    }
    reads++;
    if (reads === 2) throw Error("Список обращений недоступен");
    return reads === 1 ? [] : [accepted];
  });
  const reload = fn(async () => { throw Error("Сводка аккаунта недоступна"); });

  render(<Workspace {...base} reload={reload} kind="support" request={request}/>);
  await screen.findByText("Новое обращение");
  fireEvent.change(screen.getByLabelText("Тема"), {target: {value: accepted.subject}});
  fireEvent.change(screen.getByLabelText("Сообщение"), {target: {value: accepted.message}});
  fireEvent.click(screen.getByRole("button", {name: "Отправить"}));
  const alert = await screen.findByRole("alert");

  expect((screen.getByLabelText("Тема") as HTMLInputElement).value).to.equal("");
  expect((screen.getByLabelText("Сообщение") as HTMLTextAreaElement).value).to.equal("");
  expect(screen.getByRole("status").textContent).to.equal("Обращение отправлено.");
  expect(alert.textContent).to.include("Список обращений недоступен");
  expect(reload.mock.calls).to.have.lengthOf(0);

  fireEvent.click(within(alert).getByRole("button", {name: "Обновить данные"}));
  await screen.findByText("#42 · Помощь с VPN");
  expect(screen.getByRole("status").textContent).to.equal("Обращение отправлено.");
  expect(writes).to.equal(1);
  expect(reads).to.equal(3);
});

for (const [locale, title, subject, message, send, pending, confirmed] of [
  ["en", "New support request", "Subject", "Message", "Send", "Sending support request…", "Support request sent."],
  ["uk", "Нове звернення", "Тема", "Повідомлення", "Надіслати", "Надсилаємо звернення…", "Звернення надіслано."],
]) {
  it("announces a pending support request and prevents another submission in " + locale, async () => {
    localStorage.setItem("rw_lang", locale);
    let resolve!: () => void;
    const pendingReply = new Promise<void>(done => { resolve = done; });
    let requests = 0;
    async function request(path: string, options?: RequestInit) {
      if (path !== "/api/me/support/tickets") return {tickets: [], nps: false};
      if (options?.method !== "POST") return [];
      requests++;
      await pendingReply;
      return {id: 42, status: "open"};
    }
    try {
      render(<LangProvider><Workspace {...base} kind="support" request={request}/></LangProvider>);
      await screen.findByText(title);
      fireEvent.change(screen.getByLabelText(subject), {target: {value: "VPN"}});
      fireEvent.change(screen.getByLabelText(message), {target: {value: "Test message"}});
      const button = screen.getByRole("button", {name: send}) as HTMLButtonElement;
      fireEvent.click(button);
      fireEvent.submit(button.closest("form")!);
      expect(screen.getByRole("status").textContent).to.equal(pending);
      expect(button.disabled).to.equal(true);
      expect(button.getAttribute("aria-busy")).to.equal("true");
      expect(requests).to.equal(1);
      resolve();
      await screen.findByText(confirmed);
      await waitFor(() => expect(button.disabled).to.equal(false));
      expect(requests).to.equal(1);
    } finally {
      resolve();
      localStorage.removeItem("rw_lang");
    }
  });
}

it("keeps a failed history distinct from an empty result and leaves receipts mounted", async () => {
  let reads = 0;
  let receipts = 0;
  const request = async (path: string) => {
    if (path === "/api/me/receipts") {
      receipts++;
      return [{name: "Receipt", kind: "income", created_at: "2026-10-01T10:00:00Z", amount: "12.00"}];
    }
    expect(path).to.equal("/api/me/billing-center");
    reads++;
    if (reads === 1) return {payments: [null]};
    if (reads === 2) return {payments: [], imported_payments: {}};
    return {payments: []};
  };
  render(<Workspace {...base} kind="payments" request={request}/>);
  await screen.findByText("Receipt");
  for (let attempt = 1; attempt <= 2; attempt++) {
    await screen.findByText("Не удалось загрузить историю платежей.");
    expect(screen.queryByText("Операций пока нет")).to.equal(null);
    const button = screen.getByRole("button", {name: "Повторить загрузку"});
    button.focus();
    fireEvent.click(button);
  }
  await screen.findByText("Операций пока нет");
  expect(screen.queryByRole("alert")).to.equal(null);
  expect(reads).to.equal(3);
  expect(receipts).to.equal(1);
});

it("localizes payment labels without translating an imported description or linking it to an invoice", async () => {
  localStorage.setItem("rw_lang", "en");
  try {
    const request = async (path: string) => path === "/api/me/receipts" ? [] : {
      payments: [{id: 42, status: "paid", fulfillment_status: "failed", amount: "125.00", currency: "RUB"}],
      imported_payments: [{id: 42, status: "refunded", description: "Оплачен", amount: "10.00", currency: "RUB"}],
    };
    render(<LangProvider><Workspace {...base} kind="payments" request={request}/></LangProvider>);
    await screen.findByText("Access delivery failed");
    expect(screen.getByText("Paid")).to.be.ok;
    expect(screen.getByText("Refunded")).to.be.ok;
    expect(screen.getByText("Оплачен").getAttribute("translate")).to.equal("no");
    expect(screen.getAllByRole("link", {name: "Receipt #42 · PDF"})).to.have.lengthOf(1);
  } finally {
    localStorage.removeItem("rw_lang");
  }
});

const inboxPage = Array.from({length: 100}, (_, i) => ({
  id: 102 - i, title: `Message ${102 - i}`, body: "Original text", read: i !== 0,
}));

it("keeps a concurrent read and ignores duplicate load requests without stealing focus", async () => {
  let finish!: (value: typeof inboxPage) => void;
  const pending = new Promise<typeof inboxPage>(resolve => { finish = resolve; });
  let pages = 0;
  const request = async (path: string) => {
    if (path === "/api/me/notifications") return inboxPage;
    if (path === "/api/me/notifications/102/read") return {ok: true};
    expect(path).to.equal("/api/me/notifications?before_id=3");
    pages++;
    return pending;
  };
  render(<Workspace {...base} kind="notifications" request={withPush(request)}/>);
  const more = await screen.findByText("Показать более ранние уведомления");
  more.focus();
  fireEvent.click(more);
  fireEvent.click(more);
  expect(pages).to.equal(1);
  const first = screen.getByText("Message 102").closest("article")!;
  const read = within(first).getByRole("button");
  read.focus();
  fireEvent.click(read);
  await waitFor(() => expect(document.activeElement).to.equal(first));
  finish([{...inboxPage[0], id: 2, title: "Older"}]);
  await screen.findByText("Older");
  expect(within(first).queryByRole("button")).to.be.null;
  expect(document.activeElement).to.equal(first);
});

it("rejects overlapping history pages and moves focus to the end of an exact page", async () => {
  let reads = 0;
  const request = async (path: string) => {
    if (path === "/api/me/notifications") return inboxPage;
    expect(path).to.equal("/api/me/notifications?before_id=3");
    return ++reads === 1 ? [inboxPage[99]] : [];
  };
  render(<Workspace {...base} kind="notifications" request={withPush(request)}/>);
  const more = await screen.findByText("Показать более ранние уведомления");
  more.focus();
  fireEvent.click(more);
  await screen.findByText("Не удалось загрузить более ранние уведомления.");
  expect(screen.getAllByText("Message 3")).to.have.lengthOf(1);
  expect(document.activeElement).to.equal(more);
  fireEvent.click(more);
  const end = await screen.findByText("Все уведомления загружены.");
  expect(screen.queryByRole("alert")).to.be.null;
  await waitFor(() => expect(document.activeElement).to.equal(end));
  expect(reads).to.equal(2);
});

it("allows retry when the initial notification response cannot be displayed", async () => {
  let reads = 0;
  const request = async () => ++reads === 1 ? {items: []} : [];
  render(<Workspace {...base} kind="notifications" request={withPush(request)}/>);
  await screen.findByText(/Не удалось загрузить уведомления/);
  expect(screen.queryByText("Уведомлений пока нет.")).to.be.null;
  fireEvent.click(screen.getByText("Обновить данные"));
  await screen.findByText("Уведомлений пока нет.");
  expect(reads).to.equal(2);
});

it("waits for the saved account push value and ignores duplicate clicks", async () => {
  let complete!: () => void;
  const pending = new Promise<void>(resolve => { complete = resolve; });
  const calls: string[] = [];
  const request = async (path: string, options?: RequestInit) => {
    calls.push((options?.method ?? "GET") + " " + path);
    if (path === "/api/me/notifications") return [];
    if (!options?.method) return {enabled: false};
    expect(JSON.parse(String(options.body))).to.deep.equal({enabled: true});
    await pending;
    return {enabled: true};
  };
  render(<Workspace {...base} kind="notifications" request={request}/>);
  const toggle = await screen.findByRole("switch", {name: "Push-уведомления аккаунта", checked: false});
  toggle.focus();
  fireEvent.click(toggle);
  fireEvent.click(toggle);
  expect(toggle.getAttribute("aria-disabled")).to.equal("true");
  expect(toggle.getAttribute("aria-checked")).to.equal("false");
  complete();
  await screen.findByRole("switch", {checked: true});
  expect(document.activeElement).to.equal(toggle);
  expect(calls.sort()).to.deep.equal(["GET /api/me/notifications", "GET " + preferencePath, "PUT " + preferencePath]);
});

it("recovers a lost push reply by reading the saved state without resending the update", async () => {
  let enabled = true;
  let writes = 0;
  let reads = 0;
  const request = async (path: string, options?: RequestInit) => {
    if (path !== preferencePath) throw Error("history unavailable");
    if (options?.method === "PUT") {
      writes++;
      enabled = JSON.parse(String(options.body)).enabled;
      throw Error("reply lost");
    }
    reads++;
    return {enabled};
  };
  render(<Workspace {...base} kind="notifications" request={request}/>);
  fireEvent.click(await screen.findByRole("switch", {checked: true}));
  await screen.findByRole("switch", {checked: false});
  await screen.findByText(/Не удалось загрузить уведомления/);
  expect(writes).to.equal(1);
  expect(reads).to.equal(2);
});

it("shows a rejected change and retries only after a new user action", async () => {
  let writes = 0;
  const request = async (path: string, options?: RequestInit) => {
    if (path !== preferencePath) return [];
    if (options?.method === "PUT") return ++writes === 1 ? {enabled: "false"} : {enabled: false};
    return {enabled: true};
  };
  render(<Workspace {...base} kind="notifications" request={request}/>);
  const toggle = await screen.findByRole("switch", {checked: true});
  fireEvent.click(toggle);
  await screen.findByText("Не удалось изменить настройку. Попробуйте ещё раз.");
  expect(toggle.getAttribute("aria-checked")).to.equal("true");
  expect(writes).to.equal(1);
  fireEvent.click(toggle);
  await screen.findByRole("switch", {checked: false});
  expect(screen.queryByRole("alert")).to.be.null;
});

it("keeps the inbox usable when the push setting is unknown and retries only the read", async () => {
  let reads = 0, inbox = 0, writes = 0;
  const request = async (path: string, options?: RequestInit) => {
    if (path !== preferencePath) { inbox++; return [inboxPage[0]]; }
    if (options?.method === "PUT") { writes++; throw Error("private diagnostic"); }
    if (++reads === 1) return {enabled: "false"};
    if (reads === 3) throw Error("private diagnostic");
    return {enabled: reads === 2};
  };
  render(<Workspace {...base} kind="notifications" request={request}/>);
  await screen.findByText("Message 102");
  const retry = await screen.findByRole("button", {name: "Проверить настройку"});
  expect(screen.queryByRole("switch")).to.be.null;
  retry.focus();
  fireEvent.click(retry);
  const toggle = await screen.findByRole("switch", {checked: true});
  expect(document.activeElement).to.equal(toggle);
  fireEvent.click(toggle);
  const check = await screen.findByRole("button", {name: "Проверить настройку"});
  expect(document.activeElement).to.equal(check);
  expect(screen.queryByText(/private diagnostic/)).to.be.null;
  expect(screen.queryByRole("switch")).to.be.null;
  fireEvent.click(check);
  await screen.findByRole("switch", {checked: false});
  expect(inbox).to.equal(1);
  expect(writes).to.equal(1);
});

it("does not let a delayed sync response undo a newer push choice", async () => {
  let finish!: (value: {enabled: boolean}) => void;
  const delayed = new Promise<{enabled: boolean}>(resolve => { finish = resolve; });
  let reads = 0;
  let inbox = 0;
  const request = async (path: string, options?: RequestInit) => {
    if (path !== preferencePath) { inbox++; return []; }
    if (options?.method === "PUT") return {enabled: false};
    reads++;
    if (reads === 2) return delayed;
    return {enabled: reads === 1};
  };
  const view = (revision: number) => <Workspace {...base} kind="notifications" request={request} syncRevision={revision}/>;
  const {rerender} = render(view(0));
  const toggle = await screen.findByRole("switch", {checked: true});
  rerender(view(1));
  expect(reads).to.equal(2);
  fireEvent.click(toggle);
  await screen.findByRole("switch", {checked: false});
  await waitFor(() => expect(reads).to.equal(3));
  finish({enabled: true});
  await delayed;
  await screen.findByRole("switch", {checked: false});
  expect(inbox).to.equal(1);
});

const savedAddress = {
  provider: "email", hint: "s•••@example.test", merged_at: "2026-12-11T08:13:00",
  revision: "c".repeat(64), replace_revision: "d".repeat(64),
};

for (const [locale, remove, replace, confirm, done] of [
  ["ru", "Отключить сохранённую привязку", "Заменить основную почту", "Подтвердить замену почты", "Основная почта заменена. Прежний адрес отключён."],
  ["en", "Unlink saved sign-in method", "Replace primary email", "Confirm email change", "The primary email was updated. The previous address was unlinked."],
  ["uk", "Від’єднати збережений спосіб входу", "Замінити основну пошту", "Підтвердити зміну пошти", "Основну пошту змінено. Попередню адресу від’єднано."],
] as const) {
  it("uses a separate confirmation to replace the primary email in " + locale, async () => {
    localStorage.setItem("rw_lang", locale);
    let linked = true;
    const reload = fn(async () => {});
    const request = fn(async (path: string, options?: RequestInit) => {
      if (options?.method === "POST") {
        expect(path).to.equal("/api/me/security/login-methods/email/replace");
        expect(JSON.parse(String(options.body))).to.deep.equal({revision:savedAddress.replace_revision, password:"current-password"});
        linked = false;
        return {ok:true};
      }
      if (path !== "/api/me/security-center") return [];
      return {login_methods:{email:{primary_linked:true, merged_links:linked ? 1 : 0}}, retained_logins:linked ? [savedAddress] : []};
    });
    try {
      render(<LangProvider><Workspace {...base} reload={reload} kind="security" request={request}/></LangProvider>);
      const trigger = await screen.findByRole("button", {name:new RegExp("^" + replace + ".*example")});
      fireEvent.click(trigger);
      expect(screen.getByRole("button", {name:new RegExp("^" + remove)}).hasAttribute("disabled")).to.be.true;
      const submit = screen.getByRole("button", {name:confirm});
      const input = submit.closest("form")!.querySelector("input")!;
      expect(document.activeElement).to.equal(input);
      expect(document.getElementById(input.getAttribute("aria-describedby")!)?.textContent).to.be.ok;
      fireEvent.change(input, {target:{value:"current-password"}});
      fireEvent.click(submit);
      await screen.findByText(done);
      await waitFor(() => expect(screen.queryByText(/s•••@example/)).to.be.null);
      expect(reload.mock.calls).to.have.lengthOf(1);
    } finally {
      localStorage.removeItem("rw_lang");
    }
  });
}

it("only detaches the selected saved login and never offers to replace an unverified email", async () => {
  const first = {...savedAddress, replace_revision:undefined};
  const second = {...first, hint:"z•••@other.test", revision:"b".repeat(64)};
  let linked = true;
  const request = fn(async (path: string, options?: RequestInit) => {
    if (options?.method === "POST") {
      expect(path).to.equal("/api/me/security/login-methods/retained/unlink");
      expect(JSON.parse(String(options.body))).to.deep.equal({revision:second.revision, password:"current-password"});
      linked = false;
      return {ok:true};
    }
    if (path !== "/api/me/security-center") return [];
    return {login_methods:{email:{primary_linked:true, merged_links:linked ? 2 : 1}},
      retained_logins:[first, ...(linked ? [second] : []), {...first,revision:"bad"}, null]};
  });
  render(<Workspace {...base} kind="security" request={request}/>);
  const selected = await screen.findByRole("button", {name:/Отключить сохранённую привязку.*other/});
  expect(screen.queryByRole("button", {name:/Заменить основную почту/})).to.be.null;
  expect(screen.getAllByRole("button", {name:/Отключить сохранённую привязку/})).to.have.lengthOf(2);
  fireEvent.click(selected);
  fireEvent.change(screen.getByLabelText("Текущий пароль"), {target:{value:"current-password"}});
  fireEvent.click(screen.getByRole("button", {name:"Подтвердить отключение привязки"}));
  await screen.findByText("Сохранённая привязка отключена.");
  await waitFor(() => expect(screen.queryByText(/z•••@other/)).to.be.null);
  expect(screen.getByText(/s•••@example/)).to.exist;
});

it("returns focus to the password or refresh after a saved login change is rejected", async () => {
  let submissions = 0;
  const request = fn(async (path: string, options?: RequestInit) => {
    if (options?.method === "POST") {
      expect(path).to.equal("/api/me/security/login-methods/email/replace");
      throw Object.assign(Error("Change rejected"), {status: ++submissions === 1 ? 401 : 409});
    }
    if (path !== "/api/me/security-center") return [];
    return {login_methods:{email:{primary_linked:true, merged_links:1}}, retained_logins:[savedAddress]};
  });
  render(<Workspace {...base} kind="security" request={request}/>);
  const inventory = within(await screen.findByRole("region", {name:"Способы входа"}));
  fireEvent.click(inventory.getByRole("button", {name:/Заменить основную почту/}));
  const password = inventory.getByLabelText("Текущий пароль") as HTMLInputElement;
  const confirmation = inventory.getByRole("button", {name:"Подтвердить замену почты"});

  fireEvent.change(password, {target:{value:"wrong-password"}});
  confirmation.focus();
  fireEvent.click(confirmation);
  const error = await inventory.findByText("Текущий пароль неверен.");
  await waitFor(() => expect(document.activeElement === password).to.be.true);
  expect(password.value).to.equal("");
  expect(password.getAttribute("aria-invalid")).to.equal("true");
  expect(password.getAttribute("aria-describedby")?.split(" ")).to.include(error.id);

  fireEvent.change(password, {target:{value:"current-password"}});
  confirmation.focus();
  fireEvent.click(confirmation);
  const refresh = await inventory.findByRole("button", {name:"Обновить данные"});
  await waitFor(() => expect(document.activeElement === refresh).to.be.true);
  fireEvent.click(refresh);
  const updated = await screen.findByRole("heading", {name:"Способы входа"});
  await waitFor(() => expect(document.activeElement === updated).to.be.true);
  expect(submissions).to.equal(2);
});

it("keeps security refresh keyboard-accessible through a failed reload and a retry", async () => {
  const user = userEvent.setup();
  let reads = 0;
  let writes = 0;
  const links = {...signInLinks, vk:{...signInLinks.vk, unlink_revision:"f".repeat(64)}};
  const request = async (path: string, options?: RequestInit) => {
    if (options?.method === "POST") {
      writes++;
      throw Object.assign(Error("Conflict"), {status:409});
    }
    if (path !== "/api/me/security-center") return [];
    if (++reads === 2) throw Error("offline");
    return {login_methods:reads === 1 ? links : signInLinks};
  };
  render(<Workspace {...base} kind="security" request={request}/>);
  const open = await screen.findByRole("button", {name:"Отключить основную привязку VK"});
  expect(document.activeElement === document.body).to.be.true;
  fireEvent.click(open);
  fireEvent.change(screen.getByLabelText("Текущий пароль"), {target:{value:"current-password"}});
  fireEvent.click(screen.getByRole("button", {name:"Подтвердить отключение VK"}));
  const refresh = await screen.findByRole("button", {name:"Обновить данные"});
  await waitFor(() => expect(document.activeElement === refresh).to.be.true);
  await user.keyboard("{Enter}");
  const alert = await screen.findByText("Не удалось загрузить настройки безопасности.");
  const retry = within(alert).getByRole("button", {name:"Обновить данные"});
  await waitFor(() => expect(document.activeElement === retry).to.be.true);
  await user.keyboard("{Enter}");
  const updated = await screen.findByRole("heading", {name:"Способы входа"});
  await waitFor(() => expect(document.activeElement === updated).to.be.true);
  expect(reads).to.equal(3);
  expect(writes).to.equal(1);
});

it("does not steal focus when a security reload finishes after the customer moved on", async () => {
  let complete!: () => void;
  let reads = 0;
  const request = async (path: string) => {
    if (path !== "/api/me/security-center") return [];
    if (++reads === 1) throw Error("offline");
    await new Promise<void>(resolve => { complete = resolve; });
    return {login_methods:signInLinks};
  };
  render(<><button>Other section</button><Workspace {...base} kind="security" request={request}/></>);
  const retry = await screen.findByRole("button", {name:"Обновить данные"});
  retry.focus();
  fireEvent.click(retry);
  const outside = screen.getByRole("button", {name:"Other section"});
  outside.focus();
  complete();
  await screen.findByRole("heading", {name:"Способы входа"});
  expect(document.activeElement === outside).to.be.true;
});

it("keeps resume and DNS changes on the displayed subscription if another device selects a different primary", async () => {
  const writes: unknown[] = [];
  const reads: string[] = [];
  async function request(path: string, options?: RequestInit) {
    if (options?.method) {
      writes.push([path, JSON.parse(String(options.body))]);
      return {ok: true, mode: "kids"};
    }
    if (path === "/api/me/billing-center") return {subscription: {id: 12, status: "frozen"}};
    // Unqualified requests now resolve to the other device's primary subscription.
    const id = path.endsWith("?subscription_id=12") ? 12 : 29;
    if (path.startsWith("/api/me/filter")) {
      reads.push(path);
      return {enabled: true, subscription_id: id, mode: null, modes: [{key: "kids", title: "Детский режим"}]};
    }
    if (path.startsWith("/api/me/freeze")) {
      reads.push(path);
      return {enabled: true, subscription_id: id, frozen: {until: "2027-01-03T12:00:00Z"}};
    }
    return {};
  }
  render(<Workspace {...base} kind="subscription" request={request}/>);
  const resume = await screen.findByRole("button", {name: "Разморозить сейчас"});
  const filter = await screen.findByRole("button", {name: "Детский режим"});
  fireEvent.click(resume);
  await waitFor(() => expect(reads.length).to.equal(3));
  fireEvent.click(filter);
  await waitFor(() => expect(writes.length).to.equal(2));
  expect(writes).to.deep.equal([
    ["/api/me/freeze/thaw", {subscription_id: 12}],
    ["/api/me/filter", {mode: "kids", subscription_id: 12}],
  ]);
  expect(reads.sort()).to.deep.equal(["/api/me/filter?subscription_id=12", "/api/me/freeze?subscription_id=12", "/api/me/freeze?subscription_id=12"]);
});

it("does not offer actions when the filter and pause responses belong to a different subscription", async () => {
  const request = async (path: string) => {
    if (path === "/api/me/billing-center") return {subscription: {id: 12, status: "frozen"}};
    if (path.startsWith("/api/me/filter")) return {enabled: true, subscription_id: 29, mode: "kids", modes: []};
    if (path.startsWith("/api/me/freeze")) return {enabled: true, subscription_id: 29, frozen: {until: "2027-01-03T12:00:00Z"}};
    return {};
  };
  await act(async () => { render(<Workspace {...base} kind="subscription" request={request}/>); });
  screen.getByText("Ваша подписка");
  expect(screen.queryByRole("button", {name: "Разморозить сейчас"}) === null).to.be.true;
  expect(screen.queryByRole("button", {name: "Без фильтра"}) === null).to.be.true;
});
