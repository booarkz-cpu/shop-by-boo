import json

import pytest

from scripts.audit.check_closed_issue_archive import compare


def test_detects_edited_text_and_new_issues_without_echoing_bodies(tmp_path):
    issue = {"number": 45, "state": "closed", "state_reason": "completed", "title": "Closed",
             "closed_at": "2026-12-01T10:00:00Z", "comments": 1, "body": "- [x] Acceptance"}
    issue.update(created_at="2026-11-30T12:00:00Z", user={"id": 20}, html_url="https://github.com/booarkz-cpu/shop-by-boo/issues/45")
    comment = {"id": 100, "body": "Original discussion", "user": {"id": 21},
               "html_url": issue["html_url"] + "#issuecomment-100", "created_at": issue["created_at"],
               "updated_at": issue["closed_at"]}
    (tmp_path / "45.json").write_text(json.dumps({**issue, "discussion": [comment]}))
    readme = tmp_path / "README.md"
    readme.write_text("| [#45](https://github.com/booarkz-cpu/shop-by-boo/issues/45) | Closed | [45.json](45.json) |\n## Применимость к следующему выпуску\n| #45 | Проверить на стенде |\n")
    rows = {"issues": [issue, {"number": 46, "pull_request": {}}], "issues/45/comments": [comment]}

    def pages(resource, query=""):
        return iter(rows[resource])

    assert compare(tmp_path, pages) == (1, 1, [])
    rows["issues"] = [{**issue, "body": "- [ ] Changed criterion"}, {**issue, "number": 47}]
    rows["issues/45/comments"] = [{**comment, "body": "Edited text"}]
    readme.write_text("| [#45](https://github.com/booarkz-cpu/shop-by-boo/issues/45) | Closed | [45.json](45.json) |\n## Применимость к следующему выпуску\n| #450 | Проверить на стенде |\n")
    _, _, errors = compare(tmp_path, pages)
    assert errors == ["#45: changed body", "#45: missing release applicability row",
                      "#45: discussion differs", "#47: missing snapshot"]


def test_discussion_pagination_keeps_the_last_comment(monkeypatch):
    from io import BytesIO
    from scripts.audit.check_closed_issue_archive import github_pages

    calls = []

    def respond(request, timeout):
        calls.append(request.full_url)
        data = list(range(100)) if len(calls) == 1 else [100]
        return BytesIO(json.dumps(data).encode())

    monkeypatch.setattr("urllib.request.urlopen", respond)
    assert list(github_pages("issues/45/comments")) == list(range(101))
    assert [url.split("?")[1] for url in calls] == ["per_page=100&page=1", "per_page=100&page=2"]


def test_index_links_must_point_to_their_own_snapshot(tmp_path):
    issues = []
    for number in (45, 46):
        issue = {"number": number, "state": "closed", "state_reason": "completed", "title": "Closed",
                 "closed_at": "2026-12-01T10:00:00Z", "comments": 0, "body": ""}
        issue.update(created_at=issue["closed_at"], user=None,
                     html_url=f"https://github.com/booarkz-cpu/shop-by-boo/issues/{number}")
        issues.append(issue)
        (tmp_path / f"{number}.json").write_text(json.dumps({**issue, "discussion": []}))
    rows = [
        f"| [#{n}](https://github.com/booarkz-cpu/shop-by-boo/issues/{n}) | Closed | [{n}.json]({other}.json) |"
        for n, other in ((45, 46), (46, 45))
    ]
    rows += ["## Применимость к следующему выпуску", "| #45, #46 | Проверить |"]
    (tmp_path / "README.md").write_text("\n".join(rows))
    _, _, errors = compare(tmp_path, lambda resource, query="": iter(issues))
    assert errors == ["#45: missing index link", "#46: missing index link"]


@pytest.mark.parametrize("patch", [
    {"user": {"id": 22}}, {"created_at": "later"}, {"updated_at": "later"},
    {"html_url": "https://example.test/other"},
])
def test_discussion_preserves_attribution_and_timestamps(tmp_path, patch):
    url = "https://github.com/booarkz-cpu/shop-by-boo/issues/45"
    issue = dict(number=45, title="Example", body="", state="closed", state_reason="completed",
                 created_at="2026-11-30T09:00:00Z", closed_at="2026-12-01T10:00:00Z",
                 comments=1, html_url=url, user={"id": 20, "login": "new-login"})
    comment = dict(id=100, body="Unchanged", html_url=url + "#issuecomment-100",
                   created_at=issue["created_at"], updated_at=issue["closed_at"], user=None)
    snapshot = {**issue, "user": {"id": 20, "login": "old-login"}, "discussion": [comment]}
    (tmp_path / "45.json").write_text(json.dumps(snapshot))
    (tmp_path / "README.md").write_text(
        f"| [#45]({url}) | [45.json](45.json) |\n## Применимость к следующему выпуску\n| #45 | Проверить |")
    rows = {"issues": [issue], "issues/45/comments": [comment]}
    def pages(resource, query=""):
        return iter(rows[resource])
    assert compare(tmp_path, pages) == (1, 1, [])
    rows["issues/45/comments"] = [{**comment, **patch}]
    assert compare(tmp_path, pages) == (1, 1, ["#45: discussion differs"])
