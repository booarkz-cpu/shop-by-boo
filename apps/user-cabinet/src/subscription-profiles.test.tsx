import React from 'react';
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn} from "@vitest/spy";
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import {LangProvider} from './i18n';
import {deviceLimitLabel, durationLabel} from "./subscription-limits";
import {SubscriptionProfiles} from './subscription-profiles';
afterEach(cleanup);
it('binds profile selection and rename to the visible profile id',async()=>{
 const request=fn(async(_p:string,_o?:RequestInit)=>({})),reload=fn(async()=>{});
 render(<SubscriptionProfiles profiles={[{id:4,name:'Телефон',plan:'Тариф',status:'active',is_primary:false}]} request={request} reload={reload}/>);
 expect(screen.getByText('Безлимитный трафик · Лимит устройств по настройке сервиса')).to.be.ok;
 fireEvent.click(screen.getByRole('button',{name:'Выбрать подписку'}));
 await waitFor(()=>expect(reload.mock.calls).to.have.lengthOf(1));
 expect(request.mock.calls[0][0]).to.equal('/api/me/subscriptions/4/select');
 fireEvent.change(screen.getByLabelText('Название подписки №4'),{target:{value:' Планшет '}});
 fireEvent.click(screen.getByRole('button',{name:'Сохранить название'}));
 await waitFor(()=>expect(reload.mock.calls).to.have.lengthOf(2));
 expect(request.mock.calls[1][0]).to.equal('/api/me/subscriptions/4');
 expect(JSON.parse(String(request.mock.calls[1][1]!.body))).to.deep.equal({name:'Планшет'});
});

it('distinguishes inherited device limits and formats explicit counts in all cabinet languages',()=>{
 expect(deviceLimitLabel(null,'en')).to.equal('Device limit set by the service');
 expect(deviceLimitLabel(null,'uk')).to.equal('Ліміт пристроїв визначає сервіс');
 expect(deviceLimitLabel(1,'en')).to.equal('1 device');
 expect(deviceLimitLabel(4,'en')).to.equal('4 devices');
 expect(deviceLimitLabel(2,'ru')).to.equal('2 устройства');
 expect(deviceLimitLabel(4,'uk')).to.equal('4 пристрої');
 expect(deviceLimitLabel(11,'ru')).to.equal('11 устройств');
});

for(const copy of [
 {lang:'en',name:'Name of subscription #6',save:'Save name',select:'Select subscription',error:'Subscription not found',status:'Expired'},
 {lang:'uk',name:'Назва підписки №6',save:'Зберегти назву',select:'Вибрати підписку',error:'Підписку не знайдено',status:'Термін минув'},
]){
 it('localizes subscription selection, rename and errors in '+copy.lang,async()=>{
  localStorage.setItem('rw_lang',copy.lang);
  try{
   const request=async()=>{throw Error('Подписка не найдена')};
   render(<LangProvider><SubscriptionProfiles profiles={[{id:6,name:'Personal',plan_id:2,status:'expired'}]} request={request} reload={async()=>{}}/></LangProvider>);
   expect(screen.getByLabelText(copy.name)).to.be.ok;
   expect(screen.getByRole('button',{name:copy.save})).to.be.ok;
   expect(screen.getByText(new RegExp(copy.status))).to.be.ok;
   fireEvent.click(screen.getByRole('button',{name:copy.select}));
   expect((await screen.findByRole('alert')).textContent).to.equal(copy.error);
  }finally{localStorage.removeItem('rw_lang')}
 });
}

it('inflects the displayed trial duration in all cabinet languages', () => {
  for (const [days, ru, en, uk] of [
    [1, '1 день', '1 day', '1 день'],
    [3, '3 дня', '3 days', '3 дні'],
    [11, '11 дней', '11 days', '11 днів'],
    [21, '21 день', '21 days', '21 день'],
  ] as const) {
    expect(durationLabel(days, 'ru')).to.equal(ru);
    expect(durationLabel(days, 'en')).to.equal(en);
    expect(durationLabel(days, 'uk')).to.equal(uk);
  }
});
