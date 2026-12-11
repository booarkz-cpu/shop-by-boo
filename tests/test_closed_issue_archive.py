import json

from scripts.audit.check_closed_issue_archive import compare


def test_detects_edited_text_and_new_issues_without_echoing_bodies(tmp_path):
    issue = {"number": 45, "state": "closed", "state_reason": "completed", "title": "Closed",
             "closed_at": "2026-12-01T10:00:00Z", "comments": 1, "body": "- [x] Acceptance"}
    comment = {"id": 100, "body": "Original discussion"}
    (tmp_path / "45.json").write_text(json.dumps({**issue, "discussion": [comment]}))
    readme = tmp_path / "README.md"
    readme.write_text("[Issue](45.json)\n## Применимость к следующему выпуску\n| #45 | Проверить на стенде |\n")
    rows = {"issues": [issue, {"number": 46, "pull_request": {}}], "issues/45/comments": [comment]}

    def pages(resource, query=""):
        return iter(rows[resource])

    assert compare(tmp_path, pages) == (1, 1, [])
    rows["issues"] = [{**issue, "body": "- [ ] Changed criterion"}, {**issue, "number": 47}]
    rows["issues/45/comments"] = [{**comment, "body": "Edited text"}]
    readme.write_text("[Issue](45.json)\n## Применимость к следующему выпуску\n| #450 | Проверить на стенде |\n")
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
