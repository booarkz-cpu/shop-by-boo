'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const test = require('node:test');
const {plan, ecosystemOf, isSecurity, inspectOpenPulls} = require('../scripts/dependabot-queue.cjs');

const monday = '2026-11-23T09:00:00Z';
function pull(number, ecosystem, createdAt, extra = {}) {
  const slug = ecosystem === 'github-actions' ? 'github_actions' : ecosystem;
  return {
    number,
    title: extra.title || `bump ${ecosystem}`,
    body: extra.body || '',
    created_at: createdAt,
    user: {login: 'dependabot[bot]'},
    labels: extra.labels || [{name: 'dependencies'}],
    state: 'open',
    base: {ref: 'main', sha: 'b'.repeat(40), repo: {full_name: 'shop/queue'}},
    merge_commit_sha: 'c'.repeat(40),
    mergeable: true,
    head: {ref: `dependabot/${slug}/dir/${ecosystem}-${number}`, sha: `${number}`.padStart(40, 'a'), repo: {full_name: 'shop/queue'}},
  };
}

function ciFor(pull, runAttempt = 1, extra = {}) {
  return {
    id: 301, run_number: 19, run_attempt: runAttempt, path: '.github/workflows/ci.yml', event: 'pull_request',
    status: 'completed', conclusion: 'failure', head_sha: pull.head.sha, head_branch: pull.head.ref,
    head_repository: pull.head.repo, pull_requests: [{number: pull.number}], ...extra,
  };
}

const batch = [
  pull(1, 'pip', '2026-11-23T08:01:00Z'),
  pull(2, 'npm', '2026-11-23T08:02:00Z'),
  pull(3, 'gradle', '2026-11-23T08:03:00Z'),
  pull(4, 'docker', '2026-11-23T08:04:00Z'),
  pull(5, 'docker-compose', '2026-11-23T08:05:00Z'),
  pull(6, 'github-actions', '2026-11-23T08:06:00Z'),
  pull(7, 'pip', '2026-11-23T08:00:00Z', {title: 'Security update', labels: [{name: 'security'}], body: 'GHSA-abcd-1234-efgh'}),
];

const first = plan({openPulls: batch, state: {schema: 1, active: null, deferred: [], history: []}, checksByNumber: {}, now: monday});
assert.equal(first.state.active.number, 7);
assert.equal(first.state.active.security, true);
assert.deepEqual(first.actions.filter((action) => action.type === 'close').map((action) => action.number).sort((a, b) => a - b), [1, 2, 3, 4, 5, 6]);
assert.equal(first.state.deferred.length, 6);
for (const ecosystem of ['pip', 'npm', 'gradle', 'docker', 'docker-compose', 'github_actions']) {
  assert.ok(first.state.deferred.some((item) => item.ecosystem === ecosystem), ecosystem);
}
assert.equal(new Set([...first.state.deferred.map((item) => item.number), first.state.active.number]).size, 7);

const promoted = plan({
  openPulls: [],
  state: first.state,
  checksByNumber: {},
  mergedNumbers: [7],
  now: '2026-11-23T12:00:00Z',
});
assert.equal(promoted.actions.find((action) => action.type === 'reopen').number, 1);
assert.equal(promoted.state.deferred.length, 5);

const failed = plan({
  openPulls: [batch[6]],
  state: {...first.state, active: {...first.state.active, attempts: 2}},
  checksByNumber: {7: [{name: 'CI', status: 'completed', conclusion: 'failure'}]},
  ciRuns: [ciFor(batch[6], 3)],
  now: '2026-11-23T13:00:00Z',
});
assert.ok(failed.actions.some((action) => action.type === 'close' && action.number === 7));
assert.equal(failed.actions.find((action) => action.type === 'reopen').number, 1);
assert.ok(failed.state.deferred.some((item) => item.number === 7 && item.status === 'failed'));

const conflict = plan({
  openPulls: [{...batch[6], mergeable: false}],
  state: {...first.state, active: {...first.state.active, conflicts: 1}},
  checksByNumber: {},
  now: '2026-11-23T14:00:00Z',
});
assert.ok(conflict.actions.some((action) => action.type === 'close' && action.number === 7));
assert.equal(conflict.state.deferred.find((item) => item.number === 7).status, 'conflict');

const human = pull(50, 'pip', monday);
human.user = {login: 'booarkz-cpu'};
human.head.ref = 'cursor/feature';
const held = plan({openPulls: [human, batch[0], batch[1]], state: {schema: 1, active: null, deferred: [], history: []}, checksByNumber: {}, now: monday});
assert.equal(held.state.active, null);
assert.deepEqual(held.actions.filter((action) => action.type === 'close').map((action) => action.number).sort(), [1, 2]);
assert.equal(held.actions.some((action) => action.type === 'close' && action.number === 50), false);

const recovered = plan({
  openPulls: [],
  state: {schema: 1, active: {number: 445, security: false, createdAt: '2026-11-23T18:33:29Z', ecosystem: 'gradle', ref: 'dependabot/gradle/x', sha: 'b'.repeat(40), title: 'agp', status: 'active', attempts: 0, conflicts: 0}, deferred: [], history: []},
  checksByNumber: {},
  now: '2026-11-23T21:14:32Z',
});
assert.equal(recovered.actions.find((action) => action.type === 'reopen').number, 445);

const afterMerge = plan({
  openPulls: [],
  state: {schema: 1, active: {number: 444, security: false, createdAt: '2026-11-23T18:31:52Z', ecosystem: 'gradle', status: 'active', attempts: 0, conflicts: 0, ref: 'dependabot/gradle/y', sha: 'c'.repeat(40), title: 'agp'}, deferred: [{number: 445, security: false, createdAt: '2026-11-23T18:33:29Z', ecosystem: 'gradle', status: 'waiting', attempts: 0, conflicts: 0, ref: 'dependabot/gradle/x', sha: 'b'.repeat(40), title: 'agp'}], history: []},
  checksByNumber: {},
  mergedNumbers: [444],
  now: '2026-11-23T21:14:00Z',
});
assert.equal(afterMerge.actions.find((action) => action.type === 'reopen').number, 445);
assert.equal(afterMerge.state.deferred.some((item) => item.number === 444), false);

assert.equal(ecosystemOf('dependabot/github_actions/actions/checkout-1'), 'github_actions');
assert.equal(isSecurity({title: 'x', body: 'CVE-2026-1', labels: []}), true);

const lint = fs.readFileSync(path.join(__dirname, '../.github/workflows/ci.yml'), 'utf8');
assert.match(lint, /At most one active pull request/);
assert.match(lint, /open\.length > 1/);
const workflow = fs.readFileSync(path.join(__dirname, '../.github/workflows/dependabot-queue.yml'), 'utf8');
assert.match(workflow, /group: dependabot-queue/);
assert.match(workflow, /cancel-in-progress: false/);
assert.doesNotMatch(workflow, /--admin/);

console.log('dependabot queue: ok');

const reconciled = plan({
  openPulls: [human],
  state: first.state,
  mergedNumbers: [1, 2],
  now: monday,
});
assert.equal(reconciled.state.active, null);
assert.deepEqual(reconciled.state.deferred.map(item => item.number).sort((a,b) => a-b), [3,4,5,6,7]);
assert.equal(reconciled.state.deferred.find(item => item.number === 7).status, 'waiting');
assert.ok(reconciled.state.history.some(item => item.action === 'keep' && item.number === 7));
assert.deepEqual(reconciled.actions, []);
const repeated = plan({openPulls: [human], state: reconciled.state, mergedNumbers: [1,2], now: monday});
assert.deepEqual(repeated.state, reconciled.state);
assert.deepEqual(repeated.actions, []);

 // Retry history survives pending observations and deferral, but not a new SHA.
const candidate = batch[0];
const observe = (state, checks = [], openPulls = [candidate], ciRuns = []) => plan({
  state, openPulls, checksByNumber: {1: checks}, ciRuns, now: monday,
});
const badChecks = [{status: 'completed', conclusion: 'failure'}];
const pendingChecks = [{status: 'in_progress'}];
const retry1 = observe(null, badChecks, [candidate], [ciFor(candidate)]);
assert.equal(retry1.state.active.attempts, 0);
assert.equal(retry1.state.active.retry.phase, 'requested');
assert.deepEqual(observe(retry1.state, badChecks, [candidate], [ciFor(candidate)]).actions, []);
const pending = observe(retry1.state, pendingChecks, [candidate], [ciFor(candidate, 2, {status: 'in_progress', conclusion: null})]);
assert.equal(pending.state.active.attempts, 1);
const retry2 = observe(pending.state, badChecks, [candidate], [ciFor(candidate, 2)]);
assert.equal(retry2.state.active.attempts, 1);
const exhausted = observe(retry2.state, badChecks, [candidate], [ciFor(candidate, 3)]);
assert.equal(exhausted.state.deferred.find(item => item.number === 1).status, 'failed');
assert.equal(exhausted.state.deferred[0].attempts, 2);
const dirtyCandidate = {...candidate, mergeable: false};
const rebased = observe(null, [], [dirtyCandidate]);
assert.equal(rebased.state.active.conflicts, 1);
const deferredConflict = observe(rebased.state, [], [human, dirtyCandidate]);
assert.equal(deferredConflict.state.deferred[0].conflicts, 1);
const reopenedConflict = observe(deferredConflict.state, [], []);
assert.equal(reopenedConflict.state.active.conflicts, 1);
const exhaustedConflict = observe(reopenedConflict.state, [], [dirtyCandidate]);
assert.equal(exhaustedConflict.state.deferred[0].status, 'conflict');
const changed = {...candidate, head: {...candidate.head, sha: 'f'.repeat(40)}};
const freshRetry = observe(retry2.state, badChecks, [changed], [ciFor(changed, 1, {id: 366, run_number: 58})]);
assert.equal(freshRetry.state.active.attempts, 0);
assert.equal(freshRetry.state.active.retry.runId, 366);
assert.equal(freshRetry.state.active.sha, changed.head.sha);
const freshConflict = observe(rebased.state, [], [{...changed, mergeable: false}]);
assert.equal(freshConflict.state.active.conflicts, 1);

 // Deferral actions must use normalized security and creation-time priority.
const priorityBatch = [
  pull(10, 'npm', '2026-11-23T08:04:00Z'),
  pull(20, 'pip', '2026-11-23T08:01:00Z'),
  pull(30, 'gradle', '2026-11-23T08:05:00Z', {body: 'GHSA-test-1234-5678'}),
  pull(40, 'docker', '2026-11-23T08:02:00Z', {labels: [{name: 'security'}]}),
  pull(21, 'npm', '2026-11-23T08:01:00Z'),
];
for (const order of [priorityBatch, [...priorityBatch].reverse()]) {
  const result = plan({openPulls: [human, ...order], state: null, now: monday});
  assert.equal(result.state.active, null);
  assert.deepEqual(result.actions.map(action => [action.type, action.number]),
    [40, 30, 20, 21, 10].map(number => ['close', number]));
  assert.deepEqual(result.state.deferred.map(item => item.number), [40, 30, 20, 21, 10]);
}

const repo = {owner: 'shop', repo: 'queue'};
function pullApi(listed, responses) {
  const delays = [];
  const list = () => {};
  let reads = 0;
  const github = {
    paginate: async (method, args) => {
      assert.equal(method, list);
      assert.deepEqual(args, {...repo, state: 'open', per_page: 100});
      return listed;
    },
    rest: {pulls: {list, get: async args => {
      assert.deepEqual(args, {...repo, pull_number: listed[0].number});
      const value = responses[reads++];
      if (value instanceof Error) throw value;
      assert.ok(value, 'unexpected additional PR read');
      return {data: value};
    }}},
  };
  return {github, inspect: () => inspectOpenPulls(github, repo, async ms => delays.push(ms)), delays, reads: () => reads};
}

test('a conflict from the PR detail triggers a rebase after GitHub finishes computing it', async () => {
  const listed = {...candidate, mergeable: undefined, mergeable_state: 'clean'};
  const api = pullApi([listed], [{...candidate, mergeable: null}, {...candidate, mergeable: false, mergeable_state: 'dirty'}]);
  const openPulls = await api.inspect();
  const result = plan({openPulls, now: monday});
  assert.deepEqual(result.actions.map(action => action.comment), ['@dependabot rebase']);
  assert.equal(result.state.active.conflicts, 1);
  assert.deepEqual(api.delays, [1000]);
});

test('unknown mergeability has a bounded read budget and a later intake can recover', async () => {
  const unknown = {...candidate, mergeable: null, mergeable_state: 'unknown'};
  const api = pullApi([candidate], [unknown, unknown, unknown, candidate]);
  await assert.rejects(api.inspect(), /after 3 reads/);
  assert.deepEqual(api.delays, [1000, 2000]);
  const result = plan({openPulls: await api.inspect(), now: monday});
  assert.deepEqual(result.actions, []);
  assert.equal(result.state.active.conflicts, 0);
  assert.equal(api.reads(), 4);
});

test('changed head, base, PR state or an API error aborts before planning', async () => {
  for (const detail of [
    {...candidate, head: {...candidate.head, sha: 'f'.repeat(40)}},
    {...candidate, base: {...candidate.base, sha: 'c'.repeat(40)}},
    {...candidate, base: {...candidate.base, ref: 'another-branch'}},
    {...candidate, state: 'closed'},
    new Error('unavailable'),
  ]) {
    const api = pullApi([candidate], [detail]);
    await assert.rejects(api.inspect(), /changed during|unavailable/);
    assert.equal(api.reads(), 1);
  }
});

test('an uncomputed PR cannot stall independent intake or spend a retry on a list snapshot', async () => {
  for (const listed of [[human, candidate], [candidate, batch[1]]]) {
    const api = pullApi(listed.map(p => ({...p, mergeable: null})), []);
    const result = plan({openPulls: await api.inspect(), checksByNumber: {1: badChecks}, now: monday});
    assert.equal(api.reads(), 0);
    assert.deepEqual(result.actions.map(a => a.type), ['close']);
    assert.equal(result.state.deferred.length, 1);
  }
});

// Exercise the same github-script entry point as Actions, including the two
// durable ref updates surrounding the POST. Only GitHub and time are replaced.
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
const lintScript = lint.split('      - name: At most one active pull request\n')[1]
  .split('          script: |\n')[1].split('\n      - ')[0];
const checkOpenPulls = new AsyncFunction('github', 'context', 'core', 'setTimeout', lintScript);

async function observeLint(...snapshots) {
  const errors = [];
  let reads = 0, waited = 0;
  const repo = {owner: 'owner', repo: 'shop'};
  const list = () => {};
  const github = {rest: {pulls: {list}}, async paginate(method, args) {
    assert.equal(method, list);
    assert.deepEqual(args, {...repo, state: 'open', per_page: 100});
    const current = snapshots[Math.min(reads++, snapshots.length - 1)];
    if (current instanceof Error) throw current;
    return current;
  }};
  await checkOpenPulls(github, {repo}, {info() {}, setFailed(message) { errors.push(message); }}, (resume, ms) => {
    assert.ok(ms > 0);
    waited += ms;
    resume();
  });
  return {reads, waited, errors};
}

test('the PR count is checked again after Dependabot serializes a batch', async () => {
  for (const winner of [human, batch[6]]) {
    const result = await observeLint([winner, ...batch.slice(0, 5)], [winner, batch[0]], [winner]);
    assert.deepEqual(result.errors, []);
    assert.equal(result.reads, 3);
    assert.ok(result.waited > 0);
  }
  assert.deepEqual(await observeLint([human]), {reads: 1, waited: 0, errors: []});
  assert.deepEqual(await observeLint([]), {reads: 1, waited: 0, errors: []});
});

test('the PR count includes drafts and rejects two non-queued PRs immediately', async () => {
  // Neither a bot-like branch nor a bot login alone qualifies for intake.
  for (const other of [
    {...batch[0], draft: true, user: human.user},
    {...batch[0], draft: true, head: {ref: 'feature/ordinary'}},
  ]) {
    const result = await observeLint([human, other, batch[1]]);
    assert.equal(result.reads, 1);
    assert.equal(result.waited, 0);
    assert.match(result.errors[0], /#50, #1, #2/);
  }
});

test('unresolved overlap, a newly opened ordinary PR and an unreadable list fail the gate', async () => {
  const stalled = await observeLint([human, batch[0]]);
  assert.equal(stalled.waited, 5 * 60 * 1000);
  assert.match(stalled.errors[0], /#50, #1/);
  const second = {...human, number: 51, draft: true};
  const changed = await observeLint([human, batch[0]], [human, second]);
  assert.equal(changed.reads, 2);
  assert.match(changed.errors[0], /#50, #51/);
  await assert.rejects(observeLint([human, batch[0]], new Error('unavailable')), /unavailable/);
});

const workflowScript = workflow.split('          script: |\n')[1];
assert.ok(workflowScript);
const intake = new AsyncFunction('github', 'context', 'core', 'require', 'process', 'Date', workflowScript);

function queueApi(initialState) {
  let state = initialState || {schema: 1, active: null, deferred: [], history: []};
  let blob;
  const writes = [];
  const posts = [];
  const mock = {runs: [ciFor(candidate)], detail: candidate, checks: badChecks, now: monday,
    open: [candidate], closed: new Map(), reopenNumbers: [], comments: [], mainReads: [],
    mainSha: 'b'.repeat(40), mainState: {schema: 2, active: null, deferred: [], history: []}};
  function commitState() {
    if (mock.failSavePhase && blob.active?.retry?.phase === mock.failSavePhase) throw new Error('ref update failed');
    state = structuredClone(blob);
    writes.push(state);
    return {data: {}};
  }
  const github = {rest: {
    git: {
      getRef: async ({ref}) => {
        if (ref === 'heads/main') return {data: {object: {sha: mock.mainSha}}};
        if (mock.missingRuntime) throw Object.assign(new Error('missing runtime ref'), {status: 404});
        return {data: {object: {sha: 'parent'}}};
      },
      getCommit: async () => ({data: {tree: {sha: 'tree'}}}),
      getTree: async () => ({data: {tree: [{path: 'docs/dependabot-queue.json', sha: 'blob'}]}}),
      getBlob: async () => ({data: {content: Buffer.from(JSON.stringify(state)).toString('base64')}}),
      createBlob: async args => { blob = JSON.parse(args.content); return {data: {sha: 'blob'}}; },
      createTree: async () => ({data: {sha: 'tree'}}),
      createCommit: async () => ({data: {sha: 'commit'}}),
      updateRef: async () => commitState(),
      createRef: async () => commitState(),
    },
    repos: {
      getContent: async ({ref, path: requestedPath}) => {
        assert.equal(ref, mock.mainSha, 'read one immutable main snapshot');
        assert.equal(requestedPath, 'docs/dependabot-queue.json');
        mock.mainReads.push(ref);
        if (mock.mainReadError) throw mock.mainReadError;
        return {data: {content: Buffer.from(JSON.stringify(mock.mainState)).toString('base64')}};
      },
      compareCommitsWithBasehead: async ({basehead}) => {
        if (mock.compareError) throw mock.compareError;
        const [base, head] = basehead.split('...');
        assert.equal(head, mock.mainSha);
        return {data: {status: 'ahead', merge_base_commit: {sha: base}, ...mock.comparison}};
      },
    },
    pulls: {
      list: async () => ({data: mock.freshOpen || mock.open}),
      get: async ({pull_number}) => {
        if (mock.readAfterPatchError && mock.reopenNumbers.includes(pull_number)) throw mock.readAfterPatchError;
        return {data: mock.closed.get(pull_number) || (state.active?.retry && mock.dispatchDetail) || mock.detail};
      },
      update: async ({pull_number, state: to}) => {
        assert.equal(to, 'open');
        assert.equal(state.active.number, pull_number, 'save the candidate before requesting reopen');
        mock.reopenNumbers.push(pull_number);
        const pr = mock.closed.get(pull_number);
        if (mock.applyReopen !== false) {
          mock.closed.delete(pull_number);
          mock.open.push({...pr, state: 'open'});
          mock.detail = mock.open.at(-1);
        }
        if (mock.mergedDuringReopen) mock.closed.set(pull_number, {...pr, state: 'closed', merged: true});
        if (mock.changedDuringReopen) mock.closed.set(pull_number, {...pr, head: {...pr.head, sha: 'f'.repeat(40)}});
        if (mock.reopenError) throw mock.reopenError;
        return {data: mock.detail};
      },
    },
    issues: {createComment: async ({issue_number, body}) => { mock.comments.push({issue_number, body}); }},
    checks: {listForRef: () => {}},
    actions: {listWorkflowRuns: () => {}, reRunWorkflowFailedJobs: async args => {
      assert.deepEqual(args, {...repo, run_id: state.active.retry.runId});
      assert.equal(state.active.retry.phase, 'requested');
      posts.push(args.run_id);
      if (mock.postError) throw mock.postError;
      return {status: 201};
    }},
  }, paginate: async (method, args) => {
    if (method === github.rest.pulls.list) return mock.open;
    if (method === github.rest.checks.listForRef) return mock.checks;
    assert.equal(method, github.rest.actions.listWorkflowRuns);
    assert.deepEqual(args, {...repo, workflow_id: 'ci.yml', event: 'pull_request', branch: candidate.head.ref, head_sha: candidate.head.sha, per_page: 100});
    if (mock.readError) throw mock.readError;
    return state.active?.retry && mock.dispatchRuns || mock.runs;
  }};
  const workspace = path.resolve(__dirname, '..');
  const clock = class extends Date { constructor(...args) { super(...(args.length ? args : [mock.now])); } };
  return {mock, writes, posts, state: () => state, run: () =>
    intake(github, {repo}, {info() {}, warning() {}}, require, {env: {GITHUB_WORKSPACE: workspace}}, clock)};
}

test('POST acceptance waits for a later run attempt and survives repeated observations', async () => {
  const api = queueApi();
  await api.run();
  assert.deepEqual(api.writes.map(s => s.active.retry.phase), ['requested', 'accepted']);
  assert.equal(api.state().active.attempts, 0);
  api.mock.now = '2026-11-23T13:00:00Z';
  await api.run();
  assert.deepEqual(api.posts, [301]);
  api.mock.runs = [ciFor(candidate, 2, {status: 'queued', conclusion: null})];
  api.mock.checks = pendingChecks;
  await api.run();
  await api.run();
  assert.equal(api.state().active.attempts, 1);
  assert.equal(api.state().history.filter(h => h.action === 'retry-confirmed').length, 1);
});

test('a missing run, an unrelated failure or a superseding success cannot spend the budget', async () => {
  const api = queueApi();
  for (const runs of [
    [], [ciFor(candidate, 1, {path: '.github/workflows/other.yml'})],
    [ciFor(candidate, 1, {head_sha: 'f'.repeat(40)})], [ciFor(candidate, 1, {event: 'push'})],
    [ciFor(candidate, 1, {head_branch: 'main'})], [ciFor(candidate, 1, {head_repository: {full_name: 'other/queue'}})],
    [ciFor(candidate, 1, {pull_requests: [{number: 89}]})],
    [ciFor(candidate), ciFor(candidate, 1, {id: 302, run_number: 20, conclusion: 'success'})],
  ]) {
    api.mock.runs = runs;
    await api.run();
    assert.deepEqual(api.posts, []);
    assert.equal(api.state().active.attempts, 0);
    assert.equal(api.state().active.retry, undefined);
  }
  api.mock.readError = new Error('Actions offline');
  const before = api.writes.length;
  await assert.rejects(api.run(), /Actions offline/);
  assert.equal(api.writes.length, before);
});

test('crashes before dispatch and after POST recover from durable state', async () => {
  const api = queueApi();
  api.mock.failSavePhase = 'requested';
  await assert.rejects(api.run(), /ref update failed/);
  assert.deepEqual(api.posts, []);
  api.mock.failSavePhase = 'accepted';
  await assert.rejects(api.run(), /ref update failed/);
  assert.equal(api.state().active.retry.phase, 'requested');
  assert.equal(api.state().active.attempts, 0);
  delete api.mock.failSavePhase;
  await api.run();
  assert.deepEqual(api.posts, [301]);
  api.mock.runs = [ciFor(candidate, 2, {conclusion: 'success'})];
  await api.run();
  assert.equal(api.state().active.attempts, 1);
  assert.deepEqual(api.posts, [301]);
});

test('a refused POST keeps the request and revalidates it before a delayed replay', async () => {
  const api = queueApi();
  api.mock.postError = new Error('Actions refused rerun');
  await assert.rejects(api.run(), /refused rerun/);
  await api.run();
  assert.equal(api.state().active.attempts, 0);
  assert.deepEqual(api.posts, [301]);
  delete api.mock.postError;
  api.mock.now = '2026-11-23T09:11:00Z';
  await api.run();
  assert.deepEqual(api.posts, [301, 301]);
  assert.equal(api.state().active.retry.phase, 'accepted');
  assert.equal(api.state().active.attempts, 0);
});

test('a changed PR or newer run between saving and dispatch receives no rerun', async () => {
  const api = queueApi();
  api.mock.dispatchDetail = changed;
  await assert.rejects(api.run(), /changed before CI retry/);
  assert.equal(api.state().active.attempts, 0);
  assert.deepEqual(api.posts, []);
  const newer = queueApi();
  newer.mock.dispatchRuns = [ciFor(candidate, 1, {id: 302, run_number: 20, conclusion: 'success'}), ciFor(candidate)];
  await newer.run();
  assert.deepEqual(newer.posts, []);
  assert.equal(newer.state().active.retry.phase, 'requested');
  await newer.run();
  assert.equal(newer.state().active.retry, undefined);
  assert.equal(newer.state().active.attempts, 0);
});

test('a new run can replace a missing run without inheriting undocumented attempts', () => {
  const replacement = ciFor(candidate, 1, {id: 377, run_number: 20});
  const result = observe(retry1.state, badChecks, [candidate], [replacement]);
  assert.equal(result.state.active.retry.runId, 377);
  assert.equal(result.state.active.attempts, 0);
  assert.equal(result.state.history.filter(h => h.action === 'retry-superseded').length, 1);
  assert.deepEqual(result.actions.map(a => a.type), ['rerun']);
});

test('old observation counts are archived once; conflicts and deferred requests survive serialization', () => {
  const previous = {...first.state, schema: 1, active: {...first.state.active, attempts: 3, conflicts: 1}};
  const upgraded = plan({state: previous, openPulls: [batch[6]], now: monday});
  assert.equal(upgraded.state.active.attempts, 0);
  assert.equal(upgraded.state.active.conflicts, 1);
  assert.deepEqual(upgraded.state.history.at(-1), {at: monday, action: 'legacy-retry-count', number: 7, sha: batch[6].head.sha, attempts: 3});
  assert.deepEqual(plan({state: upgraded.state, openPulls: [batch[6]], now: monday}).state, upgraded.state);
  const deferred = observe(retry1.state, [], [human, candidate]);
  const reopened = observe(deferred.state, [], []);
  assert.deepEqual(reopened.state.active.retry, retry1.state.active.retry);
});


function closedQueue() {
  const waiting = [batch[6], batch[1]];
  const items = waiting.map(pr => ({...plan({openPulls: [pr], now: monday}).state.active, status: 'waiting'}));
  const api = queueApi({schema: 2, active: null, deferred: items, history: []});
  api.mock.open = [];
  for (const pr of waiting) api.mock.closed.set(pr.number, {...pr, state: 'closed', merged: false});
  return api;
}

test('a confirmed 422 stays in manual-transfer while another update proceeds, without daily reopen', async () => {
  const api = closedQueue();
  api.mock.applyReopen = false;
  api.mock.reopenError = Object.assign(new Error('validation failed'), {status: 422});
  await api.run();
  assert.deepEqual(api.mock.reopenNumbers, [7]);
  assert.deepEqual(api.mock.comments, []);
  assert.equal(api.state().active, null);
  const refused = api.state().deferred.find(row => row.number === 7);
  assert.equal(refused.security, true);
  assert.equal(refused.sha, batch[6].head.sha);
  assert.equal(refused.attempts, 0);
  assert.equal(refused.status, 'manual-transfer');
  assert.equal(refused.reopenAfter, undefined);

  api.mock.now = '2026-11-23T15:00:00Z';
  delete api.mock.reopenError;
  delete api.mock.applyReopen;
  await api.run();
  assert.deepEqual(api.mock.reopenNumbers, [7, 2]);
  assert.deepEqual(api.mock.comments.map(c => c.issue_number), [2]);
  api.mock.closed.set(2, {...api.mock.open.pop(), state: 'closed', merged: true});
  await api.run();
  assert.equal(api.state().active, null);
  api.mock.now = '2026-11-25T15:00:00Z';
  await api.run();
  assert.deepEqual(api.mock.reopenNumbers, [7, 2]);
  assert.deepEqual(api.mock.comments.map(c => c.issue_number), [2]);
  assert.deepEqual(api.state().deferred.map(row => [row.number, row.status]), [[7, 'manual-transfer']]);
  assert.equal(api.state().history.filter(row => row.action === 'reopen-refused').length, 1);
  assert.equal(api.state().history.find(row => row.action === 'reopen-refused').sha, batch[6].head.sha);
});

test('reopen reconciles a lost HTTP response and stops when the result is unknown', async () => {
  const accepted = closedQueue();
  accepted.mock.reopenError = new Error('lost response');
  await accepted.run();
  assert.deepEqual(accepted.mock.reopenNumbers, [7]);
  assert.deepEqual(accepted.mock.comments.map(c => c.issue_number), [7]);
  assert.equal(accepted.state().active.number, 7);

  const uncertain = closedQueue();
  uncertain.mock.applyReopen = false;
  uncertain.mock.reopenError = Object.assign(new Error('service unavailable'), {status: 503});
  await assert.rejects(uncertain.run(), /service unavailable/);
  assert.deepEqual(uncertain.mock.comments, []);
  assert.equal(uncertain.state().active.number, 7);
  assert.equal(uncertain.state().deferred.length, 1);
  delete uncertain.mock.applyReopen;
  delete uncertain.mock.reopenError;
  await uncertain.run();
  assert.deepEqual(uncertain.mock.reopenNumbers, [7, 7]);
  assert.equal(uncertain.mock.open.length, 1);
});

test('a newly opened human PR prevents the queued reopen after the queue state was saved', async () => {
  const api = closedQueue();
  api.mock.freshOpen = [human];
  await api.run();
  assert.deepEqual(api.mock.reopenNumbers, []);
  assert.deepEqual(api.mock.comments, []);
  api.mock.open = [human];
  await api.run();
  assert.deepEqual(api.state().deferred.map(row => row.number).sort(), [2, 7]);
});

test('a merged candidate is retired and an unreadable outcome keeps the saved intent', async () => {
  const merged = closedQueue();
  merged.mock.applyReopen = false;
  merged.mock.mergedDuringReopen = true;
  merged.mock.reopenError = Object.assign(new Error('already merged'), {status: 422});
  await merged.run();
  assert.deepEqual(merged.mock.comments, []);
  delete merged.mock.mergedDuringReopen;
  delete merged.mock.reopenError;
  delete merged.mock.applyReopen;
  await merged.run();
  assert.equal(merged.state().active.number, 2);
  assert.deepEqual(merged.state().deferred, []);

  const unreadable = closedQueue();
  unreadable.mock.applyReopen = false;
  unreadable.mock.reopenError = Object.assign(new Error('validation failed'), {status: 422});
  unreadable.mock.readAfterPatchError = new Error('cannot read disposition');
  await assert.rejects(unreadable.run(), /cannot read disposition/);
  assert.equal(unreadable.state().active.number, 7);
  assert.deepEqual(unreadable.mock.comments, []);
  assert.equal(unreadable.state().deferred[0].number, 2);
});

function reconciliationApi() {
  const source = candidate;
  const sourceRecord = {...plan({openPulls: [source], now: monday}).state.active, status: 'waiting'};
  const retained = {...plan({openPulls: [batch[1]], now: monday}).state.active, status: 'failed',
    attempts: 2, conflicts: 1, retry: {runId: 599, phase: 'confirmed'}, extra: 'preserve runtime data'};
  const history = [{at: monday, action: 'runtime-only-event', number: retained.number}];
  const api = queueApi({schema: 2, active: null, deferred: [sourceRecord, retained], history});
  api.mock.open = [human];
  api.mock.closed.set(source.number, {...source, state: 'closed', merged: false});
  api.mock.closed.set(batch[1].number, {...batch[1], state: 'closed', merged: false});
  const replacement = {...human, number: 900, state: 'closed', merged: true,
    head: {...human.head, sha: 'd'.repeat(40)}, merge_commit_sha: 'e'.repeat(40)};
  api.mock.closed.set(replacement.number, replacement);
  const proof = {at: monday, action: 'superseded', number: source.number, sha: source.head.sha,
    replacement: {number: replacement.number, headSha: replacement.head.sha, base: 'main',
      mergeCommitSha: replacement.merge_commit_sha}, reason: 'Reviewed unique update transfer'};
  api.mock.mainState.history.push(proof);
  return {api, source, sourceRecord, retained, history, proof, replacement};
}

test('trusted main terminal evidence retires only its exact source and retains runtime history and data', async () => {
  const {api, retained, history, proof} = reconciliationApi();
  await api.run();
  assert.deepEqual(api.state().deferred, [retained]);
  assert.deepEqual(api.state().history.slice(0, history.length), history);
  assert.ok(api.state().history.some(row => row.number === proof.number && row.sha === proof.sha && row.action === 'superseded'));
  assert.deepEqual(api.mock.mainReads, [api.mock.mainSha]);
  const once = structuredClone(api.state());
  await api.run();
  assert.deepEqual(api.state(), once, 'repeat intake must not duplicate history or resurrect stale main rows');
  assert.deepEqual(api.mock.reopenNumbers, []);
});

test('reason-only history, absent main rows and evidence for another source SHA cannot discard runtime work', async () => {
  for (const kind of ['reason-only', 'absent', 'older-source']) {
    const {api, proof, sourceRecord, retained} = reconciliationApi();
    if (kind === 'reason-only') delete proof.replacement;
    if (kind === 'absent') api.mock.mainState.history = [];
    if (kind === 'older-source') proof.sha = 'f'.repeat(40);
    await api.run();
    assert.deepEqual(api.state().deferred, [sourceRecord, retained]);
  }
});

test('unverified source, replacement identity or main ancestry aborts before storing or acting', async () => {
  for (const kind of ['source-number', 'source-head', 'replacement-number', 'replacement-head', 'unmerged',
    'wrong-base', 'wrong-repository', 'wrong-merge', 'diverged', 'wrong-ancestor', 'API-error']) {
    const {api, source, replacement} = reconciliationApi();
    if (kind === 'source-number') api.mock.closed.set(source.number, {...source, number: 899, state: 'closed', merged: false});
    if (kind === 'source-head') api.mock.closed.set(source.number, {...source, head: {...source.head, sha: 'f'.repeat(40)}, state: 'closed', merged: false});
    const changed = structuredClone(replacement);
    if (kind === 'replacement-number') changed.number++;
    if (kind === 'replacement-head') changed.head.sha = 'f'.repeat(40);
    if (kind === 'unmerged') changed.merged = false;
    if (kind === 'wrong-base') changed.base.ref = 'release';
    if (kind === 'wrong-repository') changed.base.repo.full_name = 'other/queue';
    if (kind === 'wrong-merge') changed.merge_commit_sha = 'f'.repeat(40);
    api.mock.closed.set(replacement.number, changed);
    if (kind === 'diverged') api.mock.comparison = {status: 'diverged'};
    if (kind === 'wrong-ancestor') api.mock.comparison = {merge_base_commit: {sha: 'f'.repeat(40)}};
    if (kind === 'API-error') api.mock.compareError = new Error('proof API unavailable');
    await assert.rejects(api.run(), /identity|resolution|ancestry|unavailable/);
    assert.deepEqual(api.writes, [], kind);
    assert.deepEqual(api.mock.reopenNumbers, [], kind);
  }
});

test('a direct merged PR needs an explicit reviewed old-head to final-head mapping', async () => {
  for (const wrongFinal of [false, true]) {
    const {api, source, proof, retained} = reconciliationApi();
    const merged = {...source, state: 'closed', merged: true, head: {...source.head, sha: 'd'.repeat(40)},
      merge_commit_sha: 'e'.repeat(40)};
    api.mock.closed.set(source.number, merged);
    proof.action = 'merge';
    proof.replacement.number = source.number;
    if (wrongFinal) proof.replacement.headSha = 'f'.repeat(40);
    if (wrongFinal) {
      await assert.rejects(api.run(), /identity|resolution/);
      assert.deepEqual(api.writes, []);
    } else {
      await api.run();
      assert.deepEqual(api.state().deferred, [retained]);
    }
  }
});

for (const status of ['active', 'manual-transfer']) {
  test(`closed incompatible revision stays recorded from ${status} and the next dependency can run`, async () => {
    const {api, source, sourceRecord, retained, proof} = reconciliationApi();
    api.mock.open = [];
    api.mock.closed.set(retained.number, {...batch[1], state: 'closed', merged: false});
    api.state().active = status === 'active' ? sourceRecord : null;
    const waiting = {...retained, status: 'waiting'};
    api.state().deferred = status === 'active' ? [waiting] :
      [{...sourceRecord, status, note: 'GitHub refused to reopen (HTTP 422); manual transfer required'}, waiting];
    proof.action = 'reject-incompatible';
    delete proof.replacement;
    proof.reason = 'Resolver rejected incompatible package constraints';
    proof.evidence = `https://github.com/${repo.owner}/${repo.repo}/pull/${source.number}#issuecomment-42`;
    await api.run();
    assert.equal(api.state().active.number, retained.number);
    assert.deepEqual(api.state().deferred.map(row => [row.number, row.status, row.evidence]),
      [[source.number, 'incompatible', proof.evidence]]);
    assert.deepEqual(api.mock.reopenNumbers, [retained.number]);
  });
}

test('a different upstream revision does not inherit a trusted rejection', async () => {
  const {api, source, sourceRecord, retained, proof} = reconciliationApi();
  proof.action = 'reject-incompatible';
  delete proof.replacement;
  proof.reason = 'Resolver rejected incompatible package constraints';
  proof.evidence = `https://github.com/${repo.owner}/${repo.repo}/pull/${source.number}#issuecomment-42`;
  api.mock.closed.set(source.number, {...source, head: {...source.head, sha: 'f'.repeat(40)},
    state: 'closed', merged: false});
  await assert.rejects(api.run(), /identity/);
  assert.deepEqual(api.writes, []);
  assert.deepEqual(api.state().deferred, [sourceRecord, retained]);
});

test('an unreadable trusted snapshot cannot be replaced by stale runtime data', async () => {
  const {api} = reconciliationApi();
  api.mock.mainReadError = new Error('trusted main unavailable');
  await assert.rejects(api.run(), /trusted main unavailable/);
  assert.deepEqual(api.writes, []);
});

test('a missing runtime ref starts from the trusted main snapshot without losing pending work', async () => {
  const api = closedQueue();
  api.mock.mainState = structuredClone(api.state());
  api.mock.missingRuntime = true;
  await api.run();
  assert.deepEqual(api.mock.mainReads, [api.mock.mainSha]);
  assert.equal(api.state().active.number, 7);
  assert.deepEqual(api.state().deferred.map(row => row.number), [2]);
});

test('confirmed legacy 422 becomes manual-transfer without another PATCH and preserves unknown pending data', async () => {
  const api = closedQueue();
  const item = api.state().deferred.find(row => row.number === 7);
  item.reopenAfter = '2026-11-24T09:00:00Z';
  item.note = 'GitHub refused to reopen (HTTP 422)';
  item.attempts = 2;
  item.retry = {runId: 188, runAttempt: 2, phase: 'confirmed'};
  api.state().history.push({at: monday, action: 'reopen-refused', number: 7, reopenAfter: item.reopenAfter});
  api.mock.open = [human];
  await api.run();
  const held = api.state().deferred.find(row => row.number === 7);
  assert.equal(held.status, 'manual-transfer');
  assert.equal(held.reopenAfter, undefined);
  assert.equal(held.attempts, 2);
  assert.deepEqual(held.retry, item.retry);
  api.mock.now = '2026-11-25T09:00:00Z';
  api.mock.open = [];
  await api.run();
  assert.deepEqual(api.mock.reopenNumbers, [2]);
  assert.equal(api.state().deferred[0].number, 7);
  assert.equal(api.state().deferred[0].status, 'manual-transfer');
});

test('manual-transfer is not promoted when recovering an active record with or without another PR', () => {
  const item = {...plan({openPulls: [candidate], now: monday}).state.active, status: 'manual-transfer'};
  for (const openPulls of [[], [human]]) {
    const result = plan({openPulls, state: {schema: 2, active: item, deferred: [], history: []}, now: monday});
    assert.deepEqual(result.actions, []);
    assert.equal(result.state.active, null);
    assert.equal(result.state.deferred[0].status, 'manual-transfer');
  }
});

test('a changed queued head is rejected before reopen and cannot turn an uncertain 422 into manual-transfer', async () => {
  const before = closedQueue();
  before.mock.closed.set(7, {...batch[6], head: {...batch[6].head, sha: 'f'.repeat(40)}, state: 'closed', merged: false});
  await assert.rejects(before.run(), /identity|changed/);
  assert.deepEqual(before.mock.reopenNumbers, []);

  const after = closedQueue();
  after.mock.applyReopen = false;
  after.mock.changedDuringReopen = true;
  after.mock.reopenError = Object.assign(new Error('validation failed'), {status: 422});
  await assert.rejects(after.run(), /identity|changed/);
  assert.equal(after.state().active.number, 7, 'keep the saved reopen intent when the outcome is unconfirmed');
  assert.equal(after.state().deferred.some(row => row.status === 'manual-transfer'), false);
});

test('the committed snapshot records reviewed replacements, including the Support Pro upgrade', () => {
  const state = JSON.parse(fs.readFileSync(path.join(__dirname, '../docs/dependabot-queue.json'), 'utf8'));
  assert.equal(state.schema, 2);
  assert.equal(state.active, null);
  assert.deepEqual(state.deferred, []);
  const proofs = state.history.filter(item => item.replacement);
  assert.deepEqual(proofs.map(item => [item.number, item.replacement.number, item.replacement.mergeCommitSha]), [
    [512, 527, 'f8da067b4d7c8093ff787b928abf146dcac0bc98'],
    [513, 518, 'e4726273f9fb0169cbe0d20a48871a334dc9acfb'],
    [514, 530, '11dfe0c66e2c45b91f2da8b5762878b94b789200'],
    [516, 531, '87ec576fb69223d41c2a896a19cb866516a1efd4'],
    [518, 518, 'e4726273f9fb0169cbe0d20a48871a334dc9acfb'],
    [517, 532, '55a49021aaba29fa704b7b4da609ccf4eaf8b4b9'],
    [569, 607, '109c29bf76366b6d20da87a77f1d59078a5bb058'],
    [668, 678, '86cb5374c75bdf00f7652119b11f2005ee2f1bf3'],
    [574, 674, '46db2ca0db5135151d60532cd90b7e388f78be3c'],
    [575, 673, 'c3abd67c8246dfac9a91f441d2b3f00e9a99dcbd'],
    [669, 683, 'e3563e2f320ab838f05aa460e91ece4dc514befb'],
  ]);
  for (const proof of proofs) {
    assert.match(proof.sha, /^[a-f0-9]{40}$/);
    assert.match(proof.replacement.headSha, /^[a-f0-9]{40}$/);
    assert.equal(proof.replacement.base, 'main');
  }
  const backend = proofs.find(item => item.number === 517);
  assert.equal(backend.sha, 'a3ae192c303193b44542458ad1253b31da9d36d8');
  assert.equal(backend.replacement.headSha, '04933809db4a820e1d0a811f15ae4873226761f6');
  const direct = proofs.find(item => item.number === 518);
  assert.equal(direct.sha, '3633c1aa53f827f6a3985c54edc980b7cc2ff869');
  assert.equal(direct.replacement.headSha, 'fa36320e397dfd4c094a9586d2299351df72a46e');
  assert.equal(state.deferred.some((item) => item.number === 515), false);
  assert.equal(state.deferred.some((item) => item.number === 512), false);
  assert.equal(state.history.some((item) => item.number === 512 && item.action === 'superseded'), true);
  const merged = state.history.filter((item) => item.number === 515 && item.action === 'merge');
  assert.equal(merged.length, 1);
  assert.match(merged[0].reason, /675775edb86ee36436462fbe7f007b9e0d12d6ce/);
  assert.match(merged[0].reason, /64407c0e8c896e2ed206d0d42e4d3eb37166ce01/);
});
