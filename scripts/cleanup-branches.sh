#!/usr/bin/env bash
# Preview by default. --apply deletes only a verified merged tip without an open PR.
set -euo pipefail

apply=0
case "$#:${1:-}" in
  0:) ;;
  1:--apply) apply=1 ;;
  *) echo 'Usage: cleanup-branches.sh [--apply]' >&2; exit 2 ;;
esac
remote="${REMOTE:-origin}"
repo="${REPO:-$(git remote get-url "$remote" | sed -E 's#(\.git)?$##; s#^.*github\.com[:/]##')}"

open_pr_branches() {
  gh api "repos/$repo/pulls?state=open&per_page=100" --paginate --jq '.[] | .head.ref, .base.ref'
}

git fetch --quiet --no-tags --prune "$remote" "+refs/heads/*:refs/remotes/$remote/*"
main=$(git rev-parse --verify "refs/remotes/$remote/main^{commit}")
branches=$(git for-each-ref --format='%(refname) %(objectname)' "refs/remotes/$remote")
protected=$(open_pr_branches)
count=0
while read -r ref sha; do
  branch="${ref#refs/remotes/$remote/}"
  case "$branch" in
    HEAD|main) continue ;;
    mobile-updates) echo "keep     $branch (mobile update channel)"; continue ;;
    automation/dependabot-queue) echo "keep     $branch (Dependabot queue)"; continue ;;
  esac
  if grep -Fxq -- "$branch" <<< "$protected"; then
    echo "keep     $branch (open PR)"
    continue
  fi
  if ! git merge-base --is-ancestor "$sha" "$main"; then
    echo "keep     $branch (merge into main not confirmed)"
    continue
  fi
  if ((apply)); then
    protected=$(open_pr_branches)
    if grep -Fxq -- "$branch" <<< "$protected"; then
      echo "keep     $branch (open PR)"
      continue
    fi
    # Compare-and-delete: a concurrent push to this branch must survive.
    git push --quiet --force-with-lease="refs/heads/$branch:$sha" "$remote" ":refs/heads/$branch"
    echo "deleted  $branch $sha"
  else
    echo "candidate $branch $sha"
  fi
  count=$((count + 1))
done <<< "$branches"
echo "Merged branches selected: $count"
