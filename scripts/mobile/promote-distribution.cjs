'use strict';

const {createHash} = require('node:crypto');
const {execFileSync} = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {assetsByName} = require('../publish-github-release.cjs');
const {commitForTag} = require('./distribution-assets.cjs');

const apps = [
  ['corgi-lusi-android', 'vpn-shop'], ['corgi-lusi-android-admin', 'lucy-admin'], ['corgi-lusi-client', 'vpn-client'],
];
const statusName = 'mobile-production-status.json';
const required = [statusName, ...apps.flatMap(([name]) => [name + '.json', name + '.apk', name + '.apk.sha256'])];
const publicUrl = (repo, tag, name) => `https://github.com/${repo.owner}/${repo.repo}/releases/download/${tag}/${name}`;
function sourceFiles(tag) {
  const base = 'remnawave_vpn_shop_' + tag.replaceAll('.', '_');
  const archive = base + '_full_release.zip', sbom = base + '_sbom.cdx.json';
  return [base + '_full_release_manifest.json', archive, archive + '.sha256', sbom, sbom + '.sha256'];
}

function version(tag) {
  if (!/^v(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$/.test(tag)) throw Error('Expected a stable distribution: ' + tag);
  return tag.slice(1).split('.').map(BigInt);
}
function newer(tag, previous) {
  const left = version(tag), right = version(previous);
  for (let i = 0; i < left.length; i++) if (left[i] !== right[i]) return left[i] > right[i];
  return false;
}
async function optional(request) {
  try { return (await request).data; } catch (error) { if (error.status !== 404) throw error; }
}

function promotionReceipt(runId, release) {
  if (!Number.isSafeInteger(runId) || runId < 1) throw Error('Expected a GitHub Actions run ID');
  return `<!-- distribution-promotion run=${runId} release=${release.id} tag=${release.tag_name} sha=${release.target_commitish} -->`;
}

async function candidate({github, context, core, requestedTag, runAttempt = process.env.GITHUB_RUN_ATTEMPT}) {
  const repo = context.repo, api = github.rest.repos;
  const previous = await optional(api.getLatestRelease(repo));
  // A rerun retains its run ID. Recover the deployment output if the original run stopped after switching latest.
  if (Number(runAttempt) > 1 && previous && !previous.draft && !previous.prerelease &&
      (!requestedTag || requestedTag === previous.tag_name) &&
      previous.body?.split('\n').includes(promotionReceipt(context.runId, previous))) {
    version(previous.tag_name);
    const sha = await commitForTag(github, repo, previous.tag_name);
    if (sha !== previous.target_commitish) throw Error('Promoted distribution source changed: ' + previous.tag_name);
    return {tag: previous.tag_name, sha, release: previous, alreadyPromoted: true};
  }
  const head = (await api.getBranch({...repo, branch: 'main'})).data.commit.sha;
  const file = (await api.getContent({...repo, path: 'release-manifest.template.json', ref: head})).data;
  const tag = JSON.parse(Buffer.from(file.content, 'base64')).distribution_tag;
  version(tag);
  if (requestedTag && tag !== requestedTag) throw Error('Requested tag is not the configured distribution: ' + requestedTag);
  if (previous && !newer(tag, previous.tag_name)) {
    core.info('No newer distribution than ' + previous.tag_name);
    return;
  }
  const release = await optional(api.getReleaseByTag({...repo, tag}));
  if (!release || release.draft) {
    if (requestedTag) throw Error('Source release is not public: ' + tag);
    core.info('Waiting for the public source release ' + tag);
    return;
  }
  const sha = await commitForTag(github, repo, tag);
  if (release.prerelease || release.tag_name !== tag || release.target_commitish !== sha) throw Error('Distribution source changed: ' + tag);
  const assets = await assetsByName(github, repo, release.id);
  const names = [...sourceFiles(tag), ...required];
  const missing = names.filter(name => !assets.has(name));
  if (missing.length) {
    const message = tag + ' is waiting for ' + missing.join(', ');
    if (requestedTag) throw Error(message);
    core.info(message);
    return;
  }
  return {tag, sha, release, previous, assets, names};
}

// Anonymous tagged URLs remain independent of /latest while the new source release is staged.
async function readPublic(repo, tag, asset, request, {destination, verifyOnly = false} = {}) {
  const collectText = !destination && !verifyOnly;
  if (asset.state !== 'uploaded' || !Number.isSafeInteger(asset.size) || asset.size <= 0 ||
      !/^sha256:[a-f0-9]{64}$/.test(asset.digest) || (collectText && asset.size > 32768)) throw Error('Invalid asset: ' + asset.name);
  const response = await request(publicUrl(repo, tag, asset.name), {signal: AbortSignal.timeout(240000)});
  if (!response.ok || !response.body) throw Error(`Public download ${asset.name}: HTTP ${response.status}`);
  const output = destination && await fs.promises.open(destination, 'wx');
  const hash = createHash('sha256'), chunks = [];
  let size = 0;
  try {
    for await (const chunk of response.body) {
      size += chunk.byteLength;
      if (size > asset.size) throw Error('Oversized download: ' + asset.name);
      hash.update(chunk);
      if (output) await output.writeFile(chunk);
      else if (collectText) chunks.push(chunk);
    }
  } finally {
    if (output) await output.close();
  }
  if (size !== asset.size || 'sha256:' + hash.digest('hex') !== asset.digest) throw Error('Public bytes differ: ' + asset.name);
  if (collectText) return Buffer.concat(chunks).toString('utf8');
}

function verifyApk(file, project, update, sourceDir) {
  const gradle = path.join(sourceDir, 'apps', project, 'android/app/build.gradle.kts');
  const code = execFileSync('python3', ['scripts/mobile/check-apk-version.py', gradle, file], {encoding:'utf8'}).trim();
  const manifestVersion = fs.readFileSync(gradle, 'utf8').match(/^\s*versionName\s*=\s*"([\d.]+)"[ \t]*$/m);
  if (Number(code) !== update.versionCode || manifestVersion?.[1] !== update.versionName) throw Error('Feed version differs from APK: ' + project);
  const report = execFileSync(path.join(process.env.ANDROID_HOME, 'build-tools/35.0.0/apksigner'),
    ['verify', '--verbose', '--print-certs', file]);
  const signer = execFileSync('python3', ['scripts/mobile/apk-signer-digest.py'], {input: report, encoding:'utf8'}).trim();
  const pins = fs.readFileSync(path.join(sourceDir, 'mobile/android-signing-cert.sha256'), 'utf8').match(/^[a-f0-9]{64}$/gm);
  if (pins?.length !== 1 || signer !== pins[0]) throw Error('Unexpected release signer: ' + project);
}

async function promote({github, context, core, expected, sourceDir, runAttempt, request = fetch, checkApk = verifyApk}) {
  const args = {github, context, core, requestedTag: expected.tag, runAttempt};
  const initial = await candidate(args);
  if (!initial) return;
  const {tag, sha, release, previous, assets} = initial;
  if (sha !== expected.sha || String(release.id) !== String(expected.id)) throw Error('Selected distribution changed');
  if (initial.alreadyPromoted) {
    core.info('Resuming deployment of ' + tag + ' promoted by this workflow run');
    return true;
  }
  const repo = context.repo, publicFile = name => readPublic(repo, tag, assets.get(name), request);
  const [manifestName, archive, archiveSum, sbom, sbomSum] = sourceFiles(tag);
  const source = JSON.parse(await publicFile(manifestName));
  for (const [name, sum, sha256] of [[archive, archiveSum, source.sha256], [sbom, sbomSum, source.sbom?.sha256]]) {
    const asset = assets.get(name);
    if (asset.state !== 'uploaded' || asset.size <= 0 || !/^[a-f0-9]{64}$/.test(sha256) ||
        asset.digest !== 'sha256:' + sha256 || await publicFile(sum) !== sha256 + '  ' + name + '\n') throw Error('Invalid source asset: ' + name);
  }
  if (source.commit !== sha || source.distribution_tag !== tag || source.artifact !== archive ||
      source.sbom.name !== sbom || source.sbom.size !== assets.get(sbom).size) throw Error('Source manifest does not match the release');
  // Check the anonymous download path as well as GitHub metadata without buffering the archive.
  for (const name of [archive, sbom]) {
    await readPublic(repo, tag, assets.get(name), request, {verifyOnly: true});
    core.info('Verified public download: ' + name);
  }
  const status = JSON.parse(await publicFile(statusName));
  if (status.source_commit !== sha || status.android !== 'signed' || !['signed', 'blocked_missing_apple_identity'].includes(status.ios))
    throw Error('Production status does not match the signed distribution');
  const previousAssets = previous && await assetsByName(github, repo, previous.id);
  const dir = await fs.promises.mkdtemp(path.join(os.tmpdir(), 'corgi-promotion-'));
  try {
    for (const [stem, project] of apps) {
      const apk = stem + '.apk', json = stem + '.json', bytes = assets.get(apk);
      const update = JSON.parse(await publicFile(json));
      if (!Number.isSafeInteger(update.versionCode) || update.versionCode <= 0 || !/^\d+\.\d+\.\d+$/.test(update.versionName) ||
          update.sha256 !== bytes.digest.slice(7) || update.apk !== publicUrl(repo, tag, apk) ||
          (project !== 'vpn-client' && update.versionName !== status.version)) throw Error('Invalid installed feed: ' + json);
      if (previousAssets) {
        if (!previousAssets.has(json)) throw Error('Previous installed feed missing: ' + json);
        const old = JSON.parse(await readPublic(repo, previous.tag_name, previousAssets.get(json), request));
        if (!Number.isSafeInteger(old.versionCode) || old.versionCode > update.versionCode ||
            (old.versionCode === update.versionCode && old.versionName !== update.versionName)) throw Error('Installed version regresses: ' + json);
      }
      if (await publicFile(apk + '.sha256') !== update.sha256 + '  ' + apk + '\n') throw Error('Invalid public checksum: ' + apk);
      const local = path.join(dir, apk);
      await readPublic(repo, tag, bytes, request, {destination: local});
      await checkApk(local, project, update, sourceDir);
      core.info(`${apk}: ${update.versionName} (${update.versionCode}), ${update.sha256}`);
    }
  } finally {
    await fs.promises.rm(dir, {recursive: true, force: true});
  }
  const fresh = await candidate(args);
  if (!fresh) return;
  if (fresh.sha !== sha || fresh.release.id !== release.id || fresh.previous?.id !== previous?.id ||
      initial.names.some(name => fresh.assets.get(name).id !== assets.get(name).id ||
        fresh.assets.get(name).digest !== assets.get(name).digest)) throw Error('Release or verified assets changed before promotion');
  if (previousAssets) {
    const feeds = await assetsByName(github, repo, previous.id);
    if (apps.some(([stem]) => {
      const name = stem + '.json', before = previousAssets.get(name), now = feeds.get(name);
      return !now || now.id !== before.id || now.digest !== before.digest;
    })) throw Error('Previous installed feeds changed during verification; retry promotion');
  }
  const marker = '\n<!-- mobile-production-status -->';
  const body = (fresh.release.body || '').split(marker)[0] + marker +
    `\n\nMobile ${status.version}: Android **${status.android}**, iOS **${status.ios}**.\n` +
    promotionReceipt(context.runId, fresh.release) + '\n';
  await github.rest.repos.updateRelease({...repo, release_id: release.id, body, make_latest: 'true'});
  const latest = (await github.rest.repos.getLatestRelease(repo)).data;
  if (latest.id !== release.id || latest.tag_name !== tag) throw Error('GitHub did not confirm latest ' + tag);
  return true;
}
module.exports = {candidate, newer, promote, verifyApk};
