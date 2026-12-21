"""Real file fixtures exercise the release contract without publishing or changing a release."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from scripts.audit.check_release_changelog import COLUMNS, release_section, table_rows, validate  # noqa: E402

HEADER = "| " + " | ".join(COLUMNS) + " |\n| " + " | ".join(["---"] * 6) + " |\n"
ROW = ("Кабинет", "Исправлена выгрузка данных", "Ранее выгрузка не включала сведения о сессиях. Теперь владелец получает метаданные собственных сессий.",
       "Новые действия пользователя не требуются.", "Регрессии выгрузки и границ доступа проходят в CI.",
       "[PR #372](https://github.com/booarkz-cpu/shop-by-boo/pull/372)")


def table(row=ROW):
    return HEADER + "| " + " | ".join(row) + " |\n"


def write_release(root, *, tag="v28.162.0", changelog=None, notes=None):
    (root / "release-manifest.template.json").write_text(
        json.dumps({"distribution_tag": tag, "release_notes": "notes.md"}), encoding="utf-8")
    sections = "\n".join("## " + section + "\n\nОписано отдельно.\n" for section in
                         ("Ломающие изменения", "Миграции", "Откат", "Известные ограничения", "Чем проверено"))
    (root / "notes.md").write_text(notes if notes is not None else f"# {tag}\n\n{table()}\n{sections}", encoding="utf-8")
    (root / "CHANGELOG.md").write_text(changelog if changelog is not None else f"# {tag}\n\n{table()}", encoding="utf-8")


def test_new_release_requires_a_detailed_matching_table(tmp_path):
    write_release(tmp_path)
    assert "structure OK" in validate(tmp_path)
    write_release(tmp_path, changelog="# v28.162.0\n\n- Краткая строка без таблицы.\n")
    with pytest.raises(ValueError, match="table is required"):
        validate(tmp_path)


@pytest.mark.parametrize("index,value", [(0, "—"), (1, "TODO подробнее"), (2, "Кратко"),
                                        (3, ""), (4, "TBD"), (5, "нет ссылки")])
def test_rejects_incomplete_unfinished_and_untraceable_rows(index, value):
    row = list(ROW)
    row[index] = value
    with pytest.raises(ValueError):
        table_rows(table(row), "fixture")


def test_mismatch_between_changelog_and_release_notes_is_an_error(tmp_path):
    changed = list(ROW)
    changed[3] = "После обновления пользователю требуется повторно открыть кабинет."
    write_release(tmp_path, changelog="# v28.162.0\n\n" + table(changed))
    with pytest.raises(ValueError, match="same ordered"):
        validate(tmp_path)


@pytest.mark.parametrize("guidance", [
    "## Приёмка кандидата",
    "Кандидат включает пакет.",
    "Ссылки на опубликованные файлы остаются в README на версии v29.6.0.",
    "До публикации кандидата скачивайте текущий v29.6.0.",
])
def test_release_notes_reject_obsolete_prepublication_guidance(tmp_path, guidance):
    write_release(tmp_path)
    notes = tmp_path / "notes.md"
    notes.write_text(notes.read_text() + "\n" + guidance + "\n")
    with pytest.raises(ValueError, match="only before publication"):
        validate(tmp_path)


@pytest.mark.parametrize("change", ["archive_link", "sha256", "commit_link", "table", "candidate", "draft", "title", None])
def test_compare_github_latest_with_accepted_notes(tmp_path, change):
    from scripts.audit.check_release_changelog import validate_published_release

    tag = "v28.162.0"
    commit = "a" * 40
    digest = "b" * 64
    repo = "https://github.com/booarkz-cpu/shop-by-boo"
    archive = "remnawave_vpn_shop_v28_162_0_full_release.zip"
    detached = archive.replace(".zip", "_manifest.json")
    names = (archive, archive + ".sha256", detached, archive.replace("_full_release.zip", "_sbom.cdx.json"))
    urls = {name: f"{repo}/releases/download/{tag}/{name}" for name in names}
    write_release(tmp_path, tag=tag)
    manifest_path = tmp_path / "release-manifest.template.json"
    manifest = json.loads(manifest_path.read_text())
    manifest_path.write_text(json.dumps({**manifest, "artifact": archive, "detached_manifest": detached, "release_title": tag}))

    notes = (tmp_path / "notes.md").read_text()
    links = "\n".join(f"[Скачать]({url})" for url in urls.values())
    commit_url = f"{repo}/commit/{commit}"
    body = f"[Коммит]({commit_url})\n{links}\n`{digest}`\n{notes}\nДля отката используйте v28.161.0."
    release = {
        "tag_name": tag, "name": tag, "target_commitish": commit, "draft": False, "prerelease": False, "body": body,
        "assets": [{"name": name, "browser_download_url": url, "digest": "sha256:" + digest}
                   for name, url in urls.items()],
    }
    errors = {
        "archive_link": (urls[archive], urls[archive].replace(tag, "v28.161.0"), "missing current asset"),
        "sha256": (digest, "c" * 64, "archive SHA-256 differs"),
        "commit_link": (commit_url, f"{repo}/commit/{'d' * 40}", "missing link to the published commit"),
        "table": (ROW[1], "Появилось новое действие", "same ordered change rows"),
        "candidate": (notes, notes + "\nДо публикации кандидата скачивайте прошлую версию.", "only before"),
    }
    if change is None:
        assert "archive SHA-256 and commit match" in validate_published_release(tmp_path, release)
    elif change == "draft":
        with pytest.raises(ValueError, match="published distribution"):
            validate_published_release(tmp_path, {**release, "draft": True})
    elif change == "title":
        with pytest.raises(ValueError, match="title differs"):
            validate_published_release(tmp_path, {**release, "name": "Previous release"})
    else:
        original, replacement, match = errors[change]
        with pytest.raises(ValueError, match=match):
            validate_published_release(tmp_path, {**release, "body": body.replace(original, replacement)})


def test_distribution_history_requires_links_for_squashed_prs_and_direct_commits(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True).strip()

    git("init", "--quiet")
    git("config", "user.name", "Release test")
    git("config", "user.email", "release-test@example.com")
    git("commit", "--quiet", "--allow-empty", "-m", "Published baseline")
    git("tag", "v28.161.0")
    git("commit", "--quiet", "--allow-empty", "-m", "Export session metadata (#372)")
    git("commit", "--quiet", "--allow-empty", "-m", "Clarify the installer guide")
    direct = git("rev-parse", "HEAD")

    write_release(tmp_path)
    with pytest.raises(ValueError, match=f"{direct[:12]} Clarify the installer guide"):
        validate(tmp_path, "v28.161.0")

    row = list(ROW)
    row[-1] += f" [Руководство](https://github.com/booarkz-cpu/shop-by-boo/commit/{direct[:12]})"
    linked_table = table(row)
    notes = (tmp_path / "notes.md").read_text().replace(table(), linked_table)
    write_release(tmp_path, notes=notes, changelog=f"# v28.162.0\n\n{linked_table}")
    assert "links cover all 2 first-parent changes" in validate(tmp_path, "v28.161.0")


def test_distribution_history_uses_the_first_parent_and_excludes_pr_internal_commits(tmp_path):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=tmp_path, text=True).strip()

    git("init", "--quiet")
    git("config", "user.name", "Release test")
    git("config", "user.email", "release-test@example.com")
    git("commit", "--quiet", "--allow-empty", "-m", "Published baseline")
    git("tag", "v28.161.0")
    git("switch", "--quiet", "--create", "work")
    git("commit", "--quiet", "--allow-empty", "-m", "Internal implementation")
    git("tag", "v28.162.0")
    git("switch", "--quiet", "-")
    git("merge", "--quiet", "--no-ff", "work", "-m", "Merge pull request #372 from owner/work")

    write_release(tmp_path, tag="v28.163.0")
    assert "links cover all 1 first-parent changes" in validate(tmp_path, "v28.161.0")
    with pytest.raises(ValueError, match="outside the first-parent history"):
        validate(tmp_path, "v28.162.0")


@pytest.mark.parametrize("tag", ["v29.1.0", "v29.2.0", "v29.3.0", "v29.4.0", "v29.5.0", "v29.6.0", "v29.7.0", "v29.8.0"])
def test_distribution_notes_match_changelog(tag):
    from scripts.audit.check_release_changelog import ROOT, validate_notes

    assert "structure OK" in validate_notes(ROOT, tag, f"docs/ru/RELEASE_{tag.upper().replace('.', '_')}.md")


def test_only_the_requested_release_section_is_compared():
    text = "# v28.162.0\n\n" + table() + "\n# v28.161.0\n\n- Исторические заметки.\n"
    assert table_rows(release_section(text, "v28.162.0"), "fixture") == [ROW]
    with pytest.raises(ValueError, match="missing release"):
        release_section(text, "v28.163.0")


def test_preserves_escaped_pipes_and_refuses_duplicate_rows():
    row = list(ROW)
    row[2] += r" Поддерживается A \| B."
    assert table_rows(table(row), "fixture")[0][2].endswith("A | B.")
    with pytest.raises(ValueError, match="duplicate"):
        table_rows(table() + "\n" + table(), "fixture")


def test_existing_published_release_is_not_reformatted(tmp_path):
    write_release(tmp_path, tag="v28.161.0", changelog="История", notes="Исходные заметки")
    assert "preserved" in validate(tmp_path)
    assert (tmp_path / "notes.md").read_text() == "Исходные заметки"


def test_rejects_release_notes_path_outside_checkout(tmp_path):
    write_release(tmp_path)
    (tmp_path / "release-manifest.template.json").write_text(
        json.dumps({"distribution_tag": "v28.162.0", "release_notes": "../outside.md"}), encoding="utf-8")
    with pytest.raises(ValueError, match="escapes"):
        validate(tmp_path)



def test_new_client_version_requires_its_own_release_table(tmp_path):
    from scripts.audit.check_release_changelog import validate_current_client

    path = tmp_path / "apps/vpn-client/android/app/build.gradle.kts"
    path.parent.mkdir(parents=True)
    path.write_text('versionName = "1.10.1"\n', encoding="utf-8")
    assert "preserved" in validate_current_client(tmp_path)
    path.write_text('versionName = "1.10.2"\n', encoding="utf-8")
    with pytest.raises(FileNotFoundError):
        validate_current_client(tmp_path)
    write_release(tmp_path, tag="client-v1.10.2")
    notes = tmp_path / "docs/releases/client-v1.10.2.md"
    notes.parent.mkdir(parents=True)
    notes.write_text((tmp_path / "notes.md").read_text(), encoding="utf-8")
    assert "structure OK" in validate_current_client(tmp_path)
