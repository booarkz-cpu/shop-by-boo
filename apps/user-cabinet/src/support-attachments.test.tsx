import React,{useState} from 'react';
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn, spyOn, restoreAllMocks} from "@vitest/spy";
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import {AttachmentUpload,AttachmentFiles} from './support-attachments';
import {translate} from './i18n';
afterEach(()=>{cleanup();restoreAllMocks()});
it('reuses the upload key after an uncertain response',async(t)=>{
 t.mock.method(globalThis.crypto.subtle, 'digest', async () => new Uint8Array(32).buffer);
 let generated=0;
 t.mock.method(globalThis.crypto, 'randomUUID', () => 'upload-key-'+(++generated));
 let attempts=0;
 const request=fn(async(_p:string,_o?:RequestInit)=>{if(++attempts===1)throw Error('Ответ потерян');return {id:8,name:'log.txt',size:3,sha256:'00'.repeat(32)}});
 function Host(){const [value,setValue]=useState<any[]>([]);return <AttachmentUpload ticketId={4} request={request} value={value} onChange={setValue}/>}
 render(<Host/>);const input=screen.getByLabelText(/Вложения/);const file=new File(['abc'],'log.txt',{type:'text/plain'});
 fireEvent.change(input,{target:{files:[file]}});await screen.findByText('Ответ потерян');
 await waitFor(()=>expect((input as HTMLInputElement).disabled).to.equal(false));
 fireEvent.change(input,{target:{files:[file]}});await screen.findByText(/log.txt · 1 КБ/);
 expect(request.mock.calls).to.have.lengthOf(2);expect(request.mock.calls[0][0]).to.equal('/api/me/support/tickets/4/attachments');
 expect(request.mock.calls[0][1]!.headers).to.deep.equal(request.mock.calls[1][1]!.headers);
 expect(JSON.parse(String(request.mock.calls[1][1]!.body))).to.deep.equal({name:'log.txt',content_base64:'YWJj'});
});
it('downloads through the protected endpoint with no public media link',async()=>{
 const request=fn(async(_p:string)=>({name:'log.txt',content_base64:'YWJj'}));
 const create=fn((_blob:Blob)=> 'blob:private-file');Object.defineProperty(URL,'createObjectURL',{value:create,configurable:true});Object.defineProperty(URL,'revokeObjectURL',{value:fn(),configurable:true});
 const click=spyOn(HTMLAnchorElement.prototype,'click').mockImplementation(()=>{});
 render(<AttachmentFiles files={[{id:8,name:'log.txt',size:3}]} request={request}/>);
 fireEvent.click(screen.getByRole('button',{name:'log.txt · 1 КБ'}));await waitFor(()=>expect(click.mock.calls).not.to.be.empty);
 expect(request.mock.calls).to.deep.include(['/api/me/support/attachments/8']);expect(create.mock.calls[0][0].type).to.equal('application/octet-stream');
});

it('recovers lost draft ids and allows removing excess files',async()=>{
 const request=fn(async(path:string,options?:RequestInit)=>options?.method==='DELETE'?{ok:true}:Array.from({length:4},(_,i)=>({id:i+1,name:`log${i+1}.txt`,size:3})));
 function Host(){const [value,setValue]=useState<any[]>([]);return <AttachmentUpload ticketId={4} request={request} value={value} onChange={setValue}/>}
 render(<Host/>);fireEvent.click(screen.getByRole('button',{name:'Восстановить загруженные файлы'}));
 await screen.findByText(/log4.txt/);expect(request.mock.calls).to.deep.include(['/api/me/support/tickets/4/attachments/drafts']);
 expect((screen.getByLabelText(/Вложения/) as HTMLInputElement).disabled).to.equal(true);
 fireEvent.click(screen.getByRole('button',{name:'Убрать из сообщения log3.txt'}));
 await waitFor(()=>expect(screen.queryByText(/log3.txt/)).to.be.null);
 expect(request.mock.calls).to.deep.include(['/api/me/support/attachments/3',{method:'DELETE'}]);
});

const attachment = {id: 8, name: 'log.txt', size: 3};

for (const [lang, remove, recover, error] of [
 ['ru', 'Убрать из сообщения', 'Восстановить загруженные файлы', 'Ответ потерян'],
 ['en', 'Remove from message', 'Restore uploaded files', 'Response lost'],
 ['uk', 'Прибрати з повідомлення', 'Відновити завантажені файли', 'Відповідь втрачено'],
] as const) {
 it(`returns attachment focus after a successful removal (${lang})`, async () => {
  let complete!: () => void;
  const request = fn(async (_path: string, _options?: RequestInit) => new Promise<void>(resolve => { complete = resolve; }));
  function Host() {
   const [value, setValue] = useState([attachment]);
   return <AttachmentUpload ticketId={4} request={request} value={value} onChange={setValue} label={text => translate(lang, text)}/>;
  }
  render(<Host/>);
  const control = screen.getByRole('button', {name: `${remove} log.txt`});
  control.focus();
  fireEvent.click(control);
  expect(document.activeElement).to.equal(control);
  const pendingAvailability = control.getAttribute('aria-disabled');
  fireEvent.click(control);
  complete();
  await waitFor(() => expect(document.activeElement).to.equal(screen.getByRole('button', {name: recover})));
  expect(control.isConnected).to.equal(false);
  expect(pendingAvailability).to.equal('true');
  expect(request.mock.calls).to.deep.equal([['/api/me/support/attachments/8', {method: 'DELETE'}]]);
 });

 it(`keeps attachment focus available for retry after a failure (${lang})`, async () => {
  const request = fn(async () => { throw Error(error); });
  render(<AttachmentUpload ticketId={4} request={request} value={[attachment]} onChange={fn()} label={text => translate(lang, text)}/>);
  const control = screen.getByRole('button', {name: `${remove} log.txt`});
  control.focus();
  fireEvent.click(control);
  expect((await screen.findByRole('alert')).textContent).to.equal(error);
  expect(document.activeElement).to.equal(control);
  expect(control.getAttribute('aria-disabled')).to.equal(null);
 });
}

it('leaves focus with the user if they move away while deletion is pending', async () => {
 let complete!: () => void;
 const request = fn(async () => new Promise<void>(resolve => { complete = resolve; }));
 function Host() {
  const [value, setValue] = useState([attachment]);
  return <><AttachmentUpload ticketId={4} request={request} value={value} onChange={setValue}/><button type="button">Другой элемент</button></>;
 }
 render(<Host/>);
 const control = screen.getByRole('button', {name: 'Убрать из сообщения log.txt'});
 control.focus();
 fireEvent.click(control);
 const other = screen.getByRole('button', {name: 'Другой элемент'});
 other.focus();
 complete();
 await waitFor(() => expect(control.isConnected).to.equal(false));
 expect(document.activeElement).to.equal(other);
});

for (const prefix of ["me", "admin"]) {
 for (const recover of [false, true]) {
  it(`${prefix}: assigns a new upload key when the next reply reuses a ${recover ? "recovered" : "confirmed"} file`, async () => {
   const keys: string[] = [];
   const file = new File(["abc"], "log.txt", {type: "text/plain"});
   const item = {id: 8, name: file.name, size: 3, sha256: "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"};
   const request = async (path: string, options?: RequestInit) => {
    if (path.endsWith("/drafts")) return [item];
    expect(path).to.equal(`/api/${prefix}/support/tickets/4/attachments`);
    keys.push(new Headers(options?.headers).get("Idempotency-Key")!);
    if (recover && keys.length === 1) throw Error("Ответ потерян");
    return {...item, id: keys[0] === keys.at(-1) ? 8 : 9};
   };
   function Host() {
    const [value, setValue] = useState<typeof item[]>([]);
    return <>
     <AttachmentUpload prefix={prefix} ticketId={4} request={request} value={value} onChange={setValue}/>
     <button onClick={() => setValue([])}>Отправить ответ</button>
     <output>{value.map(x => x.id).join(",")}</output>
    </>;
   }
   render(<Host/>);
   const choose = () => fireEvent.change(screen.getByLabelText(/Вложения/), {target: {files: [file]}});
   choose();
   if (recover) {
    await screen.findByText("Ответ потерян");
    fireEvent.click(screen.getByRole("button", {name: "Восстановить загруженные файлы"}));
   }
   await screen.findByText("8");
   fireEvent.click(screen.getByRole("button", {name: "Отправить ответ"}));
   choose();
   await waitFor(() => expect(keys).to.have.length(2));
   expect(keys[0]).to.be.a("string").and.not.empty;
   expect(keys[1]).to.be.a("string").and.not.empty.and.not.equal(keys[0]);
   await screen.findByText("9");
  });
 }
}
