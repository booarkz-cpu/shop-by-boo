'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const {createHash} = require('node:crypto');
const {candidate, promote} = require('../scripts/mobile/promote-distribution.cjs');

const tag = 'v29.10.0', old = 'v29.9.0', sha = 'a'.repeat(40);
const repo = {owner:'o', repo:'r'};
const family = ['corgi-lusi-android', 'corgi-lusi-android-admin'], client = 'corgi-lusi-client';
const digest = bytes => createHash('sha256').update(bytes).digest('hex');
const url = (version, name) => 'https://github.com/o/r/releases/download/' + version + '/' + name;
function fixture() {
  const release = {id:2, tag_name:tag, target_commitish:sha, draft:false, prerelease:false, body:'Release notes'};
  const prev = {id:1, tag_name:old};
  const state = {latest:prev, target:tag, updates:[], verified:[], log:[], public:new Map(), assets:{1:new Map(), 2:new Map()}};
  function attach(id, name, data) {
    const bytes = Buffer.from(typeof data === 'object' ? JSON.stringify(data) : data);
    const asset = {id:id + '/' + name, name, state:'uploaded', size:bytes.length, digest:'sha256:' + digest(bytes)};
    state.assets[id].set(name, asset);
    state.public.set(url(id === 1 ? old : tag, name), bytes);
    return asset;
  }
  function pkg(name, data = 'public bytes of ' + name) {
    const file = attach(2, name, data);
    attach(2, name + '.sha256', file.digest.slice(7) + '  ' + name + '\n');
    return file;
  }
  function mobile(stem) {
    const apk = pkg(stem + '.apk'), versionName = stem === client ? '1.0.0' : '3.0.0';
    const update = {versionName, versionCode:3, sha256:apk.digest.slice(7), apk:url(tag, apk.name)};
    attach(2, stem + '.json', update);
    // The same version in the previous release may be a different, correctly signed build.
    attach(1, stem + '.json', {...update, sha256:'b'.repeat(64), apk:url('mobile-old', apk.name)});
  }
  function status() {
    attach(2, 'mobile-production-status.json', {source_commit:sha, version:'3.0.0', android:'signed', ios:'blocked_missing_apple_identity'});
  }
  const base = 'remnawave_vpn_shop_v29_10_0';
  const archive = pkg(base + '_full_release.zip', 'a'.repeat(65537)), sbom = pkg(base + '_sbom.cdx.json', 's'.repeat(32769));
  attach(2, base + '_full_release_manifest.json', {distribution_tag:tag, commit:sha, artifact:archive.name,
    sha256:archive.digest.slice(7), sbom:{name:sbom.name, sha256:sbom.digest.slice(7), size:sbom.size}});
  const repos = {
    getBranch: async () => ({data:{commit:{sha}}}),
    getContent: async () => ({data:{content:Buffer.from(JSON.stringify({distribution_tag:state.target})).toString('base64')}}),
    getLatestRelease: async () => ({data:state.latest}),
    getReleaseByTag: async ({tag: requested}) => {
      if (requested === tag) return {data:release};
      throw Object.assign(Error('Missing release'), {status:404});
    },
    listReleaseAssets: async ({release_id, page, per_page}) => ({data:[...state.assets[release_id].values()].slice((page-1)*per_page,page*per_page)}),
    updateRelease: async args => {state.updates.push(args); release.body = args.body; state.latest = release; return {data:release};},
  };
  const args = {github:{rest:{repos,git:{getRef: async () => ({data:{object:{sha,type:'commit'}}})}}},
    context:{repo,runId:7001}, runAttempt:1, core:{info: message => state.log.push(message)}, expected:{tag,sha,id:2},
    request: async where => new Response(state.public.get(where) || null, {status:state.public.has(where) ? 200 : 404}),
    checkApk: async (file,project,update) => {
      assert.equal(digest(fs.readFileSync(file)), update.sha256);
      state.verified.push(project);
    }};
  const all = () => {family.forEach(mobile); mobile(client); status();};
  return {state, args, release, attach, mobile, status, all, archive, sbom};
}

for (const order of ['client first','shop first']) {
  test(order + ': both producers can finish in either order and retries do not repromote', async () => {
    const {state, args, mobile, status} = fixture();
    const clientJob = () => {mobile(client); status();}, shopJob = () => family.forEach(mobile);
    const [first, last] = order === 'client first' ? [clientJob, shopJob] : [shopJob, clientJob];
    first();
    assert.equal(await candidate(args), undefined);
    assert.equal(state.latest.tag_name, old);
    last();
    assert.equal((await candidate(args)).sha, sha);
    assert.equal(await promote(args), true);
    assert.deepEqual(state.verified, ['vpn-shop','lucy-admin','vpn-client']);
    assert.equal(state.updates.length,1);
    assert.equal(state.updates[0].make_latest, 'true');
    assert.match(state.updates[0].body, /Mobile 3\.0\.0/);
    assert.equal(await promote(args), undefined);
    assert.equal(state.updates.length,1);
  });
}
for (const file of ['archive', 'sbom']) {
  for (const problem of ['missing', 'altered', 'truncated', 'oversized']) {
    test(`public ${file} ${problem} keeps previous latest despite valid metadata and sidecars`, async () => {
      const f = fixture();
      f.all();
      const where = url(tag, f[file].name);
      const bytes = f.state.public.get(where);
      if (problem === 'missing') f.state.public.delete(where);
      if (problem === 'altered') bytes[0] ^= 1;
      if (problem === 'truncated') f.state.public.set(where, bytes.subarray(1));
      if (problem === 'oversized') f.state.public.set(where, Buffer.concat([bytes, Buffer.from('!')]));
      const error = problem === 'missing' ? /HTTP 404/ : problem === 'oversized' ? /Oversized download/ : /Public bytes differ/;
      await assert.rejects(promote(f.args), error);
      assert.deepEqual(f.state.updates, []);
      assert.equal(f.state.latest.tag_name, old);
    });
  }
}

for (const [name, change, error] of [
  ['public manifest not downloadable', f => f.state.public.delete(url(tag,client+'.json')), /HTTP 404/],
  ['corrupt APK', f => f.state.public.set(url(tag,client+'.apk'),Buffer.from('wrong')), /Public bytes differ/],
  ['sidecar names a different APK', f => f.attach(2,client+'.apk.sha256','0'.repeat(64)+'  other.apk\n'), /Invalid public checksum/],
  ['wrong source status', f => f.attach(2,'mobile-production-status.json',{source_commit:'b'.repeat(40),android:'signed'}), /Production status/],
  ['missing signature', f => {f.args.checkApk = async () => {throw Error('unexpected signer');};}, /unexpected signer/],
  ['backwards mobile version', f => f.attach(1,client+'.json',{versionCode:4,versionName:'1.1.0'}), /version regresses/],
  ['mutable URL', f => {const name=client+'.json', m=JSON.parse(f.state.public.get(url(tag,name))); f.attach(2,name,{...m,apk:url('latest',client+'.apk')});}, /Invalid installed feed/],
  ['tag target moved', f => {f.release.target_commitish='b'.repeat(40);}, /source changed/],
  ['signed download changed before promotion', f => {f.args.checkApk=async (_file,project) => {
    if (project==='vpn-client') f.attach(2, client+'.apk','replaced bytes');
  };}, /assets changed/],
]) {
  test(name + ' keeps previous latest', async () => {
    const f=fixture(); f.all(); change(f);
    await assert.rejects(promote(f.args), error);
    assert.deepEqual(f.state.updates, []);
    assert.equal(f.state.latest.tag_name, old);
  });
}
test('newer latest and old manual tags cannot be replaced by a historical run', async () => {
  const f=fixture(); f.all(); f.state.latest = {id:3, tag_name:'v30.0.0'};
  assert.equal(await promote(f.args), undefined);
  f.state.target = 'v31.0.0';
  await assert.rejects(promote(f.args), /not the configured/);
  assert.deepEqual(f.state.updates, []);
});
test('a newer release appearing during downloads supersedes the pending candidate', async () => {
  const f=fixture(); f.all();
  f.args.checkApk = async (_file,project) => {if (project==='vpn-client') f.state.latest = {id:3,tag_name:'v30.0.0'};};
  assert.equal(await promote(f.args), undefined);
  assert.deepEqual(f.state.updates, []);
});


for (const failure of ['lost update response', 'failed latest readback', 'lost job output']) {
  test('rerunning the original promotion recovers deployment after ' + failure, async () => {
    const f = fixture(), api = f.args.github.rest.repos;
    f.all();
    if (failure === 'lost update response') {
      const update = api.updateRelease;
      api.updateRelease = async args => { await update(args); throw Error(failure); };
    } else if (failure === 'failed latest readback') {
      const latest = api.getLatestRelease;
      api.getLatestRelease = async () => {
        if (f.state.updates.length) throw Error(failure);
        return latest();
      };
    }
    if (failure === 'lost job output') assert.equal(await promote(f.args), true);
    else await assert.rejects(promote(f.args), new RegExp(failure));
    assert.equal(f.state.latest.id, 2);
    api.getLatestRelease = async () => ({data:f.state.latest});
    f.args.runAttempt = 2;
    // A new candidate may already be on main, while this is still the live distribution.
    if (failure === 'lost job output') f.state.target = 'v29.11.0';
    const selected = await candidate(f.args);
    assert.equal(selected?.release.id, 2);
    assert.equal(await promote(f.args), true);
    assert.equal(f.state.updates.length, 1);
    assert.deepEqual(f.state.verified, ['vpn-shop','lucy-admin','vpn-client']);
  });
}

test('another run, a superseding latest or changed receipt identity cannot replay the deployment', async () => {
  const f = fixture();
  f.all();
  await promote(f.args);
  f.args.runAttempt = 2;
  f.args.context.runId++;
  assert.equal(await candidate(f.args), undefined);
  f.args.context.runId--;
  const original = {...f.state.latest};
  for (const change of [{id:22}, {target_commitish:'b'.repeat(40)}, {tag_name:'v30.0.0'}, {body:'No receipt'}]) {
    f.state.latest = {...original, ...change};
    assert.equal(await candidate(f.args), undefined);
  }
  f.state.latest = original;
  f.args.github.rest.git.getRef = async () => ({data:{object:{sha:'c'.repeat(40), type:'commit'}}});
  await assert.rejects(candidate(f.args), /source changed/);
  assert.equal(f.state.updates.length, 1);
});
