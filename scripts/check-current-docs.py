#!/usr/bin/env python3
"""Fail when current release identity or documentation pointers diverge."""

from __future__ import annotations

import json
import re
from pathlib import Path

from audit.check_release_readiness import PUBLISHED_TAG


ROOT = Path(__file__).resolve().parents[1]
VERSION = "21.5.1"
TAG = f"v{VERSION}"
DISTRIBUTION_TAG = "v29.6.0"
SHOP_HEAD = "0096_account_push_preferences"
SUPPORT_HEAD = "0009"
RELEASE_SECTIONS = ("## Ломающие изменения", "## Миграции", "## Откат", "## Известные ограничения", "## Чем проверено")


def read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def require(relative: str, *needles: str) -> None:
    value = read(relative)
    missing = [needle for needle in needles if needle not in value]
    if missing:
        raise SystemExit(f"{relative}: missing {missing!r}")


def main() -> None:
    require("services/backend/app/main.py", f'APP_VERSION = "{VERSION}"')
    # the old path: updaters of installed servers read the version from it (layout stage 5)
    require("backend/app/main.py", f'APP_VERSION = "{VERSION}"')
    require("infrastructure/deployment/install-vps.sh", f'INSTALLER_VERSION="{VERSION}"')
    require("scripts/build-release.sh", f'VERSION="{VERSION}"')
    for readme in ("README.md", "README.en.md", "README.uk.md",
                   "docs/ru/README.md", "docs/en/README.md", "docs/uk/README.md"):
        require(readme, DISTRIBUTION_TAG, VERSION, SHOP_HEAD, SUPPORT_HEAD, "MATRIX_COMPLETION_21_5_1.md")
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
    require("docs/RELEASE_DOCUMENTATION_INDEX_RU.md", DISTRIBUTION_TAG, VERSION, SHOP_HEAD, "RUNTIME_SETTINGS_CURRENT.md")
    require("install.sh", f'BRANCH="${{BRANCH:-{PUBLISHED_TAG}}}"')
    require("docs/ru/DEPLOYMENT_CURRENT.md", DISTRIBUTION_TAG, VERSION, SHOP_HEAD, SUPPORT_HEAD)
    require("docs/ru/PRODUCTION_CURRENT.md", TAG, SHOP_HEAD, SUPPORT_HEAD)
    require("docs/ru/WORKSPACE_COVERAGE.md", TAG, SHOP_HEAD, SUPPORT_HEAD)
    require("docs/ru/ACCOUNT_MERGE_CURRENT.md", DISTRIBUTION_TAG, VERSION, SHOP_HEAD)
    require("docs/ru/RUNTIME_SETTINGS_CURRENT.md", DISTRIBUTION_TAG, VERSION, SHOP_HEAD)
    require("docs/ru/RELEASE_V29_6_0.md", DISTRIBUTION_TAG, VERSION, SHOP_HEAD, SUPPORT_HEAD)
    # REQ-CI-0011: the notes of the current release name breaking changes, migrations, rollback and known limits.
    require("docs/ru/RELEASE_V29_6_0.md", *RELEASE_SECTIONS)
    require("docs/ru/STAGING_E2E_V2_IMPLEMENTATION.md", DISTRIBUTION_TAG, SHOP_HEAD, "admission/attestation")
    require("docs/PROJECT_SPEC.md", DISTRIBUTION_TAG, VERSION, SHOP_HEAD, "134")
    require("docs/PROJECT_STRUCTURE.md", DISTRIBUTION_TAG, SHOP_HEAD, "runtime_settings.py")
    require("docs/PROJECT_MAP_RU.md", DISTRIBUTION_TAG, VERSION, SHOP_HEAD, "Remna Dark", "history_import.py", "push.py", "widget.py", "email_channel.py", "plugins.py", "network_intel.py", "mail_domain.py", "node_terminal.py", "torrent_detection.py", "mail_receiver.py", "e2e_v2.py")
    require(".github/workflows/publish-release.yml", "package-distribution.py", "publish-github-release.cjs", "release-gate.cjs", "requireVerifiedMain")
    require("scripts/release-gate.cjs", "['ci.yml', 'docker.yml']", "main !== sha", "run.status !== 'completed'", "run.conclusion !== 'success'")
    require("services/backend/app/release_identity.py", f'DISTRIBUTION_TAG = "{DISTRIBUTION_TAG}"',
            f'PUBLISHED_DISTRIBUTION_TAG = "{PUBLISHED_TAG}"', f'RUNTIME_VERSION = "{VERSION}"')

    manifest = json.loads(read("release-manifest.template.json"))
    expected = {
        "version": VERSION,
        "distribution_tag": DISTRIBUTION_TAG,
        "artifact": "remnawave_vpn_shop_v29_6_0_full_release.zip",
        "detached_manifest": "remnawave_vpn_shop_v29_6_0_full_release_manifest.json",
        "migration_head": SHOP_HEAD,
        "support_migration_head": SUPPORT_HEAD,
        "upgrade_from": "21.5.0",
        "release_notes": "docs/ru/RELEASE_V29_6_0.md",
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

    print(f"distribution documentation OK: {DISTRIBUTION_TAG}, runtime {TAG}, shop {SHOP_HEAD}, support {SUPPORT_HEAD}")


if __name__ == "__main__":
    main()
