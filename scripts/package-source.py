#!/usr/bin/env python3
"""Package tracked source files without local credentials or build products."""
from __future__ import annotations

import argparse
from contextlib import closing
from datetime import datetime, timezone
import os
from pathlib import Path
import subprocess
import tempfile
from typing import NamedTuple
import zipfile


# Compatibility floor: installed updaters cap compressed AND expanded bytes.
LEGACY_ARCHIVE_LIMIT = 80 * 1024 * 1024


class Entry(NamedTuple):
    name: str
    mode: int
    size: int
    object_id: bytes = b""


def shipped(path: Path) -> bool:
    # Review screenshots stay in GitHub. Runtime assets remain in the ZIP.
    if path.parts[0] == "screenshots":
        return False
    if path.name.startswith(".env") and path.name not in {".env.example", ".env.test.example"}:
        return False
    return path.suffix.lower() not in {".apk", ".ipa", ".zip"}


def checkout_entries(root: Path) -> list[Entry]:
    listing = subprocess.check_output(["git", "ls-files", "-z"], cwd=root)
    paths = sorted(filter(None, listing.split(b"\0")))
    # The local build script may create its release template just before packaging.
    if b"release-manifest.template.json" not in paths and (root / "release-manifest.template.json").is_file():
        paths.append(b"release-manifest.template.json")
    entries = []
    for raw in paths:
        rel = Path(os.fsdecode(raw))
        path = root / rel
        if shipped(rel) and not path.is_symlink() and path.is_file():
            stat = path.stat()
            entries.append(Entry(rel.as_posix(), 0o100755 if stat.st_mode & 0o111 else 0o100644, stat.st_size))
    return entries


def commit_entries(root: Path, commit: str) -> list[Entry]:
    listing = subprocess.check_output(["git", "ls-tree", "-rlz", commit], cwd=root)
    entries = []
    for record in filter(None, listing.split(b"\0")):
        fields, raw = record.split(b"\t", 1)
        mode, _, object_id, size = fields.split()
        name = os.fsdecode(raw)
        if mode in {b"100644", b"100755"} and shipped(Path(name)):
            entries.append(Entry(name, int(mode, 8), int(size), object_id))
    return sorted(entries, key=lambda entry: os.fsencode(entry.name))


def committed_bytes(root: Path, entries: list[Entry]):
    # A file for stdin lets Git stream blobs without filling a second pipe with requests.
    with tempfile.TemporaryFile() as requests:
        requests.writelines(entry.object_id + b"\n" for entry in entries)
        requests.seek(0)
        with subprocess.Popen(["git", "cat-file", "--batch"], cwd=root, stdin=requests,
                              stdout=subprocess.PIPE) as git:
            assert git.stdout is not None
            for entry in entries:
                header = git.stdout.readline().split()
                if header != [entry.object_id, b"blob", str(entry.size).encode()]:
                    raise SystemExit(f"Cannot read committed blob for {entry.name}")
                data = git.stdout.read(entry.size)
                if len(data) != entry.size or git.stdout.read(1) != b"\n":
                    raise SystemExit(f"Incomplete committed blob for {entry.name}")
                yield data
            if git.wait():
                raise SystemExit("Git failed to read the committed source")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("target", type=Path)
    parser.add_argument("--commit", help="Package only files and modes in this Git commit")
    args = parser.parse_args()
    target = args.target.resolve()
    root = Path(__file__).resolve().parents[1]
    commit = None
    if args.commit:
        commit = subprocess.check_output(
            ["git", "rev-parse", "--verify", "--end-of-options", args.commit + "^{commit}"], cwd=root, text=True
        ).strip()
    epoch = int(os.environ.get("SOURCE_DATE_EPOCH") or subprocess.check_output(
        ["git", "show", "-s", "--format=%ct", commit or "HEAD"], cwd=root
    ).strip())
    timestamp = datetime.fromtimestamp(max(epoch, 315532800), timezone.utc).timetuple()[:6]
    entries = commit_entries(root, commit) if commit else checkout_entries(root)
    expanded = sum(entry.size for entry in entries)
    if expanded > LEGACY_ARCHIVE_LIMIT:
        raise SystemExit(f"Expanded release archive exceeds installed updater limit: {expanded} > {LEGACY_ARCHIVE_LIMIT}")
    contents = committed_bytes(root, entries) if commit else ((root / entry.name).read_bytes() for entry in entries)
    with tempfile.TemporaryDirectory(dir=target.parent, prefix="release-package-") as staging:
        staged = Path(staging) / "release.zip"
        with closing(contents), zipfile.ZipFile(staged, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for entry, data in zip(entries, contents, strict=True):
                if len(data) != entry.size:
                    raise SystemExit(f"Source file changed size during packaging: {entry.name}")
                info = zipfile.ZipInfo(entry.name, date_time=timestamp)
                info.create_system = 3
                info.external_attr = entry.mode << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, data, compresslevel=9)
        if staged.stat().st_size > LEGACY_ARCHIVE_LIMIT:
            raise SystemExit("Compressed release archive exceeds installed updater limit")
        os.replace(staged, target)
    print(f"Release source: {len(entries)} files, {expanded} expanded bytes; screenshots/ remain in GitHub")


if __name__ == "__main__":
    main()
