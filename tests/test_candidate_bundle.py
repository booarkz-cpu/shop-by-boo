"""Offline acceptance of the five-file artifact. Fixtures never count as a production SBOM."""
import hashlib
import io
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.audit import verify_candidate as check  # noqa: E402

RUN = "https://github.com/booarkz-cpu/shop-by-boo/actions/runs/312/attempts/2"
PREFIX = "remnawave_vpn_shop_v1_2_3"
ARCHIVE = PREFIX + "_full_release.zip"
MANIFEST = PREFIX + "_full_release_manifest.json"
SBOM = PREFIX + "_sbom.cdx.json"


def git(root, *args):
    return subprocess.check_output(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.test",
                                    *args], cwd=root, text=True).strip()


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    template = {"distribution_tag": "v1.2.3", "artifact": ARCHIVE, "detached_manifest": MANIFEST,
                "production_ready": False, "signed": False, "sha256": None, "tests": "Template"}
    (tmp_path / "release-manifest.template.json").write_text(json.dumps(template))
    (tmp_path / "example.txt").write_bytes(b"accepted\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-qm", "Fixture")
    return tmp_path, git(tmp_path, "rev-parse", "HEAD"), template


def fixture_bundle(repo, mutation=""):
    root, commit, template = repo
    source = io.BytesIO()
    with zipfile.ZipFile(source, "w") as archive:
        for name in ["example.txt", "release-manifest.template.json"]:
            item = zipfile.ZipInfo(name)
            item.external_attr = (0o100755 if mutation == "mode" else 0o100644) << 16
            data = (root / name).read_bytes()
            if mutation == "source" and name == "example.txt":
                data = b"modified\n"
            archive.writestr(item, data)
    files = {ARCHIVE: source.getvalue(), SBOM: b'{"fixture":true}'}
    digests = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    manifest = dict(template, tests="Candidate", commit=commit, ci_run=RUN, sha256=digests[ARCHIVE],
                    sbom={"name": SBOM, "sha256": digests[SBOM], "size": len(files[SBOM])})
    if mutation == "commit":
        manifest["commit"] = "0"*40
    if mutation == "run":
        manifest["ci_run"] = RUN[:-1]+"1"
    if mutation == "flags":
        manifest["production_ready"] = True
    if mutation == "size":
        manifest["sbom"]["size"] += 1
    files[MANIFEST] = json.dumps(manifest).encode()
    if mutation == "ambiguous":
        files[MANIFEST] = b'{"signed":true,' + files[MANIFEST][1:]
    for name, digest in digests.items():
        files[name+".sha256"] = f"{digest}  {name}\n".encode()
    if mutation == "extra":
        files["../extra"] = b"reject"
    if mutation == "missing":
        del files[SBOM]
    if mutation == "checksum":
        files[SBOM + ".sha256"] = files[ARCHIVE + ".sha256"]
    if mutation == "sbom":
        files[SBOM] += b" "
    target = root / "bundle.zip"
    with zipfile.ZipFile(target, "w") as outer:
        for name, data in files.items():
            outer.writestr(name, data)
        if mutation == "duplicate":
            with pytest.warns(UserWarning):
                outer.writestr(MANIFEST, files[MANIFEST])
    return target, hashlib.sha256(target.read_bytes()).hexdigest()


def test_candidate_checks_all_sources_and_invokes_sbom_validation(repo, monkeypatch):
    root, commit, _ = repo
    bundle, digest = fixture_bundle(repo)
    seen = []
    monkeypatch.setattr(check, "validate_sbom", lambda raw, path: seen.append((raw, path)))
    result = check.verify(bundle, root, commit, RUN, digest)
    assert seen == [(b'{"fixture":true}', root)]
    assert result["source_files"] == 2 and result["commit"] == commit and result["distribution_tag"] == "v1.2.3"


@pytest.mark.parametrize("mutation", ["source", "mode", "commit", "run", "flags", "size", "ambiguous",
                                      "extra", "duplicate", "missing", "checksum", "sbom", "outer", "dirty"])
def test_candidate_rejects_mismatches_before_sbom_validation(repo, monkeypatch, mutation):
    root, commit, _ = repo
    bundle, digest = fixture_bundle(repo, mutation)
    if mutation == "dirty":
        (root / "example.txt").write_bytes(b"changed")
    if mutation == "outer":
        digest = "0"*64
    monkeypatch.setattr(check, "validate_sbom", lambda *_: pytest.fail("invalid inputs reached SBOM validation"))
    with pytest.raises(ValueError):
        check.verify(bundle, root, commit, RUN, digest)


def test_invalid_cyclonedx_cannot_be_accepted(repo):
    root, commit, _ = repo
    bundle, digest = fixture_bundle(repo)
    with pytest.raises(ValueError, match="SBOM"):
        check.verify(bundle, root, commit, RUN, digest)
