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

test('the installed update feed adopts the mobile release without replacing its packages', async () => {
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
      createRelease: args => {
        const created = {...args, id: 9, assets: [], draft: true, prerelease: false};
        releases.push(created);
        return Promise.resolve({data: created});
      },
      updateRelease: ({release_id}) => {
        const release = releases.find(item => item.id === release_id);
        release.draft = false;
        return Promise.resolve({data: release});
      },
    }}};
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
