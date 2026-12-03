'use strict';

const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const test = require('node:test');
const {attachGroups} = require('../scripts/mobile/distribution-assets.cjs');

const repo = {owner: 'o', repo: 'r'};
const release = {id: 1, tag_name: 'v29.1.0'};
const source = 'a'.repeat(40);
const apk = 'corgi-lusi-client.apk';
const manifest = 'corgi-lusi-client.json';
const hash = data => createHash('sha256').update(data).digest('hex');
const json = data => Buffer.from(JSON.stringify(data) + '\n');
const version = {versionCode: 1104, versionName: '1.10.4'};

function scenario(channelVersion = version) {
  const tag = `mobile-v3.9.4-3940-client-v${channelVersion.versionName}-${channelVersion.versionCode}`;
  const catalog = {schema: 1, family: {versionCode: 3940, versionName: '3.9.4'}, client: channelVersion,
    ios: 'blocked_missing_apple_identity', source, run: 123, tag};
  const mobile = {id: 2, tag_name: tag, target_commitish: source, draft: false, prerelease: false};
  const assets = [[], []];
  const blobs = new Map();
  function put(list, name, bytes) {
    const item = {id: blobs.size + 1, name, state: 'uploaded', size: bytes.length, digest: 'sha256:' + hash(bytes)};
    blobs.set(item.id, bytes);
    list.push(item);
    return item;
  }
  function pack(list, name, label) {
    const bytes = Buffer.from(label + name);
    const item = put(list, name, bytes);
    put(list, name + '.sha256', Buffer.from(`${hash(bytes)}  ${name}\n`));
    return item;
  }
  const prefix = 'https://github.com/o/r/releases/download/';
  const distributed = pack(assets[0], apk, 'distribution');
  const original = {...version, sha256: distributed.digest.slice(7), apk: prefix + release.tag_name + '/' + apk};
  const originalBytes = json(original);
  const files = new Map(assets[0].map(a => [a.name, a]));
  files.set(manifest, {name: manifest, size: originalBytes.length, digest: 'sha256:' + hash(originalBytes)});
  for (const name of ['corgi-lusi-android.apk', 'corgi-lusi-android-admin.apk', apk]) {
    const item = pack(assets[1], name, 'mobile');
    const product = name === apk ? catalog.client : catalog.family;
    const data = json({...product, sha256: item.digest.slice(7), apk: prefix + tag + '/' + name});
    put(assets[1], name.replace('.apk', '.json'), data);
    if (name === apk) put(assets[0], manifest, data);
  }
  for (const role of ['user', 'admin']) {
    for (const suffix of ['unsigned.ipa', 'simulator.zip']) pack(assets[1], `corgi_lusi_ios_${role}_3_9_4_${suffix}`, 'mobile');
  }
  put(assets[1], 'mobile-channel.json', json(catalog));
  const group = {apk, manifest, update: original, packages: [apk], files};
  const github = {rest: {
    repos: {
      listReleaseAssets: async ({release_id}) => ({data: assets[release_id - 1]}),
      getReleaseAsset: async ({asset_id}) => ({data: blobs.get(asset_id)}),
      getReleaseByTag: async ({tag: wanted}) => { assert.equal(wanted, tag); return {data: mobile}; },
    },
    git: {getRef: async ({ref}) => { assert.equal(ref, 'tags/' + tag); return {data: {object: {type: 'commit', sha: source}}}; }},
  }};
  function amend(transform) {
    const entry = assets[0].find(a => a.name === manifest);
    const data = json(transform(JSON.parse(blobs.get(entry.id))));
    Object.assign(entry, {size: data.length, digest: 'sha256:' + hash(data)});
    blobs.set(entry.id, data);
  }
  return {retry: () => attachGroups({github, repo, release, groups: [group], core: {notice() {}}}), mobile, github, amend};
}

test('repeat attachment preserves an independently built channel APK of equal or higher version', async () => {
  await scenario().retry();
  await scenario({versionCode: 1105, versionName: '1.10.5'}).retry();
});

test('repeat attachment rejects a forged URL, modified channel manifest, downgrade, and moved tag', async () => {
  const foreign = scenario({versionCode: 1105, versionName: '1.10.5'});
  foreign.amend(m => ({...m, apk: m.apk.replace('github.com/o/r', 'github.com/other/r')}));
  await assert.rejects(foreign.retry(), /manifest mismatch/i);
  const modified = scenario();
  modified.amend(m => ({...m, sha256: '0'.repeat(64)}));
  await assert.rejects(modified.retry(), /manifest mismatch/i);
  await assert.rejects(scenario({versionCode: 1103, versionName: '1.10.3'}).retry(), /manifest mismatch/i);
  const moved = scenario();
  moved.github.rest.git.getRef = async () => ({data: {object: {type: 'commit', sha: 'b'.repeat(40)}}});
  await assert.rejects(moved.retry(), /provenance|source|tag/i);
  const draft = scenario();
  draft.mobile.draft = true;
  await assert.rejects(draft.retry(), /provenance/i);
});
