"""Compare archived issue descriptions and discussions with the public GitHub repository."""
import json
import re
import sys
import urllib.request
from pathlib import Path

ARCHIVE = Path(__file__).resolve().parents[2] / "docs/tasks/closed"
REPO = "booarkz-cpu/shop-by-boo"
ISSUE_FIELDS = ("number", "title", "body", "state", "state_reason", "closed_at", "created_at", "html_url", "comments")


def author_id(record):
    user = record["user"]
    return None if user is None else user["id"]


def comment_signature(comment):
    return (comment["id"], author_id(comment), comment["html_url"], comment["created_at"],
            comment["updated_at"], comment["body"])


def github_pages(resource, query=""):
    page = 1
    while True:
        url = f"https://api.github.com/repos/{REPO}/{resource}?per_page=100&page={page}{query}"
        request = urllib.request.Request(url, headers={"User-Agent": "shop-by-boo-issue-archive"})
        with urllib.request.urlopen(request, timeout=30) as response:
            rows = json.load(response)
        if not isinstance(rows, list):
            raise ValueError(f"GitHub returned an unexpected response for {resource}")
        yield from rows
        if len(rows) < 100:
            return
        page += 1


def compare(archive, pages=github_pages):
    issues = {i["number"]: i for i in pages("issues", "&state=closed&sort=created&direction=asc") if "pull_request" not in i}
    snapshots = {int(p.stem): json.loads(p.read_bytes()) for p in archive.glob("*.json")}
    errors = []
    comment_count = 0
    readme = (archive / "README.md").read_text(encoding="utf-8")
    index, section, applicability = readme.partition("## Применимость к следующему выпуску")
    index_rows = [line.strip().strip("|").split("|") for line in index.splitlines() if line.startswith("|")]
    index_links = {(cells[0].strip(), cells[-1].strip()) for cells in index_rows}
    for number in sorted(issues.keys() | snapshots.keys()):
        if number not in issues:
            errors.append(f"#{number}: archived issue is no longer listed as closed")
            continue
        if number not in snapshots:
            errors.append(f"#{number}: missing snapshot")
            continue
        issue, snapshot = issues[number], snapshots[number]
        for field in ISSUE_FIELDS:
            if field not in snapshot or snapshot[field] != issue[field]:
                errors.append(f"#{number}: changed {field}")
        if author_id(issue) != author_id(snapshot):
            errors.append(f"#{number}: changed author ID")
        issue_link = f"[#{number}](https://github.com/{REPO}/issues/{number})"
        snapshot_link = f"[{number}.json]({number}.json)"
        if (issue_link, snapshot_link) not in index_links:
            errors.append(f"#{number}: missing index link")
        if not section or not re.search(rf"^\| [^|\n]*#{number}\b[^|\n]*\|[^\S\n]*[^|\s]", applicability, re.M):
            errors.append(f"#{number}: missing release applicability row")
        discussion = list(pages(f"issues/{number}/comments")) if issue["comments"] else []
        comment_count += len(discussion)
        if len(discussion) != issue["comments"]:
            errors.append(f"#{number}: GitHub comment count changed during the read")
        if [comment_signature(c) for c in discussion] != [comment_signature(c) for c in snapshot["discussion"]]:
            errors.append(f"#{number}: discussion differs")
    return len(issues), comment_count, errors


if __name__ == "__main__":
    try:
        count, comments, errors = compare(ARCHIVE)
    except (OSError, ValueError, KeyError) as exc:
        sys.exit(f"Archive verification incomplete: {exc}")
    for error in errors:
        print(error, file=sys.stderr)
    print(f"Closed issues: {count}; comments read: {comments}; differences: {len(errors)}")
    sys.exit(bool(errors))
