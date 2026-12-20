#!/usr/bin/env python3
"""Validate the table contract of new release notes; this is not a grammar or completeness proof."""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# This release was already published before REQ-DOC-0038. Never rewrite its published notes/assets.
LEGACY_TAG = "v28.161.0"
COLUMNS = ("Область", "Изменение и причина", "Подробности", "Влияние и действия", "Проверка", "PR / коммит")
SECTIONS = ("Ломающие изменения", "Миграции", "Откат", "Известные ограничения", "Чем проверено")
SOURCE = re.compile(r"https://github\.com/booarkz-cpu/shop-by-boo/(?:pull/[1-9]\d*|commit/[0-9a-f]{7,40})(?=[\s)#]|$)")
MERGED_PR = re.compile(r"^Merge pull request #([1-9]\d*)\b|\(#([1-9]\d*)\)$")
PLACEHOLDER = re.compile(r"\b(?:TO[D]O|TBD)\b|<[^>]+>|\{\{[^{}]+\}\}|заполнить|уточнить", re.IGNORECASE)
PRE_PUBLICATION = re.compile(
    r"^##\s+Приёмка кандидата\s*$|^Кандидат (?:включает|содержит)\b"
    r"|До публикации кандидата скачивайте|Ссылки на опубликованные файлы остаются в README на версии",
    re.IGNORECASE | re.MULTILINE,
)


def cells(line: str) -> tuple[str, ...]:
    return tuple(value.strip().replace(r"\|", "|")
                 for value in re.split(r"(?<!\\)\|", line.strip().strip("|")))


def release_section(changelog: str, tag: str) -> str:
    match = re.search(rf"^# {re.escape(tag)}\s*$", changelog, re.MULTILINE)
    if not match:
        raise ValueError(f"CHANGELOG.md: missing release heading {tag}")
    end = re.search(r"^# ", changelog[match.end():], re.MULTILINE)
    return changelog[match.end():match.end() + end.start()] if end else changelog[match.end():]


def table_rows(text: str, label: str) -> list[tuple[str, ...]]:
    lines = text.splitlines()
    rows = []
    for index, line in enumerate(lines):
        if not line.strip().startswith("|") or cells(line) != COLUMNS:
            continue
        if index + 1 >= len(lines) or not all(
            re.fullmatch(r":?-{3,}:?", value) for value in cells(lines[index + 1])
        ) or len(cells(lines[index + 1])) != len(COLUMNS):
            raise ValueError(f"{label}: invalid table separator")
        for item in lines[index + 2:]:
            if not item.strip().startswith("|"):
                break
            row = cells(item)
            if len(row) != len(COLUMNS) or any(not value or value in {"—", "-", "…"} for value in row):
                raise ValueError(f"{label}: incomplete table row")
            if any(PLACEHOLDER.search(value) for value in row):
                raise ValueError(f"{label}: unfinished placeholder in table")
            if len(row[1]) < 12 or len(row[2]) < 40 or len(row[3]) < 12 or len(row[4]) < 12:
                raise ValueError(f"{label}: describe the change, impact and verification in detail")
            if not SOURCE.search(row[5]):
                raise ValueError(f"{label}: a repository PR/commit link is required")
            rows.append(row)
    if not rows:
        raise ValueError(f"{label}: detailed change table is required")
    if len(rows) != len(set(rows)):
        raise ValueError(f"{label}: duplicate change rows")
    return rows


def check_history(root: Path, previous_tag: str, rows: list[tuple[str, ...]]) -> int:
    if not re.fullmatch(r"v\d+\.\d+\.\d+", previous_tag):
        raise ValueError("Expected the previous distribution tag")
    previous = subprocess.check_output(
        ["git", "rev-parse", "--verify", f"refs/tags/{previous_tag}^{{commit}}"], cwd=root, text=True,
    ).strip()
    history = subprocess.check_output(
        ["git", "log", "--first-parent", "--format=%H%x09%s", "HEAD"], cwd=root, text=True,
    ).splitlines()
    references = {
        tuple(link.rsplit("/", 2)[-2:])
        for row in rows
        for link in SOURCE.findall(row[-1])
    }
    count = 0
    missing = []
    for line in history:
        commit, subject = line.split("\t", 1)
        if commit == previous:
            break
        count += 1
        pr = MERGED_PR.search(subject)
        if pr and ("pull", pr.group(1) or pr.group(2)) in references:
            continue
        if not any(kind == "commit" and commit.startswith(prefix) for kind, prefix in references):
            missing.append(f"{commit[:12]} {subject}")
    else:
        raise ValueError(f"{previous_tag} is outside the first-parent history of HEAD")
    if not count:
        raise ValueError(f"No first-parent changes follow {previous_tag}")
    if missing:
        raise ValueError("Release table is missing first-parent changes:\n" + "\n".join(missing))
    return count


def validate(root: Path, previous_tag: str | None = None) -> str:
    manifest = json.loads((root / "release-manifest.template.json").read_text(encoding="utf-8"))
    tag = manifest["distribution_tag"]
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise ValueError("Invalid distribution tag")
    if tag == LEGACY_TAG:
        if previous_tag is not None:
            raise ValueError("The legacy distribution has no release table to check")
        return f"{tag}: published legacy notes preserved; table contract applies to future releases"
    return validate_notes(root, tag, manifest["release_notes"], previous_tag)


def validate_notes(root: Path, tag: str, relative: str, previous_tag: str | None = None) -> str:
    notes_path = (root / relative).resolve()
    if not notes_path.is_relative_to(root.resolve()):
        raise ValueError("Release notes path escapes checkout")
    notes = notes_path.read_text(encoding="utf-8")
    if not re.search(rf"^# [^\n]*{re.escape(tag)}(?=\s|$)", notes, re.MULTILINE):
        raise ValueError("Release notes must name the exact release tag")
    if PRE_PUBLICATION.search(notes):
        raise ValueError("Release notes: remove guidance that applies only before publication")
    for section in SECTIONS:
        if not re.search(rf"^## {re.escape(section)}\s*$", notes, re.MULTILINE):
            raise ValueError(f"Release notes: missing section {section}")
    changelog = release_section((root / "CHANGELOG.md").read_text(encoding="utf-8"), tag)
    rows = table_rows(notes, "release notes")
    if table_rows(changelog, "CHANGELOG.md") != rows:
        raise ValueError("CHANGELOG.md and release notes must contain the same ordered change rows")
    if previous_tag is not None:
        count = check_history(root, previous_tag, rows)
        return f"{tag}: release table structure OK; links cover all {count} first-parent changes"
    return f"{tag}: release table structure OK; editorial review and diff coverage remain required"



def validate_published_release(root: Path, release: dict) -> str:
    """Compare GitHub Latest metadata and the rendered release's source table with the current notes."""
    manifest = json.loads((root / "release-manifest.template.json").read_text(encoding="utf-8"))
    tag = manifest["distribution_tag"]
    commit = release.get("target_commitish", "")
    if (release.get("tag_name") != tag or release.get("draft") is not False
            or release.get("prerelease") is not False or not re.fullmatch(r"[a-f0-9]{40}", commit)):
        raise ValueError("GitHub Latest must match the published distribution tag and commit")
    if release.get("name") != manifest["release_title"]:
        raise ValueError("GitHub Release title differs from the distribution manifest")
    validate(root)
    body = release.get("body") or ""
    if PRE_PUBLICATION.search(body):
        raise ValueError("GitHub Release: found guidance that applies only before publication")
    section = release_section((root / "CHANGELOG.md").read_text(encoding="utf-8"), tag)
    if table_rows(body, "GitHub Release") != table_rows(section, "CHANGELOG.md"):
        raise ValueError("GitHub Release and CHANGELOG.md must contain the same ordered change rows")

    archive = manifest["artifact"]
    base = f"https://github.com/booarkz-cpu/shop-by-boo/releases/download/{tag}/"
    assets = {asset["name"]: asset for asset in release["assets"]}
    names = (archive, archive + ".sha256", manifest["detached_manifest"],
             archive.replace("_full_release.zip", "_sbom.cdx.json"))
    for name in names:
        url = base + name
        if assets.get(name, {}).get("browser_download_url") != url or f"]({url})" not in body:
            raise ValueError(f"GitHub Release: missing current asset or link for {name}")
    digest = assets[archive].get("digest") or ""
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest) or f"`{digest[7:]}`" not in body:
        raise ValueError("GitHub Release: archive SHA-256 differs from the published asset")
    commit_url = f"https://github.com/booarkz-cpu/shop-by-boo/commit/{commit}"
    if f"]({commit_url})" not in body:
        raise ValueError("GitHub Release: missing link to the published commit")
    return f"{tag}: GitHub Release table, asset links, archive SHA-256 and commit match"


def validate_client(root: Path, version: str) -> str:
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise ValueError("Invalid client version")
    return validate_notes(root, f"client-v{version}", f"docs/releases/client-v{version}.md")


def validate_current_client(root: Path) -> str:
    gradle = (root / "apps/vpn-client/android/app/build.gradle.kts").read_text(encoding="utf-8")
    match = re.search(r'versionName\s*=\s*"(\d+\.\d+\.\d+)"', gradle)
    if not match:
        raise ValueError("Client version was not found")
    # This exact version was already published before the new owner requirement.
    if match.group(1) == "1.10.1":
        return "client-v1.10.1: published legacy notes preserved"
    return validate_client(root, match.group(1))


def gradle_version(gradle: str) -> tuple[str, int]:
    names = re.findall(r'^\s*versionName\s*=\s*"(\d+\.\d+\.\d+)"[ \t]*$', gradle, re.MULTILINE)
    codes = re.findall(r"^\s*versionCode\s*=\s*([1-9]\d*)[ \t]*$", gradle, re.MULTILINE)
    if len(names) != 1 or len(codes) != 1:
        raise ValueError("Expected one release version in Gradle settings")
    return names[0], int(codes[0])


def mobile_version(root: Path, app: str) -> tuple[str, int]:
    return gradle_version((root / "apps" / app / "android/app/build.gradle.kts").read_text(encoding="utf-8"))


def current_mobile_tag(root: Path) -> str:
    family, code = mobile_version(root, "vpn-shop")
    if mobile_version(root, "lucy-admin") != (family, code):
        raise ValueError("Shop and admin mobile versions differ")
    client, client_code = mobile_version(root, "vpn-client")
    return f"mobile-v{family}-{code}-client-v{client}-{client_code}"


def validate_mobile(root: Path, tag: str) -> str:
    if tag != current_mobile_tag(root):
        raise ValueError("Mobile release tag must match the source versions and build numbers")
    return validate_notes(root, tag, f"docs/releases/{tag}.md")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, default=ROOT, help="Checkout containing the release under review")
    selection = parser.add_mutually_exclusive_group()
    selection.add_argument("--client-version")
    selection.add_argument("--mobile-tag")
    selection.add_argument("--previous-tag", help="Check distribution table links against first-parent history")
    selection.add_argument("--published-release-json", type=Path, help="Compare GitHub Releases Latest API metadata")
    args = parser.parse_args()
    root = args.source_root.resolve()
    try:
        if args.published_release_json is not None:
            print(validate_published_release(root, json.loads(args.published_release_json.read_text(encoding="utf-8"))))
        elif args.client_version is not None:
            print(validate_client(root, args.client_version))
        elif args.mobile_tag is not None:
            print(validate_mobile(root, args.mobile_tag))
        else:
            print(validate(root, args.previous_tag))
            print(validate_current_client(root))
            print(validate_mobile(root, current_mobile_tag(root)))
        return 0
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
        print(f"Release changelog check failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
