import {waitFor} from "@testing-library/react";
import {it} from "node:test";
import {expect} from "chai";
import {fn} from "@vitest/spy";
import {watchAccount} from './account-sync';
const answer=(status:number,body?:object)=>({status,json:async()=>body} as unknown as Response);
it('reloads only when the version changes and keeps long-polling with since',async()=>{
 const calls:string[]=[];const replies=[answer(200,{version:'a'}),answer(304),answer(200,{version:'b'})];
 const fetcher=fn(async(url:string)=>{calls.push(url);const r=replies.shift();if(!r)return new Promise<Response>(()=>{});return r});
 const changed=fn();const stop=watchAccount('',changed,fetcher);
 await waitFor(()=>expect(changed.mock.calls).to.have.lengthOf(1));stop();
 expect(calls[0]).to.equal('/api/me/sync');expect(calls[1]).to.equal('/api/me/sync?since=a&wait=25');expect(calls[2]).to.equal('/api/me/sync?since=a&wait=25');
});

it('ignores a version change decoded after logout', async () => {
  let finish: (value: object) => void;
  let reading: () => void;
  const started = new Promise<void>(resolve => { reading = resolve; });
  const pending = new Promise<object>(resolve => { finish = resolve; });
  const changed = fn();
  const calls: string[] = [];
  const stop = watchAccount('', changed, async url => {
    calls.push(url);
    if (calls.length === 1) return answer(200, {version: 'before'});
    return {status: 200, json: () => { reading(); return pending; }} as Response;
  });
  await started;
  stop();
  finish({version: 'after'});
  await new Promise(resolve => setImmediate(resolve));
  expect(changed.mock.calls).to.have.lengthOf(0);
  expect(calls).to.have.lengthOf(2);
});

it('cancels the request deadline immediately even if the transport ignores abort', async t => {
  const clear = t.mock.method(globalThis, 'clearTimeout');
  const signals: AbortSignal[] = [];
  const stop = watchAccount('', fn(), async (_url, init) => {
    signals.push(init.signal);
    return new Promise<Response>(() => {});
  });
  stop();
  stop();
  expect(signals[0].aborted).to.equal(true);
  expect(clear.mock.callCount()).to.equal(1);
});

it('stops a pending retry without another request', async t => {
  const timers = t.mock.method(globalThis, 'setTimeout');
  const clear = t.mock.method(globalThis, 'clearTimeout');
  const fetcher = fn(async () => answer(503));
  const stop = watchAccount('', fn(), fetcher);
  await new Promise(resolve => setImmediate(resolve));
  const retry = timers.mock.calls.find(call => call.arguments[1] === 4000);
  expect(retry).to.exist;
  stop();
  await new Promise(resolve => setImmediate(resolve));
  expect(clear.mock.calls.some(call => call.arguments[0] === retry.result)).to.equal(true);
  expect(fetcher.mock.calls).to.have.lengthOf(1);
});
