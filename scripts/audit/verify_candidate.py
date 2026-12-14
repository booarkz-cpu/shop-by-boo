#!/usr/bin/env python3
"""Verify the Actions release-candidate artifact against an independently selected Git checkout."""
from __future__ import annotations

import argparse
from contextlib import closing
import hashlib
import io
import json
from pathlib import Path
import re
import runpy
import subprocess
import sys
import tempfile
import zipfile

if __package__:
    from .requirements_register import load_decisions
else:
    from requirements_register import load_decisions

SCRIPTS = Path(__file__).resolve().parents[1]
PACKAGE = runpy.run_path(str(SCRIPTS / "package-source.py"))
ARCHIVE_LIMIT = PACKAGE["LEGACY_ARCHIVE_LIMIT"]
RUN_URL = r"https://github\.com/booarkz-cpu/shop-by-boo/actions/runs/[1-9]\d*/attempts/[1-9]\d*"


def validate_sbom(raw: bytes, root: Path) -> None:
    load_decisions(raw.decode("utf-8"))
    with tempfile.TemporaryDirectory() as work:
        path = Path(work) / "sbom.cdx.json"
        path.write_bytes(raw)
        result = subprocess.run([sys.executable, str(SCRIPTS / "ci/check-sbom.py"), "--release",
                                 "--source-root", str(root), str(path)], capture_output=True, text=True)
        if result.returncode:
            raise ValueError(f"SBOM validation failed: {result.stderr[-500:].strip()}")


def verify_source(raw: bytes, root: Path, commit: str) -> int:
    entries = PACKAGE["commit_entries"](root, commit)
    if sum(entry.size for entry in entries) > ARCHIVE_LIMIT:
        raise ValueError("Source exceeds updater limit")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if archive.namelist() != [entry.name for entry in entries]:
            raise ValueError("Source file list or order differs from Git")
        with closing(PACKAGE["committed_bytes"](root, entries)) as blobs:
            for info, entry, blob in zip(archive.infolist(), entries, blobs, strict=True):
                if (info.file_size != entry.size or info.external_attr >> 16 != entry.mode
                        or archive.read(info) != blob):
                    raise ValueError(f"Source bytes or mode differ from Git: {entry.name}")
    return len(entries)


def release_inputs(root: Path, commit: str) -> tuple[dict, dict]:
    """Resolve the five files from a checked-out Git tree, never from downloaded names."""
    if not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("Provide the complete Git SHA")
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    if commit != head or subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=root).returncode:
        raise ValueError("The source checkout must be clean and at the selected commit")
    template = load_decisions((root / "release-manifest.template.json").read_text(encoding="utf-8"))
    tag = template["distribution_tag"]
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError("Invalid distribution tag")
    prefix = "remnawave_vpn_shop_" + tag.replace(".", "_")
    source = prefix + "_full_release.zip"
    detached = prefix + "_full_release_manifest.json"
    sbom = prefix + "_sbom.cdx.json"
    if template["artifact"] != source or template["detached_manifest"] != detached:
        raise ValueError("Distribution filenames differ from tag")
    limits = {source: ARCHIVE_LIMIT, sbom: 32 << 20, detached: 1 << 20,
              source + ".sha256": 512, sbom + ".sha256": 512}
    return template, limits


def verify(bundle: Path, root: Path, commit: str, run_url: str, digest: str) -> dict:
    if not re.fullmatch(RUN_URL, run_url) or not re.fullmatch(r"[a-f0-9]{40}", commit):
        raise ValueError("Provide the complete Git SHA and Actions attempt URL")
    template, limits = release_inputs(root, commit)
    with bundle.open("rb") as stream:
        actual = hashlib.file_digest(stream, "sha256").hexdigest()
        if actual != digest.removeprefix("sha256:"):
            raise ValueError("Artifact SHA-256 differs from Actions")
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            if sorted(archive.namelist()) != sorted(limits):
                raise ValueError("Expected five unique candidate files at the archive root")
            if any(info.file_size > limits[info.filename] for info in archive.infolist()):
                raise ValueError("Candidate member exceeds size limit")
            files = {name: archive.read(name) for name in limits}
    result = verify_files(files, root, template, commit, run_url)
    return {**result, "artifact_sha256": actual}


def verify_files(files: dict, root: Path, template: dict, commit: str, run_url: str) -> dict:
    tag = template["distribution_tag"]
    source, detached = template["artifact"], template["detached_manifest"]
    sbom = source.removesuffix("_full_release.zip") + "_sbom.cdx.json"
    manifest = load_decisions(files[detached].decode("utf-8"))
    if not isinstance(manifest, dict) or manifest.get("commit") != commit or manifest.get("ci_run") != run_url:
        raise ValueError("Unexpected candidate commit or CI attempt")
    for field, value in template.items():
        if field in {"tests", "sha256"}:
            continue  # Packaging sets both fields. Verify the digest against the bytes below.
        if field not in manifest or json.dumps(manifest[field], sort_keys=True) != json.dumps(value, sort_keys=True):
            raise ValueError(f"Manifest differs from the selected template: {field}")
    sums = {}
    for name in (source, sbom):
        sums[name] = hashlib.sha256(files[name]).hexdigest()
        if files[name + ".sha256"] != f"{sums[name]}  {name}\n".encode():
            raise ValueError(f"Invalid checksum file for {name}")
    if manifest.get("sha256") != sums[source] or manifest.get("sbom") != {
            "name": sbom, "size": len(files[sbom]), "sha256": sums[sbom]}:
        raise ValueError("Manifest does not describe the supplied archive and SBOM")
    count = verify_source(files[source], root, commit)
    validate_sbom(files[sbom], root)
    return {"distribution_tag": tag, "commit": commit, "ci_run": run_url,
            "source_files": count, "sha256": sums[source], "sbom_sha256": sums[sbom]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("--source-root", type=Path, default=SCRIPTS.parent)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--ci-run", required=True)
    parser.add_argument("--digest", required=True, help="Artifact SHA-256 supplied by GitHub Actions")
    args = parser.parse_args()
    try:
        report = verify(args.bundle, args.source_root.resolve(), args.commit, args.ci_run, args.digest)
    except (OSError, KeyError, TypeError, ValueError, RuntimeError, zipfile.BadZipFile, subprocess.CalledProcessError) as exc:
        print(f"Candidate rejected: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
