import React from 'react';
import {afterEach, it} from "node:test";
import {expect} from "chai";
import {fn} from "@vitest/spy";
import {cleanup,fireEvent,render,screen,waitFor} from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import {LangProvider} from './i18n';
import {SurveyCard,Surveys} from './surveys';
afterEach(cleanup);
const row={id:1,title:'Опрос',description:'',phase:'open',ends_at:'2030-01-01T00:00:00Z',response_count:0,max_responses:10,reward_amount:'5',currency:'RUB',questions:[{text:'Выберите',kind:'single',options:['Первый','Второй']},{text:'Комментарий',kind:'text',options:[]}],submitted:false,statistics:null};
it('requires all answers and sends a single canonical payload',async()=>{
 const request=fn(async(_path:string,_opts?:RequestInit)=>({...row,submitted:true})),done=fn(async()=>{});
 render(<SurveyCard row={row} request={request} onDone={done}/>);
 fireEvent.click(screen.getByLabelText('Первый'));
 fireEvent.change(screen.getByRole('textbox',{name:'2. Комментарий Ваш ответ'}),{target:{value:'Мой ответ'}});
 const submit=screen.getByRole('button',{name:'Отправить ответы'});
 fireEvent.click(submit);fireEvent.click(submit);
 await waitFor(()=>expect(done.mock.calls).to.have.lengthOf(1));expect(request.mock.calls).to.have.lengthOf(1);
 expect(JSON.parse(String(request.mock.calls[0][1]?.body))).to.deep.equal({answers:[{choices:[0],text:''},{choices:[],text:'Мой ответ'}]});
});
it('preserves answers when the response is lost',async()=>{
 const request=fn(async()=>{throw Error('Повторите отправку')}),done=fn(async()=>{});
 render(<SurveyCard row={row} request={request} onDone={done}/>);fireEvent.click(screen.getByLabelText('Второй'));
 fireEvent.change(screen.getByRole('textbox',{name:'2. Комментарий Ваш ответ'}),{target:{value:'Сохранить'}});fireEvent.click(screen.getByRole('button',{name:'Отправить ответы'}));
 await waitFor(()=>expect(screen.getByRole('alert').textContent).to.equal('Повторите отправку'));
 expect((screen.getByRole('textbox',{name:'2. Комментарий Ваш ответ'}) as HTMLInputElement).value).to.equal('Сохранить');
 expect(screen.queryByLabelText('Результаты опроса')).to.be.null;
});
it('loads the next page without replacing existing surveys',async()=>{
 const request=fn(async(path:string)=>path.endsWith('after=0')?{items:[row],next_after:1}:{items:[{...row,id:2,title:'Другой опрос'}],next_after:null});
 render(<Surveys request={request} reload={async()=>{}}/>);
 fireEvent.click(await screen.findByRole('button',{name:'Показать ещё'}));await screen.findByText('Другой опрос');expect(screen.getByText('Опрос')).to.be.ok;
});

it('retries the first page after a failed request without announcing an empty list', async () => {
  let attempts = 0;
  const request = fn(async () => {
    if (++attempts === 1) throw Error('Нет связи');
    return {items: [row], next_after: null};
  });
  render(<Surveys request={request} reload={async () => {}}/>);
  await screen.findByRole('alert');
  expect(screen.queryByText('Опубликованных опросов пока нет.')).to.be.null;
  fireEvent.click(screen.getByRole('button', {name: 'Повторить загрузку'}));
  await screen.findByRole('heading', {name: 'Опрос'});
  expect(request.mock.calls).to.have.lengthOf(2);
  expect(screen.queryByRole('alert')).to.be.null;
});

it('retries the failed cursor and preserves the first page', async () => {
  const paths: string[] = [];
  const request = async (path: string) => {
    paths.push(path);
    if (paths.length === 2) throw Error('Нет связи');
    return path.endsWith('after=0') ? {items: [row], next_after: 7} :
      {items: [{...row, id: 8, title: 'Второй опрос'}], next_after: null};
  };
  render(<Surveys request={request} reload={async () => {}}/>);
  fireEvent.click(await screen.findByRole('button', {name: 'Показать ещё'}));
  await screen.findByRole('alert');
  expect(screen.getByRole('heading', {name: 'Опрос'})).to.be.ok;
  fireEvent.click(screen.getByRole('button', {name: 'Повторить загрузку'}));
  await screen.findByRole('heading', {name: 'Второй опрос'});
  expect(screen.getAllByRole('heading', {name: 'Опрос'})).to.have.lengthOf(1);
  expect(paths).to.deep.equal(['/api/me/surveys?after=0', '/api/me/surveys?after=7', '/api/me/surveys?after=7']);
});

for (const [lang, more, retry] of [
  ['ru', 'Показать ещё', 'Повторить загрузку'],
  ['en', 'Show more', 'Retry'],
  ['uk', 'Показати ще', 'Повторити завантаження'],
]) {
  it('keeps focus on retry and moves it to the first newly loaded survey in ' + lang, async () => {
    localStorage.setItem('rw_lang', lang);
    try {
      let failPage!: (error: Error) => void;
      const failedPage = new Promise((_, reject) => { failPage = reject; });
      const request = fn().mockResolvedValueOnce({items: [row], next_after: 7})
        .mockReturnValueOnce(failedPage)
        .mockResolvedValueOnce({items: [{...row, id: 8, title: 'Второй опрос'}], next_after: null});
      render(<LangProvider><Surveys request={request} reload={async () => {}}/></LangProvider>);
      const user = userEvent.setup();
      const page = await screen.findByRole('button', {name: more});
      page.focus();
      await user.keyboard('{Enter}{Enter}');
      expect(request.mock.calls).to.have.lengthOf(2);
      failPage(new Error('Нет связи'));
      const retryButton = await screen.findByRole('button', {name: retry});
      expect(document.activeElement).to.equal(retryButton);
      await user.keyboard('{Enter}');
      const heading = await screen.findByRole('heading', {name: 'Второй опрос'});
      expect(document.activeElement).to.equal(heading);
      await user.tab();
      expect(document.activeElement).to.equal(screen.getAllByRole('radio', {name: 'Первый'})[1]);
    } finally {
      localStorage.removeItem('rw_lang');
    }
  });
}

it('leaves focus with the customer when they move it during pagination', async () => {
  let finishPage!: (data: unknown) => void;
  const page = new Promise(resolve => { finishPage = resolve; });
  const request = fn().mockResolvedValueOnce({items: [row], next_after: 7}).mockReturnValueOnce(page);
  render(<Surveys request={request} reload={async () => {}}/>);
  const pager = await screen.findByRole('button', {name: 'Показать ещё'});
  pager.focus();
  await userEvent.setup().keyboard('{Enter}');
  const field = screen.getByRole('textbox');
  field.focus();
  finishPage({items: [{...row, id: 8, title: 'Второй опрос'}], next_after: null});
  await screen.findByRole('heading', {name: 'Второй опрос'});
  expect(document.activeElement).to.equal(field);
});

for (const [locale, title, answer, submit, reward] of [
  ['en', 'Surveys', 'Your answer', 'Submit answers', 'Reward: 5 RUB in store credit.'],
  ['uk', 'Опитування', 'Ваша відповідь', 'Надіслати відповіді', 'Винагорода: 5 RUB на баланс магазину.'],
]) {
  it('localizes survey controls after an asynchronous load in ' + locale, async () => {
    localStorage.setItem('rw_lang', locale);
    try {
      const request = async () => ({items: [row], next_after: null});
      render(<LangProvider><Surveys request={request} reload={async () => {}}/></LangProvider>);
      expect(await screen.findByRole('button', {name: submit})).to.be.ok;
      expect(screen.getByRole('heading', {name: title})).to.be.ok;
      expect(screen.getByRole('textbox', {name: '2. Комментарий ' + answer})).to.be.ok;
      expect(screen.getByText(reward)).to.be.ok;
    } finally {
      localStorage.removeItem('rw_lang');
    }
  });
}

it('shows the accepted reward and private text-response summary in Ukrainian', () => {
  localStorage.setItem('rw_lang', 'uk');
  try {
    const submitted = {...row, submitted: true, my_reward: '5', statistics: {'1': {answered: 2}}};
    render(<LangProvider><SurveyCard row={submitted} request={async () => ({})} onDone={async () => {}}/></LangProvider>);
    expect(screen.getByRole('status').textContent).to.equal('Відповідь прийнято. Нараховано 5 RUB.');
    expect(screen.getByRole('region', {name: 'Результати опитування'})).to.be.ok;
    expect(screen.getByText('Текстових відповідей: 2. Їх може прочитати лише оператор.')).to.be.ok;
    expect(screen.queryByRole('button', {name: 'Надіслати відповіді'})).to.be.null;
  } finally {
    localStorage.removeItem('rw_lang');
  }
});

it('focuses the first unanswered question and associates its validation message', async () => {
  const request = fn(async () => ({...row, submitted:true}));
  const questions = [...row.questions, {kind:'multiple', text:'Укажите варианты', options:['Да','Нет']}];
  render(<SurveyCard row={{...row, questions}} request={request} onDone={async () => {}}/>);
  const submit = screen.getByRole('button', {name:'Отправить ответы'});
  const radio = screen.getByRole('radio', {name:'Первый'});
  const text = screen.getByRole('textbox');
  const checkbox = screen.getByRole('checkbox', {name:'Да'});
  for (const control of [radio, text, checkbox]) {
    submit.focus();
    fireEvent.click(submit);
    expect(document.activeElement).to.equal(control);
    const alert = screen.getByRole('alert');
    expect(control.closest('fieldset')?.getAttribute('aria-describedby')).to.equal(alert.id);
    expect(control.closest('fieldset')?.getAttribute('aria-invalid')).to.equal('true');
    expect(request.mock.calls).to.have.lengthOf(0);
    if (control === text) {
      fireEvent.change(text, {target:{value:'   '}});
      expect(screen.getByRole('alert')).to.be.ok;
      fireEvent.change(text, {target:{value:'Готово'}});
    } else {
      fireEvent.click(control);
    }
    expect(screen.queryByRole('alert')).to.be.null;
  }
  fireEvent.click(submit);
  await waitFor(() => expect(request.mock.calls).to.have.lengthOf(1));
});

for (const leaveForm of [false, true]) {
  it('displays the saved answers and respects focus after submission: leaveForm=' + leaveForm, async () => {
    let finish!: (value: unknown) => void;
    const pending = new Promise(resolve => {finish = resolve;});
    const request = async (path:string) => path.endsWith('/submit') ? pending : {items:[row], next_after:1};
    render(<Surveys request={request} reload={async()=>{}}/>);
    fireEvent.click(await screen.findByLabelText('Первый'));
    const field = screen.getByRole('textbox') as HTMLInputElement;
    fireEvent.change(field, {target:{value:'   Ответ   '}});
    const submit = screen.getByRole('button', {name:'Отправить ответы'});
    const next = screen.getByRole('button', {name:'Показать ещё'});
    submit.focus();
    fireEvent.click(submit);
    if (leaveForm) next.focus();
    finish({...row, submitted:true, my_answers:[{choices:[0],text:''},{choices:[],text:'Ответ'}], my_reward:'5.00'});
    const result = await screen.findByText('Ответ принят. Начислено 5.00 RUB.');
    expect(field.value).to.equal('Ответ');
    expect(document.activeElement === (leaveForm ? next : result)).to.equal(true);
  });
}

it('recovers the original answers when a changed retry conflicts with an accepted response', async () => {
  const saved = {...row, submitted:true, my_reward:'5.00',
    my_answers:[{choices:[0],text:''},{choices:[],text:'Первый ответ'}]};
  const conflict = Object.assign(new Error('Вы уже ответили на этот опрос'), {status:409});
  const request = fn().mockResolvedValueOnce({items:[row],next_after:null})
    .mockRejectedValueOnce(conflict).mockResolvedValueOnce(saved);
  render(<Surveys request={request} reload={async()=>{}}/>);
  fireEvent.click(await screen.findByLabelText('Второй'));
  const field = screen.getByRole('textbox') as HTMLInputElement;
  fireEvent.change(field, {target:{value:'Повторный ответ'}});
  fireEvent.click(screen.getByRole('button', {name:'Отправить ответы'}));
  await screen.findByText('Ответ принят. Начислено 5.00 RUB.');
  expect(field.value).to.equal('Первый ответ');
  expect((screen.getByLabelText('Первый') as HTMLInputElement).checked).to.equal(true);
  expect(request.mock.calls.map(call=>[call[0],call[1]?.method||'GET'])).to.deep.equal([
    ['/api/me/surveys?after=0','GET'],['/api/me/surveys/1/submit','POST'],['/api/me/surveys/1','GET']
  ]);
});

for (const [lang, submitLabel, errorLabel] of [
  ['en', 'Submit answers', 'You have already answered this survey.'],
  ['uk', 'Надіслати відповіді', 'Ви вже відповіли на це опитування.'],
]) {
  it('preserves the draft when the conflict cannot be reconciled in ' + lang, async () => {
    localStorage.setItem('rw_lang', lang);
    try {
      const conflict = Object.assign(new Error('Вы уже ответили на этот опрос'), {status:409});
      const request = fn().mockRejectedValueOnce(conflict);
      if (lang==='en') request.mockRejectedValueOnce(new Error('Нет связи'));
      else request.mockResolvedValueOnce({...row, submitted:false});
      render(<LangProvider><SurveyCard row={row} request={request} onDone={fn()}/></LangProvider>);
      fireEvent.click(screen.getByLabelText('Первый'));
      const field = screen.getByRole('textbox') as HTMLInputElement;
      fireEvent.change(field, {target:{value:'Черновик'}});
      fireEvent.click(screen.getByRole('button', {name:submitLabel}));
      expect((await screen.findByRole('alert')).textContent).to.equal(errorLabel);
      expect(request.mock.calls).to.have.lengthOf(2);
      expect(field.value).to.equal('Черновик');
      expect(screen.queryByRole('status')).to.be.null;
    } finally {
      localStorage.removeItem('rw_lang');
    }
  });
}

for (const [locale, submitLabel, pendingLabel, errorLabel, submitFromInput] of [
  ['ru', 'Отправить ответы', 'Отправка…', 'Сначала подтвердите email', false],
  ['en', 'Submit answers', 'Submitting…', 'Verify your email before entering.', true],
  ['uk', 'Надіслати відповіді', 'Надсилання…', 'Підтвердьте електронну адресу, щоб взяти участь.', false],
] as const) {
  it('keeps survey keyboard retry and draft available in ' + locale, async () => {
    localStorage.setItem('rw_lang', locale);
    try {
      let rejectFirst!: (error: Error) => void;
      const first = new Promise((_, reject) => { rejectFirst = reject; });
      const second = {...row, submitted:true};
      const request = fn().mockReturnValueOnce(first).mockResolvedValueOnce(second);
      const done = fn(async () => {});
      const user = userEvent.setup();
      render(<LangProvider><SurveyCard row={row} request={request} onDone={done}/></LangProvider>);
      await user.click(screen.getByRole('radio', {name:'Первый'}));
      const input = screen.getByRole('textbox') as HTMLInputElement;
      await user.type(input, 'Draft');
      const submit = screen.getByRole('button', {name:submitLabel});
      if (!submitFromInput) submit.focus();
      await user.keyboard('{Enter}');
      expect(document.activeElement).to.equal(submit);
      expect(screen.getByRole('button', {name:pendingLabel})).to.equal(submit);
      expect(submit.getAttribute('aria-disabled')).to.equal('true');
      await user.keyboard('{Enter} ');
      expect(request.mock.calls).to.have.lengthOf(1);
      rejectFirst(new Error('Сначала подтвердите email'));
      expect((await screen.findByRole('alert')).textContent).to.equal(errorLabel);
      expect(document.activeElement).to.equal(submit);
      expect(input.value).to.equal('Draft');
      await user.keyboard('{Enter}');
      await waitFor(() => expect(done.mock.calls).to.have.lengthOf(1));
      expect(request.mock.calls).to.have.lengthOf(2);
      expect(request.mock.calls[0][1].body).to.equal(request.mock.calls[1][1].body);
    } finally {
      localStorage.removeItem('rw_lang');
    }
  });
}
