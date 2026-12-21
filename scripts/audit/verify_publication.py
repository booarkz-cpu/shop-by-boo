#!/usr/bin/env python3
"""Compare the five locally reproduced distribution files and PASS inventory with GitHub release metadata."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile

if __package__:
    from . import verify_candidate as candidate
else:
    import verify_candidate as candidate

REPO = "https://github.com/booarkz-cpu/shop-by-boo"


def check_assets(release: dict, tag: str, files: dict[str, bytes]) -> None:
    seen = set()
    for asset in release["assets"]:
        name = asset["name"]
        if name in seen:
            raise ValueError(f"Duplicate asset: {name}")
        seen.add(name)
        if name not in files:
            continue  # Mobile attachments have their own acceptance process.
        data = files[name]
        if (asset["state"] != "uploaded" or asset["size"] != len(data)
                or asset["browser_download_url"] != f"{REPO}/releases/download/{tag}/{name}"
                or asset["digest"] != "sha256:" + hashlib.sha256(data).hexdigest()):
            raise ValueError(f"Published metadata differs from local reproduction: {name}")
    if missing := files.keys() - seen:
        raise ValueError(f"Missing assets: {sorted(missing)}")


def published_notes(root: Path, commit: str, path: str) -> str:
    """Match pinDocumentLinks in publish-github-release.cjs using the tagged checkout."""
    notes = subprocess.check_output(["git", "show", f"{commit}:{path}"], cwd=root).decode()

    def pin(match: re.Match) -> str:
        file, anchor = match.groups()
        if file.startswith("/"):
            return match.group()
        target = (root / path).parent / file
        resolved = target.resolve()
        if not resolved.is_relative_to(root.resolve()) or not resolved.is_file():
            raise ValueError(f"Invalid release documentation link: {file}")
        relative = resolved.relative_to(root.resolve()).as_posix()
        if subprocess.run(["git", "cat-file", "-e", f"{commit}:{relative}"], cwd=root,
                          stderr=subprocess.DEVNULL).returncode:
            raise ValueError(f"Untracked release documentation link: {file}")
        return f"]({REPO}/blob/{commit}/{relative}{anchor or ''})"

    return re.sub(r"\]\(([\w./-]+\.md)(#[^\s)]*)?\)", pin, notes, flags=re.I | re.ASCII)


def verify(release: dict, root: Path, commit: str, previous: str, ci_run: str) -> dict:
    if not re.fullmatch(re.escape(REPO) + r"/actions/runs/[1-9]\d*", ci_run):
        raise ValueError("Use the URL of the successful main CI run")
    template, limits = candidate.release_inputs(root, commit)
    tag = template["distribution_tag"]
    if (release.get("draft") is not False or release.get("prerelease") is not False
            or release.get("tag_name") != tag or release.get("target_commitish") != commit
            or release.get("html_url") != f"{REPO}/releases/tag/{tag}"
            or release.get("name") != template["release_title"]):
        raise ValueError("Expected a stable GitHub release for the selected tag and commit")
    ref = subprocess.check_output(["git", "rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}"],
                                  cwd=root, text=True).strip()
    if ref != commit:
        raise ValueError("The local release tag does not resolve to the selected commit")
    notes = published_notes(root, commit, template["release_notes"])
    if not notes.strip() or notes not in release["body"]:
        raise ValueError("Published notes differ from the committed release notes")
    files = {}
    for name, limit in limits.items():
        path = root / name
        if path.is_symlink() or not path.is_file() or not 0 < path.stat().st_size <= limit:
            raise ValueError(f"Missing or invalid local release output: {name}")
        files[name] = path.read_bytes()
    # Use the verifier's own code on the selected Git history, never code from a downloaded archive.
    inventory = subprocess.check_output([
        sys.executable, str(Path(__file__).with_name("release_cadence.py").resolve()),
        "--published-tag", previous, "--candidate", commit, "--inventory", "--require-five", "--check-version",
    ], cwd=root)
    report = candidate.load_decisions(inventory.decode())
    files[f"pass-{tag}.json"] = inventory
    check_assets(release, tag, files)
    verified = candidate.verify_files(files, root, template, commit, ci_run)
    return {**verified, "matched_assets": sorted(files), "pass_count": report["candidate_pass"],
            "added": report["added"], "lost": report["lost"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("metadata", type=Path, help="GitHub REST release response including assets")
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--previous-tag", required=True)
    parser.add_argument("--ci-run", required=True)
    args = parser.parse_args()
    try:
        release = candidate.load_decisions(args.metadata.read_text(encoding="utf-8"))
        if not isinstance(release, dict):
            raise ValueError("Expected a release object")
        result = verify(release, args.source_root.resolve(), args.commit, args.previous_tag, args.ci_run)
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        print(f"Publication mismatch: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
