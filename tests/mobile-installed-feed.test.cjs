'use strict';

const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const test = require('node:test');
const {advanceInstalledFeed} = require('../scripts/mobile/publish-channel.cjs');

const hash = data => createHash('sha256').update(data).digest('hex');
const source = 'a'.repeat(40);
const tag = 'mobile-v3.9.2-3920-client-v1.10.3-1103';
const repo = {owner: 'booarkz-cpu', repo: 'shop-by-boo'};
const catalog = {
  schema: 1, family: {versionCode: 3920, versionName: '3.9.2'}, client: {versionCode: 1103, versionName: '1.10.3'},
  ios: 'blocked_missing_apple_identity', source, run: 46540154024, tag,
};

function checksum(sha, name) { return Buffer.from(`${sha}  ${name}\n`); }

function asset(release, name, content) {
  const data = Buffer.from(content);
  const item = {id: release.assets.length + release.id * 100 + 1, name, digest: 'sha256:' + hash(data), size: data.length, state: 'uploaded'};
  item.id = ++asset.seq;
  release.assets.push(item);
  asset.blobs[item.id] = data;
  return item;
}
asset.seq = 0;
asset.blobs = {};

function scenario(createRelease) {
  const mobile = {id: 7, tag_name: tag, draft: false, prerelease: false, assets: [], target_commitish: source};
  const names = ['corgi-lusi-android.apk', 'corgi-lusi-android-admin.apk', 'corgi-lusi-client.apk'];
  const ios = ['user', 'admin'].flatMap(role => [`corgi_lusi_ios_${role}_3_9_2_unsigned.ipa`, `corgi_lusi_ios_${role}_3_9_2_simulator.zip`]);
  for (const name of [...names, ...ios]) {
    const bytes = Buffer.from('package ' + name);
    const item = asset(mobile, name, bytes);
    asset(mobile, name + '.sha256', checksum(item.digest.slice(7), name));
  }
  for (const name of names) {
    const sha = mobile.assets.find(item => item.name === name).digest.slice(7);
    const version = name.endsWith('client.apk') ? catalog.client : catalog.family;
    asset(mobile, name.replace(/\.apk$/, '.json'), JSON.stringify({...version, sha256: sha,
      apk: `https://github.com/booarkz-cpu/shop-by-boo/releases/download/${tag}/${name}`}) + '\n');
  }
  asset(mobile, 'mobile-channel.json', JSON.stringify(catalog) + '\n');
  const latest = {id: 3, tag_name: 'v28.161.0', draft: false, prerelease: false, assets: []};
  for (const name of names) {
    const version = name.endsWith('client.apk') ? {versionCode: 1101, versionName: '1.10.1'} : {versionCode: 3900, versionName: '3.9.0'};
    asset(latest, name, Buffer.from('old ' + name));
    asset(latest, name.replace(/\.apk$/, '.json'), JSON.stringify({...version, sha256: 'ab'.repeat(32),
      apk: `https://github.com/booarkz-cpu/shop-by-boo/releases/latest/download/${name}`}) + '\n');
  }
  const kept = latest.assets.filter(item => item.name.endsWith('.apk')).map(item => [item.name, item.digest]);
  const releases = [mobile, latest];
  const deleted = [];
  const github = {rest: {git: {getRef: () => Promise.resolve({data: {object: {type: 'commit', sha: source}}})},
    repos: {
      getContent: () => Promise.resolve({data: {encoding: 'base64', content: Buffer.from(JSON.stringify(catalog)).toString('base64')}}),
      getReleaseByTag: ({tag: wanted}) => {
        const found = releases.find(item => item.tag_name === wanted && !item.draft);
        return found ? Promise.resolve({data: found}) : Promise.reject(Object.assign(Error('missing'), {status: 404}));
      },
      getRelease: ({release_id}) => Promise.resolve({data: releases.find(item => item.id === release_id)}),
      listReleases: () => Promise.resolve({data: releases}),
      getLatestRelease: () => Promise.resolve({data: latest}),
      listReleaseAssets: ({release_id}) => Promise.resolve({data: releases.find(item => item.id === release_id).assets}),
      getReleaseAsset: ({asset_id}) => Promise.resolve({data: asset.blobs[asset_id]}),
      deleteReleaseAsset: ({asset_id}) => {
        deleted.push(asset_id);
        for (const release of releases) release.assets = release.assets.filter(item => item.id !== asset_id);
        return Promise.resolve({data: {}});
      },
      uploadReleaseAsset: ({release_id, name, data}) => {
        const release = releases.find(item => item.id === release_id);
        const item = asset(release, name, data);
        return Promise.resolve({data: item});
      },
      createRelease: createRelease || (args => {
        const created = {...args, id: Math.max(...releases.map(item => item.id)) + 1, assets: [], draft: true, prerelease: false};
        releases.push(created);
        return Promise.resolve({data: created});
      }),
      updateRelease: ({release_id}) => {
        const release = releases.find(item => item.id === release_id);
        release.draft = false;
        return Promise.resolve({data: release});
      },
    }}};
  return {github, latest, names, deleted, releases, kept};
}

test('the installed update feed adopts the mobile release without replacing its packages', async () => {
  const {github, latest, names, deleted, releases, kept} = scenario();
  const notes = [];
  await advanceInstalledFeed({github, context: {repo}, core: {info: message => notes.push(message)}});
  for (const name of names) {
    const feed = JSON.parse(latest.assets.find(item => item.name === name.replace(/\.apk$/, '.json')).bytes
      ? latest.assets.find(item => item.name === name.replace(/\.apk$/, '.json')).bytes
      : asset.blobs[latest.assets.find(item => item.name === name.replace(/\.apk$/, '.json')).id]);
    const version = name.endsWith('client.apk') ? catalog.client : catalog.family;
    assert.equal(feed.versionCode, version.versionCode);
    assert.equal(feed.apk, `https://github.com/booarkz-cpu/shop-by-boo/releases/download/${tag}/${name}`);
  }
  assert.deepEqual(latest.assets.filter(item => item.name.endsWith('.apk')).map(item => [item.name, item.digest]), kept);
  assert.equal(deleted.length, 3);
  const client = releases.find(item => item.tag_name === 'client-v1.10.3');
  assert.equal(client.draft, false);
  assert.equal(client.make_latest, 'false');
  assert.ok(client.assets.some(item => item.name === 'corgi-lusi-client.apk'));
  await advanceInstalledFeed({github, context: {repo}, core: {info() {}}});
  assert.equal(deleted.length, 3);
});

test('an existing Obtainium tag is left in place', async () => {
  const {github, releases} = scenario();
  let created = 0;
  const original = github.rest.repos.createRelease;
  github.rest.repos.createRelease = (...args) => { created += 1; return original(...args); };
  const core = {info() {}};
  await advanceInstalledFeed({github, context: {repo}, core});
  await advanceInstalledFeed({github, context: {repo}, core});
  assert.equal(created, 1);
  assert.equal(releases.filter(item => item.tag_name === 'client-v1.10.3').length, 1);
});

test('a retry finishes the same hidden client draft after uploading the APK', async () => {
  const {github, releases, deleted} = scenario();
  const options = {github, context: {repo}, core: {info() {}}};
  const repos = github.rest.repos;
  const upload = repos.uploadReleaseAsset;
  const clientTag = 'client-v1.10.3';
  repos.uploadReleaseAsset = async args => {
    if (args.name === 'corgi-lusi-client.apk.sha256') throw new Error('upload interrupted');
    return upload(args);
  };
  await assert.rejects(advanceInstalledFeed(options), /upload interrupted/);
  const draft = releases.find(item => item.tag_name === clientTag);
  const [originalApk] = draft.assets;
  assert.equal(draft.draft, true);
  assert.equal(originalApk.name, 'corgi-lusi-client.apk');
  repos.uploadReleaseAsset = upload;
  await advanceInstalledFeed(options);
  assert.deepEqual(releases.filter(item => item.tag_name === clientTag), [draft]);
  assert.equal(draft.draft, false);
  assert.equal(draft.make_latest, 'false');
  assert.equal(draft.assets[0].id, originalApk.id);
  assert.deepEqual(draft.assets.map(a => a.name).sort(), ['corgi-lusi-client.apk', 'corgi-lusi-client.apk.sha256', 'corgi-lusi-client.json']);
  assert.equal(deleted.length, 3);
});

for (const reason of ['source', 'asset']) {
  test('a mismatching client draft is preserved on ' + reason + ' conflict', async () => {
    const {github, releases} = scenario();
    const draft = {id: 42, tag_name: 'client-v1.10.3', target_commitish: reason === 'source' ? 'b'.repeat(40) : source,
      draft: true, prerelease: false, assets: []};
    releases.push(draft);
    const old = asset(draft, 'corgi-lusi-client.apk', 'different bytes');
    await assert.rejects(advanceInstalledFeed({github, context: {repo}, core: {info() {}}}), /client draft/i);
    assert.equal(draft.draft, true);
    assert.deepEqual(draft.assets, [old]);
    assert.equal(releases.filter(item => item.tag_name === draft.tag_name).length, 1);
  });
}

test('a client tag moved during staging leaves the original files in a draft', async () => {
  const {github, releases} = scenario();
  const getRef = github.rest.git.getRef;
  let tagReads = 0;
  github.rest.git.getRef = async args => {
    if (args.ref !== 'tags/client-v1.10.3') return getRef(args);
    return {data: {object: {type: 'commit', sha: ++tagReads === 1 ? source : 'b'.repeat(40)}}};
  };
  await assert.rejects(advanceInstalledFeed({github, context: {repo}, core: {info() {}}}), /tag belongs to another commit/);
  const draft = releases.find(item => item.tag_name === 'client-v1.10.3');
  assert.equal(draft.draft, true);
  assert.equal(draft.assets.length, 3);
});

test('GitHub 403 while creating the Obtainium release is BLOCKED_OWNER and keeps the update JSON', async () => {
  const {github, latest, names} = scenario(() => Promise.reject(Object.assign(Error('Resource not accessible by integration'), {status: 403})));
  const warnings = [];
  const summary = [];
  const core = {
    info() {},
    warning: message => warnings.push(message),
    summary: {addHeading() { return this; }, addRaw(text) { summary.push(text); return this; }, write: async () => {}},
  };
  await advanceInstalledFeed({github, context: {repo}, core});
  assert.match(warnings.join('\n'), /BLOCKED_OWNER/);
  assert.match(summary.join('\n'), /BLOCKED_OWNER/);
  for (const name of names) {
    const feed = JSON.parse(asset.blobs[latest.assets.find(item => item.name === name.replace(/\.apk$/, '.json')).id]);
    const version = name.endsWith('client.apk') ? catalog.client : catalog.family;
    assert.equal(feed.versionCode, version.versionCode);
  }
});

test('any other Obtainium error still fails the job after the update JSON is written', async () => {
  const {github} = scenario(() => Promise.reject(Object.assign(Error('unavailable'), {status: 500})));
  await assert.rejects(advanceInstalledFeed({github, context: {repo}, core: {info() {}, warning() {}, summary: {addHeading() { return this; }, addRaw() { return this; }, write: async () => {}}}}), /unavailable/);
});

test('a queued mobile writer selects the distribution promoted before its turn', async () => {
  const {github, latest: old, names, releases} = scenario();
  const previousIds = old.assets.map(item => item.id);
  const promoted = {id: 11, tag_name: 'v29.1.0', draft: false, prerelease: false, assets: []};
  for (const item of old.assets) asset(promoted, item.name, asset.blobs[item.id]);
  releases.push(promoted);
  github.rest.repos.getLatestRelease = async () => ({data: promoted});

  await advanceInstalledFeed({github, context: {repo}, core: {info() {}}});
  assert.deepEqual(old.assets.map(item => item.id), previousIds);
  for (const apk of names) {
    const manifest = promoted.assets.find(item => item.name === apk.replace(/\.apk$/, '.json'));
    const update = JSON.parse(asset.blobs[manifest.id]);
    assert.equal(update.versionCode, apk.endsWith('client.apk') ? catalog.client.versionCode : catalog.family.versionCode);
    assert.equal(update.apk, `https://github.com/${repo.owner}/${repo.repo}/releases/download/${tag}/${apk}`);
  }
});
