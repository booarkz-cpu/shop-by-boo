#!/usr/bin/env python3
"""Identify conventional licence and notice files in published ZIP-format artifacts."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath
from zipfile import BadZipFile, ZipFile

NOTICE_NAME = re.compile(
    r"^(?:licen[cs]es?|copying|notice|copyright|patents?|acknowledg(?:e)?ments|"
    r"third[._ -]party[._ -](?:licenses|notices)|sbom_and_licenses)(?:[._ -].+)?$",
    re.IGNORECASE,
)


def inspect_archive(path: Path) -> dict:
    files = []
    seen = set()
    with path.open("rb") as artifact:
        digest = hashlib.file_digest(artifact, "sha256").hexdigest()
        artifact.seek(0)
        with ZipFile(artifact) as archive:
            for record in archive.infolist():
                member = PurePosixPath(record.filename)
                if record.is_dir() or not (
                    NOTICE_NAME.fullmatch(member.name)
                    or any(part.lower() == "licenses" for part in member.parts[:-1])
                ):
                    continue
                if record.filename in seen:
                    raise ValueError(f"{path.name}: duplicate notice path {record.filename}")
                seen.add(record.filename)
                with archive.open(record) as source:
                    checksum = hashlib.file_digest(source, "sha256").hexdigest()
                files.append({"path": record.filename, "size": record.file_size, "sha256": checksum})
    return {"artifact": path.name, "sha256": digest, "files": sorted(files, key=lambda item: item["path"])}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="+", type=Path, help="Local ZIP, APK, AAB or IPA")
    args = parser.parse_args()
    try:
        reports = [inspect_archive(path) for path in args.archive]
    except (OSError, ValueError, BadZipFile) as exc:
        parser.exit(1, f"{exc}\n")
    print(json.dumps(reports, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
