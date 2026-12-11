import React from 'react';
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn} from "@vitest/spy";
import {act,cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import {LangProvider} from './i18n';
import {SubscriptionCommerce} from './subscription-commerce';
afterEach(()=>cleanup());
it('retains the quote and payment key after an uncertain purchase response',async()=>{
 let attempt=0;const current={plan_id:1,traffic_gb:100,devices:2,expires_at:'2026-12-01T00:00:00Z'};
 const request=fn(async(p:string,o?:RequestInit)=>{
  if(p.endsWith('/commerce'))return {subscription_id:1,current,balance:'100.00',currency:'RUB',plans:[],packages:[{id:1,traffic_gb:50,price:'25.00'}]};
  if(p.endsWith('/quote'))return {id:'fixed-quote',amount:'25.00',currency:'RUB',expires_at:'2026-10-02T15:01:00Z',before:current,after:{...current,traffic_gb:150}};
  if(p.endsWith('/purchase')){if(++attempt===1)throw Error('Ответ потерян');return {id:9}}
  return [];
 });
 render(<SubscriptionCommerce request={request} reload={async()=>{}}/>);
 await screen.findByLabelText('Новые условия');fireEvent.change(screen.getByLabelText('Новые условия'),{target:{value:'traffic_addon:1'}});fireEvent.click(screen.getByRole('button',{name:'Рассчитать доплату'}));await screen.findByText('К оплате: 25.00 RUB');
 fireEvent.click(screen.getByRole('button',{name:'Подтвердить с кошелька'}));await screen.findByText('Ответ потерян');await waitFor(()=>expect((screen.getByRole('button',{name:'Подтвердить с кошелька'}) as HTMLButtonElement).disabled).to.equal(false));fireEvent.click(screen.getByRole('button',{name:'Подтвердить с кошелька'}));await screen.findByText('Заказ принят. Его статус показан ниже.');
 const calls=request.mock.calls.filter(([p])=>p.endsWith('/purchase'));expect(calls).to.have.lengthOf(2);expect(calls[0][1]!.headers).to.deep.equal(calls[1][1]!.headers);expect(JSON.parse(String(calls[1][1]!.body))).to.deep.equal({quote_id:'fixed-quote'});
});

for (const stale of ['success','failure']) {
 it('keeps the refreshed subscription catalog after a late '+stale,async()=>{
  let resolve!: (value:unknown)=>void;
  let reject!: (error:Error)=>void;
  const first=new Promise((yes,no)=>{resolve=yes;reject=no});
  const catalog={current:{traffic_gb:1,devices:2},plans:[],packages:[],currency:'RUB'};
  let reads=0;
  const request=async(path:string)=>{
   if(path.endsWith('/operations'))return [];
   if(++reads===1)return first;
   if(reads===2)throw Error('Temporary outage');
   return {...catalog,balance:'80'};
  };
  render(<SubscriptionCommerce request={request} reload={async()=>{}}/>);
  const refresh=screen.getByRole('button',{name:'Обновить статус заказов'});
  fireEvent.click(refresh);
  await screen.findByText('Temporary outage');
  fireEvent.click(refresh);
  await screen.findByText(/Баланс: 80 RUB/);
  await act(async()=>{
   if(stale==='success')resolve({...catalog,balance:'10'});
   else reject(Error('Late outage'));
  });
  expect(screen.queryByRole('alert')).to.be.null;
  expect(screen.getByText(/Баланс: 80 RUB/)).to.be.ok;
  expect(reads).to.equal(3);
 });
}

for (const copy of [
 {lang:'en',terms:'New terms',calculate:'Calculate additional charge',confirm:'Confirm wallet payment',due:'Amount due:',days:'2 days',status:'Refunded',error:'Insufficient wallet funds'},
 {lang:'uk',terms:'Нові умови',calculate:'Розрахувати доплату',confirm:'Підтвердити оплату з гаманця',due:'До сплати:',days:'2 дні',status:'Повернено',error:'Недостатньо коштів у гаманці'},
]) {
 it('shows the quote, order history and wallet error in '+copy.lang,async()=>{
  localStorage.setItem('rw_lang',copy.lang);
  try {
   const current={traffic_gb:1,devices:null,expires_at:'2026-12-01T00:00:00Z'};
   const request=async(path:string)=>{
    if(path.endsWith('/commerce'))return {subscription_id:7,current,balance:50,currency:'EUR',plans:[{id:2,name:'Mini',price:5,duration_days:2}],packages:[]};
    if(path.endsWith('/operations'))return [{id:1,payment_id:3,amount:5,currency:'EUR',status:'refunded',created_at:current.expires_at,after:current}];
    if(path.endsWith('/quote'))return {id:'q',amount:5,currency:'EUR',expires_at:current.expires_at,before:current,after:{...current,devices:4}};
    throw Error('Недостаточно средств в кошельке');
   };
   render(<LangProvider><SubscriptionCommerce request={request} reload={async()=>{}}/></LangProvider>);
   const select=await screen.findByLabelText(copy.terms);
   expect(screen.getByText('Mini · 5 EUR / '+copy.days)).to.be.ok;
   expect(screen.getByText(new RegExp(copy.status))).to.be.ok;
   fireEvent.change(select,{target:{value:'subscription_change:2'}});
   fireEvent.click(screen.getByRole('button',{name:copy.calculate}));
   await screen.findByText(copy.due+' 5 EUR');
   fireEvent.click(screen.getByRole('button',{name:copy.confirm}));
   expect((await screen.findByRole('alert')).textContent).to.equal(copy.error);
  } finally {localStorage.removeItem('rw_lang')}
 });
}

it('refreshes the paid order and balance when the dashboard refresh fails',async()=>{
 const state={traffic_gb:1,devices:2,expires_at:'2026-12-20T00:00:00Z'};
 let purchases=0;
 const request=async(path:string)=>{
  if(path.endsWith('/purchase')){purchases++;return {id:9}}
  if(path.endsWith('/operations'))return purchases?[{id:9,payment_id:9,amount:5,currency:'EUR',status:'queued',created_at:state.expires_at,after:state}]:[];
  if(path.endsWith('/quote'))return {id:'quote',amount:5,currency:'EUR',expires_at:state.expires_at,before:state,after:state};
  return {subscription_id:7,current:state,balance:purchases?45:50,currency:'EUR',plans:[{id:2,name:'Mini',price:5,duration_days:2}],packages:[]};
 };
 render(<SubscriptionCommerce request={request} reload={async()=>{throw Error('Dashboard offline')}}/>);
 fireEvent.change(await screen.findByLabelText('Новые условия'),{target:{value:'subscription_change:2'}});
 fireEvent.click(screen.getByRole('button',{name:'Рассчитать доплату'}));
 fireEvent.click(await screen.findByRole('button',{name:'Подтвердить с кошелька'}));
 await screen.findByText('Заказ №9 · 5 EUR');
 expect(screen.getByText(/Баланс: 45 EUR/)).to.be.ok;
 expect((await screen.findByRole('alert')).textContent).to.equal('Dashboard offline');
 expect(screen.queryByRole('button',{name:'Подтвердить с кошелька'})).to.be.null;
 expect(purchases).to.equal(1);
});
