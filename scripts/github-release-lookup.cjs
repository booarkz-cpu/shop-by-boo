'use strict';

// GitHub's tag endpoint returns published releases. A publisher can also see drafts in the release list.
async function findReleaseIncludingDraft(github, repo, tag) {
  const releases = github.rest.repos;
  let match;
  try {
    match = (await releases.getReleaseByTag({...repo, tag})).data;
    if (!match.draft) return match;
  } catch (error) {
    if (error.status !== 404) throw error;
  }
  for (let page = 1; ; page++) {
    const {data} = await releases.listReleases({...repo, page, per_page: 100});
    for (const release of data) {
      if (release.tag_name !== tag) continue;
      if (match && match.id !== release.id) throw new Error('Multiple releases use tag ' + tag);
      match = release;
    }
    if (data.length < 100) return match;
  }
}

module.exports = {findReleaseIncludingDraft};
