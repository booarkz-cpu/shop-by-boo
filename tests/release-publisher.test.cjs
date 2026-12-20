'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const crypto = require('node:crypto');
const {publish} = require('../scripts/publish-github-release.cjs');
const {requireVerifiedMain} = require('../scripts/release-gate.cjs');
const SHA = 'a'.repeat(40), TAG = 'v28.34.0';
const ARTIFACT = 'remnawave_vpn_shop_v28_34_0_full_release.zip';
const MANIFEST = ARTIFACT.replace('.zip', '_manifest.json');
const SBOM = ARTIFACT.replace('_full_release.zip', '_sbom.cdx.json');
const digest = data => 'sha256:' + crypto.createHash('sha256').update(data).digest('hex');
const notFound = () => Object.assign(new Error('Not found'), {status: 404});

function gateFixture(event = 'push') {
  const successful = (id, kind = event) => ({id, head_sha: SHA, head_branch: 'main', event: kind,
    status: 'completed', conclusion: 'success', html_url: `https://github.com/test/shop/actions/runs/${id}`});
  const state = {main: SHA, runs: {'ci.yml': [successful(1)], 'docker.yml': [successful(2)]}, outputs: {}};
  const args = {
    github: {rest: {
      repos: {getBranch: async () => ({data: {commit: {sha: state.main}}})},
      actions: {listWorkflowRuns: async ({workflow_id}) => ({data: {workflow_runs: state.runs[workflow_id]}})},
    }},
    context: {repo: {owner: 'test', repo: 'shop'}, payload: {workflow_run: successful(2)}},
    core: {setOutput: (name, value) => {state.outputs[name] = value;}, info() {}},
  };
  return {state, args, successful};
}

for (const event of ['push', 'workflow_dispatch']) {
  test(`release gate accepts both verified main workflows after ${event}`, async () => {
    const {state, args} = gateFixture(event);
    await requireVerifiedMain(args);
    assert.equal(state.outputs.ready, 'true');
    assert.equal(state.outputs.ci_run, state.runs['ci.yml'][0].html_url);
    assert.equal(state.outputs.ci_run_id, state.runs['ci.yml'][0].id);
  });
}

test('release gate accepts a push and a dispatched check of the same main commit', async () => {
  const {state, args} = gateFixture('workflow_dispatch');
  state.runs['ci.yml'][0].event = 'push';
  await requireVerifiedMain(args);
  assert.equal(state.outputs.ready, 'true');
});

test('a CI run without an artifact source ID cannot open the release gate', async () => {
  const {args, state} = gateFixture();
  delete state.runs['ci.yml'][0].id;
  await requireVerifiedMain(args);
  assert.equal(state.outputs.ready, 'false');
  assert.equal(state.outputs.ci_run_id, undefined);
});

for (const change of [
  run => {run.event = 'pull_request';},
  run => {run.head_branch = 'feature';},
  run => {run.head_sha = 'b'.repeat(40);},
  run => {run.status = 'in_progress'; run.conclusion = null;},
  run => {run.conclusion = 'failure';},
]) {
  test(`release gate rejects an unverified trigger: ${change.toString()}`, async () => {
    const {state, args} = gateFixture();
    change(args.context.payload.workflow_run);
    await requireVerifiedMain(args);
    assert.equal(state.outputs.ready, 'false');
    assert.equal(state.outputs.ci_run, undefined);
    assert.equal(state.outputs.ci_run_id, undefined);
  });
}

for (const workflow of ['ci.yml', 'docker.yml']) {
  for (const result of ['failure', 'pending', 'missing', 'other-sha', 'pull-request', 'other-branch']) {
    test(`release gate waits for ${workflow}: ${result}`, async () => {
      const {state, args, successful} = gateFixture('workflow_dispatch');
      const newest = successful(9);
      if (result === 'failure') newest.conclusion = 'failure';
      if (result === 'pending') {newest.status = 'in_progress'; newest.conclusion = null;}
      if (result === 'other-sha') newest.head_sha = 'b'.repeat(40);
      if (result === 'pull-request') newest.event = 'pull_request';
      if (result === 'other-branch') newest.head_branch = 'feature';
      state.runs[workflow] = ['failure', 'pending'].includes(result)
        ? [state.runs[workflow][0], newest] : result === 'missing' ? [] : [newest];
      await requireVerifiedMain(args);
      assert.equal(state.outputs.ready, 'false');
      assert.equal(state.outputs.ci_run, undefined);
    });
  }
}

test('release gate never publishes the previous main after a concurrent merge', async () => {
  const {state, args} = gateFixture('workflow_dispatch');
  state.main = 'b'.repeat(40);
  await requireVerifiedMain(args);
  assert.equal(state.outputs.ready, 'false');
});

function fixture(t) {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'shop-release-'));
  t.after(() => fs.rmSync(root, {recursive: true, force: true}));
  const zip = Buffer.from('tested source archive');
  const sha256 = digest(zip).slice(7);
  const template = {distribution_tag: TAG, artifact: ARTIFACT, detached_manifest: MANIFEST,
    release_notes: 'notes.md', release_title: 'Verified release'};
  fs.writeFileSync(path.join(root, 'release-manifest.template.json'), JSON.stringify(template));
  fs.writeFileSync(path.join(root, ARTIFACT), zip);
  fs.writeFileSync(path.join(root, ARTIFACT + '.sha256'), `${sha256}  ${ARTIFACT}\n`);
  const bom = Buffer.from(JSON.stringify({bomFormat: 'CycloneDX', specVersion: '1.7', metadata: {component: {version: SHA}},
    components: [{name: 'test', type: 'library'}], dependencies: []}));
  fs.writeFileSync(path.join(root, SBOM), bom);
  fs.writeFileSync(path.join(root, SBOM + '.sha256'), `${digest(bom).slice(7)}  ${SBOM}\n`);
  fs.writeFileSync(path.join(root, MANIFEST), JSON.stringify({...template, commit: SHA, sha256,
    sbom: {name: SBOM, size: bom.length, sha256: digest(bom).slice(7)}}));
  fs.writeFileSync(path.join(root, 'notes.md'), 'Release notes');
  const state = {main: SHA, ref: null, release: null, creations: 0, uploads: 0, publications: 0, dispatches: 0,
    badUpload: false, moveOnUpload: false};
  const github = {rest: {
    git: {
      getRef: async () => {if (!state.ref) throw notFound(); return {data: {object: state.ref}};},
      createRef: async ({sha}) => {state.ref = {type: 'commit', sha};}
    },
    repos: {
      getBranch: async () => ({data: {commit: {sha: state.main}}}),
      getReleaseByTag: async () => {if (!state.release) throw notFound(); return {data: state.release};},
      getRelease: async ({release_id}) => {assert.equal(release_id, state.release.id); return {data: state.release};},
      listReleases: async () => ({data: state.release ? [state.release] : []}),
      listReleaseAssets: async ({release_id, per_page, page}) => {
        assert.equal(release_id, state.release.id);
        return {data: state.release.assets.slice((page - 1) * per_page, page * per_page)};
      },
      createRelease: async args => {
        assert.equal(args.draft, true);
        state.creations++;
        state.release = {name: args.name, body: args.body, id: state.creations, tag_name: args.tag_name, target_commitish: args.target_commitish,
          html_url: 'https://github.com/test/releases/tag/' + TAG, draft: true, prerelease: false, assets: []};
        return {data: state.release};
      },
      uploadReleaseAsset: async ({name, data, headers}) => {
        state.uploads++;
        assert.equal(state.release.draft, true);
        if (name === SBOM) assert.equal(headers['content-type'], 'application/vnd.cyclonedx+json');
        const asset = {id: state.uploads, name, state: 'uploaded', size: data.length, digest: state.badUpload ? 'sha256:bad' : digest(data)};
        state.release.assets.push(asset);
        if (state.moveOnUpload) state.main = 'b'.repeat(40);
        return {data: asset};
      },
      updateRelease: async args => {
        assert.equal(args.draft, false);
        assert.equal(args.make_latest, 'false', 'source files alone cannot switch installed update URLs');
        state.publications++; state.release.draft = false;
        return {data: state.release};
      }
    },
    actions: {
      listWorkflowRuns: async () => ({data: {workflow_runs: state.dispatches ? [{head_branch: TAG, status: 'in_progress'}] : []}}),
      createWorkflowDispatch: async ({ref}) => {assert.equal(ref, TAG);state.dispatches++;}
    }
  }};
  const args = {github, context: {repo: {owner: 'test', repo: 'shop'}, payload: {workflow_run: {head_sha: SHA}}}, core: {info() {}}, root};
  return {state, args};
}

test('release links use the notes directory and verified commit, preserving anchors and external URLs', async t => {
  const {state, args} = fixture(t);
  const manifest = path.join(args.root, 'release-manifest.template.json');
  const template = JSON.parse(fs.readFileSync(manifest, 'utf8'));
  template.release_notes = 'docs/ru/notes.md';
  fs.writeFileSync(manifest, JSON.stringify(template));
  fs.mkdirSync(path.join(args.root, 'docs/ru'), {recursive: true});
  for (const file of ['docs/ru/recovery.md', 'docs/install.md'])
    fs.writeFileSync(path.join(args.root, file), 'Guide');
  const unchanged = '[web](https://example.org/doc.md) [section](#top) [root](/doc.md)';
  fs.writeFileSync(path.join(args.root, template.release_notes),
    '[local](recovery.md) [parent](../install.md#linux) ' + unchanged);
  await publish(args);
  const url = `https://github.com/test/shop/blob/${SHA}/docs/`;
  assert.equal(state.release.body, `[local](${url}ru/recovery.md) [parent](${url}install.md#linux) ` + unchanged);
});

for (const file of ['../outside.md', 'missing.md']) {
  test('invalid documentation link blocks publishing before tag creation: ' + file, async t => {
    const {state, args} = fixture(t);
    fs.writeFileSync(path.join(args.root, 'notes.md'), '[guide](' + file + ')');
    await assert.rejects(publish(args), /Invalid release documentation link/);
    assert.ok(!state.ref && !state.release);
  });
}

test('uploads and verifies all files before publishing and dispatches tagged images', async t => {
  const {state,args} = fixture(t); await publish(args);
  assert.equal(state.uploads,5);assert.equal(state.publications,1);assert.equal(state.dispatches,1);
  assert.equal(state.ref.sha,SHA);assert.equal(state.release.draft,false);
});
test('retry preserves existing assets and avoids duplicate publication and dispatch', async t => {
  const {state,args} = fixture(t);await publish(args);await publish(args);
  assert.equal(state.uploads,5);assert.equal(state.publications,1);assert.equal(state.dispatches,1);
});

test('retry resumes the same draft when tag lookup hides it and preserves the uploaded bytes', async t => {
  const {state, args} = fixture(t);
  const repos = args.github.rest.repos;
  const upload = repos.uploadReleaseAsset;
  repos.uploadReleaseAsset = async options => {
    if (options.name === MANIFEST) throw new Error('upload interrupted');
    return upload(options);
  };
  await assert.rejects(publish(args), /upload interrupted/);
  const draft = state.release;
  const staged = [...draft.assets];
  assert.deepEqual(staged.map(asset => asset.name), [ARTIFACT, ARTIFACT + '.sha256']);
  const pages = [];
  repos.getReleaseByTag = async () => { throw notFound(); };
  repos.listReleases = async ({page, per_page}) => {
    assert.equal(per_page, 100);
    pages.push(page);
    return {data: page === 1 ? Array.from({length: 100}, (_, i) => ({tag_name: 'v0.0.' + i})) : [draft]};
  };
  repos.uploadReleaseAsset = upload;
  await publish(args);
  assert.deepEqual(pages, [1, 2]);
  assert.equal(state.release, draft);
  assert.deepEqual(draft.assets.slice(0, 2), staged);
  assert.equal(state.creations, 1);
  assert.equal(state.uploads, 5);
  assert.equal(state.publications, 1);
  assert.equal(state.dispatches, 1);
});

test('retry leaves edited draft notes intact without uploading or publishing', async t => {
  const {state, args} = fixture(t);
  const repos = args.github.rest.repos;
  const upload = repos.uploadReleaseAsset;
  repos.uploadReleaseAsset = async () => { throw new Error('upload interrupted'); };
  await assert.rejects(publish(args), /upload interrupted/);
  state.release.body = 'Edited notes';
  repos.uploadReleaseAsset = upload;
  await assert.rejects(publish(args), /draft changed/i);
  assert.equal(state.release.body, 'Edited notes');
  assert.equal(state.release.draft, true);
  assert.equal(state.uploads, 0);
  assert.equal(state.publications, 0);
  assert.equal(state.dispatches, 0);
});

test('a same-tag draft from another commit cannot receive files or be published', async t => {
  const {state, args} = fixture(t);
  state.release = {id: 9, tag_name: TAG, target_commitish: 'b'.repeat(40), draft: true, assets: []};
  await assert.rejects(publish(args), /draft.*another commit/i);
  assert.equal(state.ref, null);
  assert.equal(state.creations, 0);
  assert.equal(state.uploads, 0);
  assert.equal(state.publications, 0);
});

test('failure to list drafts prevents creation of another release', async t => {
  const {state, args} = fixture(t);
  args.github.rest.repos.listReleases = async () => { throw Object.assign(new Error('list forbidden'), {status: 403}); };
  await assert.rejects(publish(args), /list forbidden/);
  assert.equal(state.ref, null);
  assert.equal(state.creations, 0);
  assert.equal(state.dispatches, 0);
});

test('ambiguous draft IDs, an existing prerelease and a published release with a missing tag stop before writes', async t => {
  for (const scenario of ['ambiguous drafts', 'prerelease', 'missing tag']) {
    await t.test(scenario, async t => {
      const {state, args} = fixture(t);
      state.release = {id: 9, tag_name: TAG, target_commitish: SHA,
        draft: scenario === 'ambiguous drafts', prerelease: scenario === 'prerelease', assets: []};
      if (scenario === 'ambiguous drafts') {
        args.github.rest.repos.listReleases = async () => ({data: [state.release, {...state.release, id: 10}]});
      }
      const reason = {'ambiguous drafts': /multiple releases/i, prerelease: /prerelease/, 'missing tag': /missing its tag/};
      await assert.rejects(publish(args), reason[scenario]);
      assert.equal(state.ref, null);
      assert.equal(state.creations, 0);
      assert.equal(state.uploads, 0);
      assert.equal(state.publications, 0);
    });
  }
});
test('stale main never creates a tag or release', async t => {
  const {state,args} = fixture(t);state.main='b'.repeat(40);
  await assert.rejects(publish(args),/current main/);assert.equal(state.ref,null);assert.equal(state.release,null);
});
test('an existing tag is never moved to another commit', async t => {
  const {state,args} = fixture(t);state.ref={type:'commit',sha:'b'.repeat(40)};
  await assert.rejects(publish(args),/another commit/);assert.equal(state.ref.sha,'b'.repeat(40));assert.equal(state.uploads,0);
});
test('published release from an earlier source commit skips a maintenance commit', async t => {
  const {state,args} = fixture(t);state.ref={type:'commit',sha:'b'.repeat(40)};
  state.release={id:1,html_url:'https://github.com/test/releases/tag/'+TAG,draft:false,assets:[]};
  const release=await publish(args);
  assert.equal(release,state.release);assert.equal(state.ref.sha,'b'.repeat(40));
  assert.equal(state.uploads,0);assert.equal(state.publications,0);assert.equal(state.dispatches,0);
});
test('corrupt uploaded bytes leave the release draft', async t => {
  const {state,args} = fixture(t);state.badUpload=true;
  await assert.rejects(publish(args),/verification failed/);assert.equal(state.release.draft,true);assert.equal(state.publications,0);
});
test('published assets are never deleted or replaced on mismatch', async t => {
  const {state,args} = fixture(t);await publish(args);state.release.assets[0].digest='sha256:different';
  await assert.rejects(publish(args),/refusing to replace/);assert.equal(state.uploads,5);assert.equal(state.publications,1);
});
test('main moving during upload keeps the fully uploaded release draft', async t => {
  const {state,args} = fixture(t);state.moveOnUpload=true;
  await assert.rejects(publish(args),/moved during publication/);assert.equal(state.uploads,5);assert.equal(state.release.draft,true);assert.equal(state.publications,0);
});

for (const [scenario, change] of [
  ['archive digest changed', draft => {draft.assets[0].digest = 'sha256:changed';}],
  ['upload no longer complete', draft => {draft.assets[0].state = 'starter';}],
  ['manifest removed', draft => {draft.assets = draft.assets.filter(asset => asset.name !== MANIFEST);}],
  ['tag renamed', draft => {draft.tag_name = 'v0.0.1';}],
  ['title changed', draft => {draft.name = 'Different title';}],
  ['notes changed', draft => {draft.body = 'Different download links';}],
  ['source changed', draft => {draft.target_commitish = 'c'.repeat(40);}],
  ['marked as prerelease', draft => {draft.prerelease = true;}],
]) {
  test(`publication rechecks staged distribution after the last upload: ${scenario}`, async t => {
    const {state, args} = fixture(t);
    const repos = args.github.rest.repos;
    const upload = repos.uploadReleaseAsset;
    repos.uploadReleaseAsset = async options => {
      const result = await upload(options);
      if (options.name === SBOM + '.sha256') change(state.release);
      return result;
    };
    await assert.rejects(publish(args), /draft changed|staged asset/i);
    assert.equal(state.publications, 0);
    assert.equal(state.dispatches, 0);
  });
}

test('retry finds required assets beyond the embedded list and retains unrelated release files', async t => {
  const {state, args} = fixture(t);
  await publish(args);
  const required = [...state.release.assets];
  const additional = Array.from({length: 100}, (_, i) => ({id: 1000 + i, name: `additional-${i}`, state: 'uploaded'}));
  state.release.assets = [...additional, ...required];
  state.release.draft = true;
  const repos = args.github.rest.repos;
  const summary = {...state.release, assets: additional};
  repos.getReleaseByTag = async () => ({data: summary});
  repos.listReleases = async () => ({data: [summary]});
  await publish(args);
  assert.equal(state.uploads, 5);
  assert.deepEqual(state.release.assets, [...additional, ...required]);
  assert.equal(state.publications, 2);
});

test('a failed promotion response cannot dispatch tagged images', async t => {
  const {state, args} = fixture(t);
  args.github.rest.repos.updateRelease = async () => ({data: state.release});
  await assert.rejects(publish(args), /was not published/);
  assert.equal(state.dispatches, 0);
});

test('SBOM drift, even at the same size, stops publication before tag creation', async t => {
  const {state, args} = fixture(t);
  const file = path.join(args.root, SBOM);
  const bytes = fs.readFileSync(file);
  bytes[bytes.length - 1] ^= 1;
  fs.writeFileSync(file, bytes);
  await assert.rejects(publish(args), /SBOM does not match/);
  assert.equal(state.ref, null);
  assert.equal(state.uploads, 0);
});

test('an invalid SBOM checksum never creates a tag or release', async t => {
  const {state, args} = fixture(t);
  fs.writeFileSync(path.join(args.root, SBOM + '.sha256'), `${'0'.repeat(64)}  ${SBOM}\n`);
  await assert.rejects(publish(args), /Invalid SBOM checksum/);
  assert.equal(state.ref, null);
  assert.equal(state.release, null);
  assert.equal(state.uploads, 0);
});

test('the detached manifest cannot select an unrelated SBOM file', async t => {
  const {state, args} = fixture(t);
  const file = path.join(args.root, MANIFEST);
  const manifest = JSON.parse(fs.readFileSync(file, 'utf8'));
  manifest.sbom.name = '../unrelated.json';
  fs.writeFileSync(file, JSON.stringify(manifest));
  await assert.rejects(publish(args), /invalid SBOM name/);
  assert.equal(state.ref, null);
});
test('a tag that is not visible right after creation is read again (v28.84.0)', async t => {
  const {state,args} = fixture(t);
  let hidden = 1;
  const create = args.github.rest.git.createRef, read = args.github.rest.git.getRef;
  args.github.rest.git.createRef = async a => {await create(a); hidden = 1;};
  args.github.rest.git.getRef = async a => {if (state.ref && hidden-- > 0) throw notFound(); return read(a);};
  await publish(args);
  assert.equal(state.publications,1);assert.equal(state.ref.sha,SHA);
});

test('publish the exact PASS inventory and SHA, reject stale evidence before creating a tag', async t => {
  const {state, args} = fixture(t);
  args.inventoryPath = path.join(args.root, 'pass.json');
  const inventory = {candidate_commit: SHA, candidate_pass: 1, declared_pass: {'REQ-QA-0001': ['proof']},
    evidence_urls: {proof: 'https://github.com/test/shop/blob/' + SHA + '/proof'}};
  for (const change of [{candidate_commit: 'b'.repeat(40)}, {candidate_pass: 2}, {evidence_urls: {}}]) {
    fs.writeFileSync(args.inventoryPath, JSON.stringify({...inventory, ...change}));
    await assert.rejects(publish(args), /PASS inventory/);
    assert.equal(state.ref, null);
  }
  const notes = 'Release notes\n\nFor rollback, use v28.33.0.\n';
  fs.writeFileSync(path.join(args.root, 'notes.md'), notes);
  fs.writeFileSync(args.inventoryPath, JSON.stringify(inventory));
  await publish(args);
  assert.equal(state.uploads, 6);
  assert.ok(state.release.body.includes(SHA));
  const [header, suffix] = state.release.body.split(notes);
  assert.equal(suffix, '');
  const base = 'https://github.com/test/shop/releases/download/' + TAG + '/';
  for (const file of [ARTIFACT, ARTIFACT + '.sha256', MANIFEST, SBOM, 'pass-' + TAG + '.json'])
    assert.ok(header.includes('](' + base + file + ')'), file);
  assert.ok(header.includes(digest(fs.readFileSync(path.join(args.root, ARTIFACT))).slice(7)));
  assert.ok(header.includes('BRANCH=' + TAG));
  assert.ok(header.includes('RELEASE_TAG=' + TAG));
  assert.ok(!header.includes('v28.33.0'));
  assert.ok(state.release.assets.some(asset => asset.name === 'pass-' + TAG + '.json' &&
    asset.digest === digest(JSON.stringify(inventory))));
});
