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
from scripts.audit import verify_publication as publication  # noqa: E402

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


def fixture_bundle(repo, mutation="", run=RUN):
    root, commit, template = repo
    source = io.BytesIO()
    with zipfile.ZipFile(source, "w") as archive:
        for name in git(root, "ls-files").splitlines():
            item = zipfile.ZipInfo(name)
            item.external_attr = (0o100755 if mutation == "mode" else 0o100644) << 16
            data = (root / name).read_bytes()
            if mutation == "source" and name == "example.txt":
                data = b"modified\n"
            archive.writestr(item, data)
    files = {ARCHIVE: source.getvalue(), SBOM: b'{"fixture":true}'}
    digests = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    manifest = dict(template, tests="Candidate", commit=commit, ci_run=run, sha256=digests[ARCHIVE],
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


def asset(name, data):
    return {"name": name, "size": len(data), "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
            "state": "uploaded", "browser_download_url": f"{publication.REPO}/releases/download/v1.2.3/{name}"}


@pytest.mark.parametrize("change", ["duplicate", "absent", "digest", "state", "size", "browser_download_url"])
def test_publication_requires_unique_complete_and_correct_metadata(change):
    row = asset("archive.zip", b"archive")
    release = {"assets": [row]}
    if change == "duplicate":
        release["assets"].append(row)
    elif change == "absent":
        release["assets"].clear()
    else:
        row[change] = "unexpected"
    with pytest.raises(ValueError):
        publication.check_assets(release, "v1.2.3", {"archive.zip": b"archive"})


@pytest.mark.parametrize("linked", [False, True])
def test_published_inventory_reproduces_the_tagged_history_and_checks_notes(repo, monkeypatch, linked):
    root, _, template = repo
    template.update(release_title="Example", release_notes="notes.md")
    (root / "release-manifest.template.json").write_text(json.dumps(template))
    if linked:
        (root / "guide.md").write_text("Guide")
    (root / "notes.md").write_text("Notes from Git\n" + ("[Guide](guide.md#start)\n" if linked else ""))
    folder = root / "docs/requirements"
    folder.mkdir(parents=True)
    ids = [f"REQ-QA-{i:04d}" for i in range(1, 6)]
    (folder / "register.json").write_text(json.dumps([{"id": identity} for identity in ids]))
    statuses = folder / "status.json"
    statuses.write_text("{}")
    git(root, "add", ".")
    git(root, "commit", "-qm", "Base")
    git(root, "tag", "v1.2.2")
    statuses.write_text(json.dumps({key: {"status": "PASS", "evidence": ["example.txt"]} for key in ids}))
    git(root, "commit", "-qam", "Five passes")
    git(root, "tag", "v1.2.3")
    commit = git(root, "rev-parse", "HEAD")
    ci = RUN.split("/attempts/")[0]
    bundle, _ = fixture_bundle((root, commit, template), run=ci)
    with zipfile.ZipFile(bundle) as archive:
        rows = []
        for name in archive.namelist():
            data = archive.read(name)
            (root / name).write_bytes(data)
            rows.append(asset(name, data))
    inventory = subprocess.check_output([
        sys.executable, str(Path(publication.__file__).with_name("release_cadence.py")),
        "--published-tag", "v1.2.2", "--inventory",
    ], cwd=root)
    release = {"draft": False, "prerelease": False, "tag_name": "v1.2.3", "name": "Example",
               "html_url": publication.REPO + "/releases/tag/v1.2.3", "target_commitish": commit,
               "body": "Evidence\n\nNotes from Git\n\nMobile status", "assets": [
                   *rows, asset("client.apk", b"separate"), asset("pass-v1.2.3.json", inventory)]}
    monkeypatch.setattr(check, "validate_sbom", lambda *_: None)
    args = root, commit, "v1.2.2", ci
    if linked:
        url = f"{publication.REPO}/blob/{commit}/guide.md#start"
        release["body"] = f"Evidence\n\nNotes from Git\n[Guide]({url})\n\nMobile status"
        for wrong in ("guide.md#start", url.replace(commit, "main"), url.replace("#start", "#other")):
            with pytest.raises(ValueError, match="Published notes differ"):
                publication.verify({**release, "body": release["body"].replace(url, wrong)}, *args)
    result = publication.verify(release, *args)
    assert result["added"] == ids and result["lost"] == [] and result["pass_count"] == 5
    assert len(result["matched_assets"]) == 6
    for field, value in [("draft", True), ("prerelease", True), ("target_commitish", "main"),
                         ("body", "Other notes"), ("tag_name", "v1.2.4")]:
        with pytest.raises(ValueError):
            publication.verify({**release, field: value}, *args)
    release["assets"][-1] = asset("pass-v1.2.3.json", b"{}")
    with pytest.raises(ValueError, match="pass-v1.2.3.json"):
        publication.verify(release, *args)


@pytest.mark.parametrize("link", ["../../outside.md", "unknown.md", "local.md"])
def test_invalid_publication_link_is_rejected(repo, link):
    root, _, _ = repo
    (root / "notes.md").write_text(f"[Guide]({link})")
    git(root, "add", "notes.md")
    git(root, "commit", "-qm", "Notes")
    (root / "local.md").write_text("Untracked")
    with pytest.raises(ValueError, match="documentation link"):
        publication.published_notes(root, git(root, "rev-parse", "HEAD"), "notes.md")
