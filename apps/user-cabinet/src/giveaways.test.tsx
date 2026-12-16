import React from 'react';
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn} from "@vitest/spy";
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {LangProvider} from './i18n';
import {GiveawayCard,Giveaways} from './giveaways';
afterEach(cleanup);
const row={id:1,title:'Prize wheel',description:'Free',kind:'wheel',phase:'open',entry_count:0,max_entries:10,winners_count:1,ends_at:'2027-01-01T00:00:00Z',prizes:[{amount:'0',weight:3},{amount:'5',weight:1}],currency:'RUB',my_entry:null};
it('shows odds and sends no client-controlled prize',async()=>{
 const request=fn().mockResolvedValue({...row,my_entry:{outcome:'won',reward_amount:'5'}}),done=fn();
 render(<GiveawayCard row={row} request={request} onDone={done}/>);
 expect(screen.getByText(/75,00%/)).to.be.ok;fireEvent.click(screen.getByText('Получить результат колеса'));
 await waitFor(()=>expect(done.mock.calls).to.have.lengthOf(1));expect(request.mock.calls).to.deep.include(['/api/me/giveaways/1/enter',{method:'POST'}]);
});
it('does not offer a second entry and shows a saved reward',()=>{
 render(<GiveawayCard row={{...row,my_entry:{outcome:'won',reward_amount:'5'}}} request={fn()} onDone={fn()}/>);
 expect(screen.queryByText('Получить результат колеса')).to.be.null;expect(screen.getByRole('status').textContent).to.include('начислено 5 RUB');
});
it('a network failure leaves a retry available without claiming a win',async()=>{
 const request=fn().mockRejectedValue(new Error('Connection lost'));render(<GiveawayCard row={row} request={request} onDone={fn()}/>);
 fireEvent.click(screen.getByText('Получить результат колеса'));await screen.findByRole('alert');expect(screen.queryByText('Вы выиграли')).to.be.null;expect(screen.getByText('Получить результат колеса').hasAttribute('disabled')).to.equal(false);
});
it('keeps previous campaigns when loading a next page',async()=>{
 const request=fn().mockResolvedValueOnce({items:[row],next_after:1}).mockResolvedValueOnce({items:[{...row,id:2,title:'Next'}],next_after:null});
 render(<Giveaways request={request} reload={fn()}/>);await screen.findByText('Prize wheel');fireEvent.click(screen.getByText('Показать ещё'));await screen.findByText('Next');expect(screen.getByText('Prize wheel')).to.be.ok;
});

it('announces an empty campaign list only after a successful refresh', async () => {
  let attempts = 0;
  const request = async () => {
    if (++attempts === 1) throw Error('Нет связи');
    return {items: [], next_after: null};
  };
  render(<Giveaways request={request} reload={async () => {}}/>);
  await screen.findByRole('alert');
  expect(screen.queryByText('Опубликованных акций пока нет.')).to.be.null;
  fireEvent.click(screen.getByRole('button', {name:'Обновить результаты'}));
  await screen.findByText('Опубликованных акций пока нет.');
  expect(screen.queryByRole('alert')).to.be.null;
  expect(attempts).to.equal(2);
});

for (const [language, enter, winner, odds] of [
  ['en', 'Spin the prize wheel', 'You won · credited 5 RUB', '0 RUB · chance 75.00%'],
  ['uk', 'Крутити колесо призів', 'Ви виграли · нараховано 5 RUB', '0 RUB · імовірність 75,00%'],
]) {
  it('localizes a loaded wheel and its confirmed reward in ' + language, async () => {
    localStorage.setItem('rw_lang', language);
    try {
      const request = async (path: string) => path.endsWith('/enter')
        ? {...row, my_entry:{outcome:'won', reward_amount:'5'}}
        : {items:[row], next_after:null};
      render(<LangProvider><Giveaways request={request} reload={async()=>{}}/></LangProvider>);
      const button = await screen.findByRole('button', {name:enter});
      expect(screen.getByText(odds)).to.be.ok;
      fireEvent.click(button);
      await screen.findByText(winner);
      expect(screen.queryByRole('button', {name:enter})).to.be.null;
    } finally {
      localStorage.removeItem('rw_lang');
    }
  });
}

for (const moveFocus of [false, true]) {
  it(moveFocus ? 'preserves focus moved away while entry is pending' : 'focuses the result when the entry button disappears', async () => {
    let finish!: (value: unknown) => void;
    const pending = new Promise(resolve => {finish = resolve;});
    const request = async (path: string) => path.endsWith('/enter') ? pending : {items: [row], next_after: null};
    render(<Giveaways request={request} reload={async () => {}}/>);
    const enter = await screen.findByRole('button', {name: 'Получить результат колеса'});
    const refresh = screen.getByRole('button', {name: 'Обновить результаты'});
    enter.focus();
    fireEvent.click(enter);
    if (moveFocus) refresh.focus();
    finish({...row, my_entry: {outcome: 'won', reward_amount: '5'}});
    const result = await screen.findByText('Вы выиграли · начислено 5 RUB');
    expect(document.activeElement === (moveFocus ? refresh : result)).to.equal(true);
  });
}

for (const [language, button, message] of [
  ['en', 'Spin the prize wheel', 'Verify your email before entering.'],
  ['uk', 'Крутити колесо призів', 'Підтвердьте електронну адресу, щоб взяти участь.'],
]) {
  it('explains an email verification refusal in ' + language, async () => {
    localStorage.setItem('rw_lang', language);
    try {
      const request = async () => {throw new Error('Сначала подтвердите email');};
      render(<LangProvider><GiveawayCard row={row} request={request} onDone={fn()}/></LangProvider>);
      fireEvent.click(screen.getByRole('button', {name:button}));
      expect((await screen.findByRole('alert')).textContent).to.equal(message);
      expect(screen.queryByRole('status')).to.be.null;
    } finally {
      localStorage.removeItem('rw_lang');
    }
  });
}

it('keeps a confirmed entry when an older refresh finishes afterwards', async () => {
  let finishRefresh!: (value: unknown) => void;
  const olderSnapshot = new Promise(resolve => {finishRefresh = resolve;});
  const awarded = {...row, entry_count:1, my_entry:{outcome:'won', reward_amount:'5'}};
  const page = (items: unknown[]) => ({items, next_after:null});
  const request = fn()
    .mockResolvedValueOnce(page([row]))
    .mockReturnValueOnce(olderSnapshot)
    .mockResolvedValueOnce(awarded)
    .mockResolvedValueOnce(page([{...awarded, title:'Updated campaign'}]));
  render(<Giveaways request={request} reload={async()=>{}}/>);
  const enter = await screen.findByRole('button', {name:'Получить результат колеса'});
  fireEvent.click(screen.getByRole('button', {name:'Обновить результаты'}));
  fireEvent.click(enter);
  await screen.findByText('Вы выиграли · начислено 5 RUB');
  finishRefresh(page([row, {...row, id:2, title:'Second campaign', phase:'closed'}]));
  await screen.findByText('Second campaign');
  expect(screen.queryByText('Вы выиграли · начислено 5 RUB')).to.be.ok;
  expect(screen.queryByRole('button', {name:'Получить результат колеса'})).to.be.null;
  fireEvent.click(screen.getByRole('button', {name:'Обновить результаты'}));
  await screen.findByText('Updated campaign');
});

for (const [language, action, pendingLabel, errorLabel] of [
  ['ru', 'Получить результат колеса', 'Отправка…', 'Сначала подтвердите email'],
  ['en', 'Spin the prize wheel', 'Submitting…', 'Verify your email before entering.'],
  ['uk', 'Крутити колесо призів', 'Надсилання…', 'Підтвердьте електронну адресу, щоб взяти участь.'],
] as const) {
  it('keeps keyboard retry available during a rejected entry in ' + language, async () => {
    localStorage.setItem('rw_lang', language);
    try {
      let rejectEntry!: (error: Error) => void;
      const request = fn()
        .mockImplementationOnce(() => new Promise((_resolve, reject) => { rejectEntry = reject; }))
        .mockResolvedValueOnce({...row, my_entry:{outcome:'entered', reward_amount:'0'}});
      const done = fn();
      const user = userEvent.setup();
      render(<LangProvider><GiveawayCard row={row} request={request} onDone={done}/></LangProvider>);
      const button = screen.getByRole('button', {name: action});
      await user.tab();
      expect(document.activeElement).to.equal(button);
      await user.keyboard('{Enter}');
      expect(screen.getByRole('button', {name: pendingLabel})).to.equal(button);
      const pending = button.getAttribute('aria-disabled');
      const retainsKeyboardFocus = document.activeElement === button;
      await user.keyboard('{Enter}{Space}');
      expect(request.mock.calls).to.have.lengthOf(1);
      rejectEntry(Error('Сначала подтвердите email'));
      expect((await screen.findByRole('alert')).textContent).to.equal(errorLabel);
      expect(document.activeElement).to.equal(button);
      expect(retainsKeyboardFocus).to.equal(true);
      expect(pending).to.equal('true');
      expect(screen.queryByRole('status')).to.be.null;
      await user.keyboard('{Enter}');
      await waitFor(() => expect(done.mock.calls).to.have.lengthOf(1));
      expect(request.mock.calls).to.have.lengthOf(2);
      expect(request.mock.calls[0]).to.deep.equal(request.mock.calls[1]);
    } finally {
      localStorage.removeItem('rw_lang');
    }
  });
}
