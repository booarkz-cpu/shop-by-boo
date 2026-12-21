#!/usr/bin/env python3
"""Fail when current release identity or documentation pointers diverge."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from audit.check_release_readiness import PUBLISHED_TAG


ROOT = Path(__file__).resolve().parents[1]
VERSION = "21.5.1"
TAG = f"v{VERSION}"
DISTRIBUTION_TAG = "v29.8.0"
SHOP_HEAD = "0097_feedback_callback_receipts"
SOURCE_SHOP_HEAD = "0097_feedback_callback_receipts"
SUPPORT_HEAD = "0009"
RELEASE_STEM = DISTRIBUTION_TAG.replace(".", "_")
RELEASE_NOTES = f"docs/ru/RELEASE_{RELEASE_STEM.upper()}.md"
RELEASE_LABELS = {"ru": "Промежуточный выпуск", "en": "Interim distribution", "uk": "Проміжний випуск"}
TABLE_LABELS = {"ru": "Опубликованный", "en": "Published", "uk": "Опублікований"}
REPO = "https://github.com/booarkz-cpu/shop-by-boo"
RELEASE_PINS = re.compile(r"(?:\b(?:BRANCH|RELEASE_TAG)=|shop-by-boo/(?=[^/\s]+/install\.sh))([^/\s]+)")
RELEASE_SECTIONS = ("## Ломающие изменения", "## Миграции", "## Откат", "## Известные ограничения", "## Чем проверено")


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def require(relative: str, *needles: str) -> None:
    value = read(relative)
    missing = [needle for needle in needles if needle not in value]
    if missing:
        raise SystemExit(f"{relative}: missing {missing!r}")


def check_published_readme(
    page: str, text: str, locale: str, commit: str | None = None, archive_sha256: str | None = None,
) -> None:
    """Keep operator downloads on the published tag even when main has a newer candidate."""
    tag = PUBLISHED_TAG
    version = tag.replace(".", "_")
    archive = f"{REPO}/releases/download/{tag}/remnawave_vpn_shop_{version}_full_release"
    notes = f"RELEASE_{version.upper()}.md"
    heading = f"**[{RELEASE_LABELS[locale]} {tag}]("
    # A correct history entry must not hide an outdated download at the top.
    lines = (line.strip() for line in text.splitlines() if line.strip())
    first = next((line for line in lines if line.startswith("**[") and "RELEASE_V" in line), "")
    if not first.startswith(heading) or f"{notes})**" not in first:
        raise SystemExit(f"{page}: first release heading must point to {tag}")
    downloads = next(lines, "")
    required = [archive + ".zip)", archive + ".zip.sha256)"]
    if commit:
        required.append(f" {commit[:7]}]({REPO}/commit/{commit})")
    for pointer in required:
        if pointer not in downloads:
            raise SystemExit(f"{page}: missing {pointer} in the first release block")
    if archive_sha256 and next(lines, "") != f"SHA-256 · `{archive_sha256}`":
        raise SystemExit(f"{page}: first release block has the wrong archive SHA-256")
    expected = [f"{REPO}/releases/tag/{tag})", f"{REPO}/wiki/{locale}-Home)"]
    if not page.startswith("docs/"):
        expected.extend([
            f"| {TABLE_LABELS[locale]} {tag} |", archive + "_manifest.json)",
            f"https://raw.githubusercontent.com/booarkz-cpu/shop-by-boo/{tag}/install.sh ",
            f"BRANCH={tag} ", f"RELEASE_TAG={tag} ",
        ])
    for pointer in expected:
        if pointer not in text:
            raise SystemExit(f"{page}: missing {pointer}")
    pins = RELEASE_PINS.findall(text)
    if any(pin != tag for pin in pins):
        raise SystemExit(f"{page}: install/update commands must use {tag}")


def check_localized_operator_guide(page: str, text: str) -> None:
    header = text.split("\n\n", 1)[0]
    tag = PUBLISHED_TAG
    pointers = (
        f"# VPN Shop — {tag} (runtime {VERSION})",
        f"https://raw.githubusercontent.com/booarkz-cpu/shop-by-boo/{tag}/install.sh ",
        f"BRANCH={tag} ",
        f"`{SHOP_HEAD}`; Support Pro: `{SUPPORT_HEAD}`.",
    )
    pins = RELEASE_PINS.findall(text)
    if f"`{tag}`" not in header or any(pointer not in text for pointer in pointers) or set(pins) != {tag}:
        raise SystemExit(f"{page}: operator guide must match published distribution {tag}")


def check_wiki_home(page: str, text: str) -> None:
    summary = next((line for line in text.splitlines() if line.startswith("> ")), "")
    pointers = (
        f"[{PUBLISHED_TAG}]({REPO}/releases/tag/{PUBLISHED_TAG})",
        f"runtime/API `{VERSION}`", f"`{SHOP_HEAD}`", f"Support Pro `{SUPPORT_HEAD}`",
    )
    if any(pointer not in summary for pointer in pointers):
        raise SystemExit(f"{page}: first release summary must match {PUBLISHED_TAG} and its migrations")


def check_wiki_release_commands(page: str, text: str, *pointers: str) -> None:
    if any(pointer not in text for pointer in pointers) or set(RELEASE_PINS.findall(text)) != {PUBLISHED_TAG}:
        raise SystemExit(f"{page}: commands must target published distribution {PUBLISHED_TAG}")


def check_operator_release(page: str, text: str) -> None:
    """Check executable version selections, not references to historical migrations."""
    if page == "docs/INDEX.md":
        intro = text.split("\n## ", 1)[0]
        notes = PUBLISHED_TAG.upper().replace(".", "_")
        for value in (f"[{PUBLISHED_TAG}](ru/RELEASE_{notes}.md)", f"`{SHOP_HEAD}`",
                      f"`{SUPPORT_HEAD}`", f"`{VERSION}`"):
            if value not in intro:
                raise SystemExit(f"{page}: missing {value} in the published distribution summary")
    selectors = re.findall(
        r"(?:\b(?:BRANCH|RELEASE_TAG)=|git (?:clone --branch|fetch origin tag|switch --detach) "
        r"|raw\.githubusercontent\.com/booarkz-cpu/shop-by-boo/)(v\d+\.\d+\.\d+)\b", text
    )
    if any(tag != PUBLISHED_TAG for tag in selectors):
        raise SystemExit(f"{page}: installation and update commands must select {PUBLISHED_TAG}")
    if re.search(r"^> (?:Актуальный дистрибутив:|Актуальная инструкция дистрибутива) ", text, re.M):
        raise SystemExit(f"{page}: link to the published version in docs/INDEX.md instead of copying it")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--published-tag", default=PUBLISHED_TAG)
    parser.add_argument("--published-commit")
    parser.add_argument("--published-sha256", help="Archive digest from the published release metadata")
    args = parser.parse_args(argv)
    if args.published_sha256 and not re.fullmatch(r"[a-f0-9]{64}", args.published_sha256):
        parser.error("--published-sha256 must be a lowercase SHA-256 digest")
    if args.published_tag != PUBLISHED_TAG:
        raise SystemExit(f"GitHub Latest is {args.published_tag}, documentation still targets {PUBLISHED_TAG}")
    guide_index = json.loads(read("docs/current-guides.json"))
    if guide_index.get("distribution_tag") != DISTRIBUTION_TAG:
        raise SystemExit(f"docs/current-guides.json: distribution_tag must match the source distribution {DISTRIBUTION_TAG}")
    for page in guide_index["guides"]:
        if page.startswith("docs/") and not Path(page).name.startswith(("RELEASE_", "WORKLIST_")):
            check_operator_release(page, read(page))
    require("services/backend/app/main.py", f'APP_VERSION = "{VERSION}"')
    # the old path: updaters of installed servers read the version from it (layout stage 5)
    require("backend/app/main.py", f'APP_VERSION = "{VERSION}"')
    require("infrastructure/deployment/install-vps.sh", f'INSTALLER_VERSION="{VERSION}"')
    require("scripts/build-release.sh", f'VERSION="{VERSION}"')
    for locale, root in (("ru", "README.md"), ("en", "README.en.md"), ("uk", "README.uk.md")):
        for readme in (root, f"docs/{locale}/README.md"):
            require(readme, DISTRIBUTION_TAG, VERSION, SHOP_HEAD, SOURCE_SHOP_HEAD, SUPPORT_HEAD, "MATRIX_COMPLETION_21_5_1.md")
            check_published_readme(readme, read(readme), locale, args.published_commit, args.published_sha256)
        home = f"docs/wiki/{locale}/Home.md"
        check_wiki_home(home, read(home))
        guide = "docs/ru/new/INSTALLATION_GUIDE.md" if locale == "ru" else f"docs/{locale}/guides/INSTALLATION.md"
        for installation in (guide, f"docs/wiki/{locale}/Installation.md"):
            check_wiki_release_commands(installation, read(installation),
                                        f"{PUBLISHED_TAG}/install.sh ", f"BRANCH={PUBLISHED_TAG} ")
        updates = f"docs/wiki/{locale}/Updates.md"
        check_wiki_release_commands(updates, read(updates),
                                    f"RELEASE_TAG={PUBLISHED_TAG} ", f"`{SHOP_HEAD}`", f"`{SUPPORT_HEAD}`")
    termux = "docs/ru/new/TERMUX_GUIDE.md"
    check_wiki_release_commands(termux, read(termux), f"{PUBLISHED_TAG}/install.sh ",
                                f"BRANCH={PUBLISHED_TAG} ", f"RELEASE_TAG={PUBLISHED_TAG} ")
    for locale in ("en", "uk"):
        require(f"docs/{locale}/TESTING.md", f"`{PUBLISHED_TAG}`; runtime/API: `{VERSION}`.")
        for guide in ("DEPLOYMENT", "DOCUMENTATION", "PAYMENTS"):
            page = f"docs/{locale}/{guide}.md"
            check_localized_operator_guide(page, read(page))
    require(".env.example", DISTRIBUTION_TAG, "RUNTIME_SETTINGS_CURRENT.md", "REMNAWAVE_TOKEN", "YOOKASSA_SECRET_KEY")
    require("CHANGELOG.md", f"# {DISTRIBUTION_TAG}", SHOP_HEAD, "96")
    require("docs/DOCUMENTATION.md", DISTRIBUTION_TAG, VERSION, SHOP_HEAD, SUPPORT_HEAD)
    # Catch stale generated headers before CI starts its database-backed tests.
    for path in ("docs/API_ENDPOINTS.md", "docs/ru/new/DATABASE_SCHEMA.md",
                 "docs/ru/new/ADMIN_CONTROL_MATRIX.md", "docs/ru/new/ADMIN_MODULES.md"):
        heading = read(path).partition("\n")[0]
        if DISTRIBUTION_TAG not in heading.split():
            raise SystemExit(f"{path}: regenerate the document for {DISTRIBUTION_TAG}")
    require("docs/INSTALL_STEPS.md", DISTRIBUTION_TAG, VERSION)
    require("docs/RELEASE_DOCUMENTATION_INDEX_RU.md", DISTRIBUTION_TAG, VERSION, SHOP_HEAD, SOURCE_SHOP_HEAD, "RUNTIME_SETTINGS_CURRENT.md")
    require("install.sh", f'BRANCH="${{BRANCH:-{PUBLISHED_TAG}}}"')
    require("docs/ru/DEPLOYMENT_CURRENT.md", DISTRIBUTION_TAG, VERSION, SHOP_HEAD, SUPPORT_HEAD)
    require("docs/ru/PRODUCTION_CURRENT.md", TAG, SHOP_HEAD, SUPPORT_HEAD)
    require("docs/ru/WORKSPACE_COVERAGE.md", TAG, SHOP_HEAD, SUPPORT_HEAD)
    require("docs/ru/ACCOUNT_MERGE_CURRENT.md", DISTRIBUTION_TAG, VERSION, SOURCE_SHOP_HEAD)
    require("docs/ru/RUNTIME_SETTINGS_CURRENT.md", DISTRIBUTION_TAG, VERSION, SOURCE_SHOP_HEAD)
    require(RELEASE_NOTES, DISTRIBUTION_TAG, VERSION, SOURCE_SHOP_HEAD, SUPPORT_HEAD)
    # REQ-CI-0011: the notes of the current release name breaking changes, migrations, rollback and known limits.
    require(RELEASE_NOTES, *RELEASE_SECTIONS)
    require("docs/ru/STAGING_E2E_V2_IMPLEMENTATION.md", DISTRIBUTION_TAG, SOURCE_SHOP_HEAD, "admission/attestation")
    require("docs/PROJECT_SPEC.md", DISTRIBUTION_TAG, VERSION, SOURCE_SHOP_HEAD, "143 live")
    require("docs/PROJECT_STRUCTURE.md", DISTRIBUTION_TAG, SOURCE_SHOP_HEAD, "runtime_settings.py")
    require("docs/PROJECT_MAP_RU.md", DISTRIBUTION_TAG, VERSION, SOURCE_SHOP_HEAD, "Remna Dark", "history_import.py", "push.py", "widget.py", "email_channel.py", "plugins.py", "network_intel.py", "mail_domain.py", "node_terminal.py", "torrent_detection.py", "mail_receiver.py", "e2e_v2.py")
    require(".github/workflows/publish-release.yml", "package-distribution.py", "publish-github-release.cjs", "release-gate.cjs", "requireVerifiedMain")
    require("scripts/release-gate.cjs", "['ci.yml', 'docker.yml']", "main !== sha", "run.status !== 'completed'", "run.conclusion !== 'success'")
    require("services/backend/app/release_identity.py", f'DISTRIBUTION_TAG = "{DISTRIBUTION_TAG}"',
            f'PUBLISHED_DISTRIBUTION_TAG = "{PUBLISHED_TAG}"', f'RUNTIME_VERSION = "{VERSION}"')

    manifest = json.loads(read("release-manifest.template.json"))
    expected = {
        "version": VERSION,
        "distribution_tag": DISTRIBUTION_TAG,
        "artifact": f"remnawave_vpn_shop_{RELEASE_STEM}_full_release.zip",
        "detached_manifest": f"remnawave_vpn_shop_{RELEASE_STEM}_full_release_manifest.json",
        "migration_head": SOURCE_SHOP_HEAD,
        "support_migration_head": SUPPORT_HEAD,
        "upgrade_from": "21.5.1",
        "release_notes": RELEASE_NOTES,
    }
    mismatches = {key: (manifest.get(key), value) for key, value in expected.items() if manifest.get(key) != value}
    if mismatches:
        raise SystemExit(f"release-manifest.template.json: {mismatches}")
    for field in ("release_title", "release_scope"):
        value = manifest.get(field)
        if not isinstance(value, str) or DISTRIBUTION_TAG not in value.split():
            raise SystemExit(f"release-manifest.template.json: {field} must identify {DISTRIBUTION_TAG}")
    for flag in ("production_ready", "full_function_transfer", "production_e2e_verified", "signed"):
        if manifest.get(flag) is not False:
            raise SystemExit(f"release-manifest.template.json: {flag} must remain false")

    matrix = read("docs/ru/WORKSPACE_COVERAGE.md")
    table_rows = [line for line in matrix.splitlines() if re.match(r"^\| [^|-].*\|$", line)]
    if len(table_rows) < 45:
        raise SystemExit(f"coverage matrix unexpectedly short: {len(table_rows)} rows")

    print(f"distribution documentation OK: source {DISTRIBUTION_TAG} ({SOURCE_SHOP_HEAD}), "
          f"published {PUBLISHED_TAG} ({SHOP_HEAD}), runtime {TAG}, support {SUPPORT_HEAD}")


if __name__ == "__main__":
    main()
