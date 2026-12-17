'use strict';
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const {findReleaseIncludingDraft} = require('./github-release-lookup.cjs');
const digest = data => 'sha256:' + crypto.createHash('sha256').update(data).digest('hex');
const missing = error => error && error.status === 404;

async function assetsByName(github, repo, releaseId) {
  const assets = new Map();
  for (let page = 1; ; page++) {
    const {data} = await github.rest.repos.listReleaseAssets({...repo, release_id: releaseId, per_page: 100, page});
    for (const asset of data) {
      if (assets.has(asset.name)) throw new Error('Duplicate release asset: ' + asset.name);
      assets.set(asset.name, asset);
    }
    if (data.length < 100) return assets;
  }
}

function matchesFile(asset, file) {
  return asset?.state === 'uploaded' && asset.size === file.data.length && asset.digest === file.digest;
}

// On a GitHub Release, relative paths resolve from the tag, not the notes directory.
function pinDocumentLinks(notes, root, notesPath, repo, sha) {
  const url = `https://github.com/${repo.owner}/${repo.repo}/blob/${sha}/`;
  return notes.replace(/\]\(([\w./-]+\.md)(#[^\s)]*)?\)/gi, (match, file, anchor = '') => {
    if (file.startsWith('/')) return match;
    const target = path.resolve(path.dirname(notesPath), file);
    if (!target.startsWith(path.resolve(root) + path.sep) || !fs.statSync(target, {throwIfNoEntry: false})?.isFile())
      throw new Error('Invalid release documentation link: ' + file);
    return '](' + url + path.relative(root, target).split(path.sep).join('/') + anchor + ')';
  });
}

async function publish({github, context, core, root = process.cwd(), inventoryPath}) {
  const repo = {owner: context.repo.owner, repo: context.repo.repo};
  const sha = context.payload.workflow_run.head_sha;
  const template = JSON.parse(fs.readFileSync(path.join(root, 'release-manifest.template.json'), 'utf8'));
  const tag = template.distribution_tag;
  if (!/^v\d+\.\d+\.\d+$/.test(tag)) throw new Error('Invalid distribution tag');
  const artifact = `remnawave_vpn_shop_${tag.replaceAll('.', '_')}_full_release.zip`;
  const detached = artifact.replace(/\.zip$/, '_manifest.json');
  if (template.artifact !== artifact || template.detached_manifest !== detached) throw new Error('Invalid artifact names');
  const names = [artifact, artifact + '.sha256', detached];
  const files = names.map(name => ({name, data: fs.readFileSync(path.join(root, name))}));
  const manifest = JSON.parse(files[2].data.toString('utf8'));
  if (manifest.commit !== sha || manifest.distribution_tag !== tag ||
      manifest.sha256 !== digest(files[0].data).slice(7)) throw new Error('Detached manifest does not match the release commit and archive');
  if (files[1].data.toString('utf8').trim() !== `${manifest.sha256}  ${artifact}`) throw new Error('Invalid checksum file');
  const sbomName = artifact.replace(/_full_release\.zip$/, '_sbom.cdx.json');
  if (manifest.sbom?.name !== sbomName) throw new Error('Missing or invalid SBOM name in detached manifest');
  const sbom = fs.readFileSync(path.join(root, sbomName));
  if (!sbom.length || manifest.sbom.size !== sbom.length || manifest.sbom.sha256 !== digest(sbom).slice(7))
    throw new Error('SBOM does not match the detached manifest');
  const document = JSON.parse(sbom.toString('utf8'));
  if (document.bomFormat !== 'CycloneDX' || document.specVersion !== '1.7' ||
      document.metadata?.component?.version !== sha || !Array.isArray(document.components) ||
      !Array.isArray(document.dependencies)) throw new Error('Invalid release CycloneDX SBOM');
  const sbomChecksum = fs.readFileSync(path.join(root, sbomName + '.sha256'));
  if (sbomChecksum.toString('utf8').trim() !== `${manifest.sbom.sha256}  ${sbomName}`)
    throw new Error('Invalid SBOM checksum file');
  files.push({name: sbomName, data: sbom}, {name: sbomName + '.sha256', data: sbomChecksum});
  const contentTypes = {[artifact]: 'application/zip', [detached]: 'application/json', [sbomName]: 'application/vnd.cyclonedx+json'};
  const main = async () => (await github.rest.repos.getBranch({...repo, branch: 'main'})).data.commit.sha;
  if (await main() !== sha) throw new Error('Verified commit is no longer current main');
  const notesPath = path.resolve(root, template.release_notes);
  if (!notesPath.startsWith(path.resolve(root) + path.sep)) throw new Error('Release notes path escapes checkout');
  let body = pinDocumentLinks(fs.readFileSync(notesPath, 'utf8'), root, notesPath, repo, sha);
  if (inventoryPath) {
    const data = fs.readFileSync(inventoryPath);
    const inventory = JSON.parse(data);
    const records = Object.values(inventory.declared_pass || {});
    if (inventory.candidate_commit !== sha || !records.length || records.length !== inventory.candidate_pass ||
        records.some(refs => !Array.isArray(refs) || !refs.length ||
          refs.some(ref => !inventory.evidence_urls?.[ref]?.includes('/' + sha + '/'))))
      throw new Error('Invalid PASS inventory for verified commit');
    const name = 'pass-' + tag + '.json';
    files.push({name, data});
    contentTypes[name] = 'application/json';
    const url = 'https://github.com/' + repo.owner + '/' + repo.repo;
    const download = url + '/releases/download/' + tag + '/';
    // Keep the committed notes verbatim below the verified links, including any pre-publication guidance.
    body = [
      '**[Скачать серверный архив ' + tag + '](' + download + artifact + ')** · ' +
        '[SHA-256](' + download + artifact + '.sha256) · [Манифест](' + download + detached + ')',
      'SHA-256 архива — `' + manifest.sha256 + '`.',
      'Для установки этой версии укажите `BRANCH=' + tag + '`, для обновления — `RELEASE_TAG=' + tag + '`.',
      'Коммит выпуска [' + sha + '](' + url + '/commit/' + sha + ') · ' +
        '[Все ' + records.length + ' PASS и доказательства](' + download + name + ')',
      'Ниже приведены заметки на момент сборки. Рекомендации до публикации относятся к периоду проверки кандидата.',
      body
    ].join('\n\n');
  }
  function verifyDraft(draft) {
    if (!draft.draft || draft.prerelease || draft.tag_name !== tag || draft.target_commitish !== sha ||
        draft.name !== template.release_title || draft.body !== body)
      throw new Error('Distribution draft changed; check the release title, notes, tag and commit');
  }
  const tagRef = async () => (await github.rest.git.getRef({...repo, ref: `tags/${tag}`})).data.object;
  let release = await findReleaseIncludingDraft(github, repo, tag);
  if (release?.draft && release.target_commitish !== sha) throw new Error('Existing draft belongs to another commit');
  if (release?.prerelease) throw new Error('A prerelease already uses this distribution tag');
  if (release?.draft) verifyDraft(release);
  let ref;
  try { ref = await tagRef(); } catch (error) {
    if (!missing(error)) throw error;
    if (release && !release.draft) throw new Error('Published release is missing its tag; refusing to recreate it');
    await github.rest.git.createRef({...repo, ref: `refs/tags/${tag}`, sha});
    // A tag just created is not always visible to the next read (v28.84.0 failed with 404 here): ask again a few times.
    for (let attempt = 1; ; attempt++) {
      try { ref = await tagRef(); break; } catch (again) {
        if (!missing(again) || attempt >= 6) throw again;
        await new Promise(resolve => setTimeout(resolve, 2000 * attempt));
      }
    }
  }
  if (ref.type !== 'commit') throw new Error('Existing tag does not point directly to a commit');
  if (ref.sha !== sha) {
    if (release && !release.draft) {
      core.info(`Release ${tag} is already published from ${ref.sha}; skipping maintenance commit ${sha}`);
      return release;
    }
    throw new Error('Existing tag belongs to another commit');
  }
  if (!release) release = (await github.rest.repos.createRelease({
    ...repo, tag_name: tag, target_commitish: sha, name: template.release_title,
    body, draft: true, prerelease: false, make_latest: 'false'
  })).data;
  const before = await assetsByName(github, repo, release.id);
  for (const file of files) {
    file.digest = digest(file.data);
    const existing = before.get(file.name);
    if (existing) {
      if (!matchesFile(existing, file))
        throw new Error(`Existing asset differs; refusing to replace ${file.name}`);
      continue;
    }
    if (!release.draft) throw new Error(`Published release is missing ${file.name}`);
    const uploaded = (await github.rest.repos.uploadReleaseAsset({
      ...repo, release_id: release.id, name: file.name, data: file.data,
      headers: {'content-type': contentTypes[file.name] || 'text/plain',
        'content-length': file.data.length}
    })).data;
    if (!matchesFile(uploaded, file))
      throw new Error(`Uploaded asset verification failed: ${file.name}`);
  }
  if (release.draft) {
    const live = (await github.rest.repos.getRelease({...repo, release_id: release.id})).data;
    verifyDraft(live);
    const staged = await assetsByName(github, repo, release.id);
    for (const file of files) {
      if (!matchesFile(staged.get(file.name), file)) throw new Error('Missing or mismatching staged asset: ' + file.name);
    }
  }
  ref = await tagRef();
  if (ref.type !== 'commit' || ref.sha !== sha || await main() !== sha)
    throw new Error('Main or tag moved during publication; release remains draft');
  if (release.draft) {
    release = (await github.rest.repos.updateRelease({
      ...repo, release_id: release.id, draft: false, make_latest: 'false'
    })).data;
    if (release.draft || release.prerelease || release.tag_name !== tag || release.target_commitish !== sha)
      throw new Error('Distribution release was not published from the verified commit');
  }
  const runs = (await github.rest.actions.listWorkflowRuns({...repo, workflow_id: 'docker.yml', head_sha: sha, per_page: 100})).data.workflow_runs;
  if (!runs.some(run => run.head_branch === tag &&
      (['queued', 'in_progress'].includes(run.status) || run.conclusion === 'success'))) {
    // GITHUB_TOKEN-created tags do not trigger push workflows; dispatch explicitly.
    await github.rest.actions.createWorkflowDispatch({...repo, workflow_id: 'docker.yml', ref: tag});
  }
  core.info(`Published ${release.html_url}`);
  return release;
}
module.exports = {assetsByName, publish};
