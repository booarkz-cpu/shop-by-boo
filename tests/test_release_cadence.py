"""The release counter uses transitions of unique IDs, even when the net total differs."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/audit/release_cadence.py"


def git(repo, *args):
    return subprocess.check_output(["git", *args], cwd=repo, text=True).strip()


def snapshot(repo, passed):
    requirements = repo / "docs/requirements"
    requirements.mkdir(parents=True, exist_ok=True)
    identities = [f"REQ-QA-{number:04}" for number in range(1, 9)]
    (requirements / "register.json").write_text(json.dumps([{"id": key} for key in identities]))
    (requirements / "status.json").write_text(json.dumps({
        identities[number - 1]: {"status": "PASS", "evidence": ["docs/requirements/register.json"]}
        for number in passed
    }))
    git(repo, "add", "docs")
    git(repo, "commit", "-qm", "Snapshot")
    return git(repo, "rev-parse", "HEAD")


@pytest.fixture
def history(tmp_path):
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.name", "Cadence Test")
    git(tmp_path, "config", "user.email", "release@example.test")
    baseline = snapshot(tmp_path, [1, 2])
    git(tmp_path, "tag", "-a", "v1.0.0", "-m", "Published")
    return tmp_path, baseline


def audit(repo, *args):
    return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=repo, capture_output=True, text=True)


def test_counts_gains_and_losses_separately_and_resets_after_the_next_tag(history):
    repo, baseline = history
    head = snapshot(repo, [2, 3, 4, 5, 6, 7])
    result = audit(repo, "--published-tag", "v1.0.0", "--require-five")
    assert result.returncode == 1
    assert "REQ-QA-0001" in result.stderr
    assert json.loads(result.stdout) == {
        "published_tag": "v1.0.0", "published_commit": baseline, "candidate_commit": head,
        "baseline_pass": 2, "candidate_pass": 6, "added": [f"REQ-QA-{i:04}" for i in range(3, 8)],
        "lost": ["REQ-QA-0001"], "threshold": 5, "threshold_reached": False,
    }
    git(repo, "tag", "v1.1.0")
    snapshot(repo, [2, 3, 4, 5, 6, 7, 8])
    next_cycle = audit(repo, "--published-tag", "v1.1.0", "--require-five")
    assert next_cycle.returncode == 1
    assert json.loads(next_cycle.stdout)["added"] == ["REQ-QA-0008"]


def test_four_distinct_gains_reported_below_threshold(history):
    repo, _ = history
    head = snapshot(repo, [1, 2, 3, 4, 5, 6])
    result = audit(repo, "--published-tag", "v1.0.0", "--candidate", head)
    assert result.returncode == 0
    assert json.loads(result.stdout)["threshold_reached"] is False
    assert audit(repo, "--published-tag", "v1.0.0", "--require-five").returncode == 1


@pytest.mark.parametrize("tag", ["mobile-v3.9.2", "client-v1.10.3", "v1.0.0-rc.1", "v9.9.9"])
def test_requires_a_real_distribution_tag(history, tag):
    repo, _ = history
    assert audit(repo, "--published-tag", tag).returncode == 1


def test_refuses_unrelated_history_and_pass_without_evidence(history):
    repo, baseline = history
    snapshot(repo, [1, 2, 3])
    git(repo, "tag", "v1.1.0")
    assert audit(repo, "--published-tag", "v1.1.0", "--candidate", baseline).returncode == 1
    path = repo / "docs/requirements/status.json"
    states = json.loads(path.read_text())
    states["REQ-QA-0003"]["evidence"] = []
    path.write_text(json.dumps(states))
    git(repo, "add", str(path))
    git(repo, "commit", "-qm", "Missing proof")
    bad = audit(repo, "--published-tag", "v1.0.0")
    assert bad.returncode == 1 and "without evidence" in bad.stderr


def test_publisher_checks_cadence_before_packaging_and_keeps_full_readiness():
    workflow = (ROOT / ".github/workflows/publish-release.yml").read_text()
    cadence = workflow.index("scripts/audit/release_cadence.py")
    readiness = workflow.index("check_release_readiness.py --new-release-only")
    assert cadence < readiness < workflow.index("scripts/package-distribution.py")
    assert workflow.index("releases/latest") < cadence
    assert '--published-tag "$published" --candidate HEAD --require-five' in workflow


@pytest.mark.parametrize(("published", "target", "gains", "lost", "expected", "shallow"), [
    ("v1.0.0", "v1.1.0", 4, False, 1, "false"),
    ("v1.0.0", "v1.1.0", 5, False, 0, "false"),
    ("v1.0.0", "v1.1.0", 5, True, 1, "false"),
    ("v1.0.0", "v1.0.0", 0, False, 0, "true"),
    ("client-v1.10.3", "v1.1.0", 5, False, 1, "true"),
])
def test_publication_step_in_a_shallow_checkout(history, published, target, gains, lost, expected, shallow):
    repo, _ = history
    git(repo, "branch", "-M", "main")
    if gains:
        snapshot(repo, range(2 if lost else 1, 3 + gains))
    scripts = repo / "scripts/audit"
    scripts.mkdir(parents=True)
    for path in (SCRIPT, SCRIPT.with_name("requirements_register.py")):
        shutil.copyfile(path, scripts / path.name)
    (repo / "release-manifest.template.json").write_text(json.dumps({"distribution_tag": target}))
    git(repo, "add", "scripts", "release-manifest.template.json")
    git(repo, "commit", "-qm", "Candidate")
    checkout = repo / "shallow"
    git(repo, "clone", "-q", "--depth=1", "--no-tags", "--branch", "main", repo.as_uri(), str(checkout))
    assert git(checkout, "rev-parse", "--is-shallow-repository") == "true"
    fake_tools = repo / "test-bin"
    fake_tools.mkdir()
    gh = fake_tools / "gh"
    gh.write_text("#!/bin/sh\nprintf '%s\\n' \"$TEST_PUBLISHED_TAG\"\n")
    gh.chmod(0o755)
    workflow = yaml.safe_load((ROOT / ".github/workflows/publish-release.yml").read_text())
    step = next(item for item in workflow["jobs"]["release"]["steps"]
                if item["name"] == "Count new PASS requirements since the published distribution")
    outputs = repo / "step-outputs"
    result = subprocess.run(["bash", "-c", step["run"]], cwd=checkout, capture_output=True, text=True,
                            env={**os.environ, "PATH": str(fake_tools) + os.pathsep + os.environ["PATH"],
                                 "GITHUB_REPOSITORY": "example/project", "TEST_PUBLISHED_TAG": published,
                                 "GITHUB_OUTPUT": str(outputs)})
    assert result.returncode == expected, result.stderr
    if expected == 0:
        assert outputs.read_text().splitlines() == [f"published_tag={published}"]
    assert git(checkout, "rev-parse", "--is-shallow-repository") == shallow
    if shallow == "false":
        report = json.loads(result.stdout)
        assert len(report["added"]) == gains
        assert report["lost"] == (["REQ-QA-0001"] if lost else [])


def test_inventory_uses_selected_commit_and_includes_retained_ids(history):
    repo, _ = history
    head = snapshot(repo, [2, 4])
    snapshot(repo, [1, 3])
    result = audit(repo, "--published-tag", "v1.0.0", "--candidate", head, "--inventory")
    assert result.returncode == 0, result.stderr
    report = json.loads(result.stdout)
    assert report["added"] == ["REQ-QA-0004"] and report["lost"] == ["REQ-QA-0001"]
    assert list(report["declared_pass"]) == ["REQ-QA-0002", "REQ-QA-0004"]
    assert report["evidence_urls"]["docs/requirements/register.json"].endswith(
        f"/blob/{head}/docs/requirements/register.json")
    assert report["product_verification"] is False
    assert len(report["pending"]) == 6 and set(report["pending"].values()) == {"NOT_TESTED"}


def test_inventory_refuses_untracked_proof(history):
    repo, _ = history
    path = repo / "docs/requirements/status.json"
    states = json.loads(path.read_text())
    states["REQ-QA-0001"]["evidence"] = ["local-only.md"]
    path.write_text(json.dumps(states))
    git(repo, "commit", "-qam", "Reference an untracked file")
    (repo / "local-only.md").write_text("Not in the committed tree")
    bad = audit(repo, "--published-tag", "v1.0.0", "--inventory")
    assert bad.returncode == 1 and "local-only.md" in bad.stderr


def test_release_version_required_at_five_gains(history):
    repo, _ = history

    def check(tag):
        manifest = "release-manifest.template.json"
        (repo / manifest).write_text(json.dumps({"distribution_tag": tag}))
        git(repo, "add", manifest)
        git(repo, "commit", "--allow-empty", "-qm", "Distribution")
        return audit(repo, "--published-tag", "v1.0.0", "--check-version").returncode

    snapshot(repo, [1, 2, 3, 4, 5, 6])
    assert check("v1.0.0") == 0
    assert check("v1.1.0") == 1
    snapshot(repo, [2, 3, 4, 5, 6, 7])
    assert check("v1.0.0") == 0
    assert check("v1.1.0") == 1
    snapshot(repo, [1, 2, 3, 4, 5, 6, 7])
    assert check("v1.0.0") == 1
    assert check("v0.9.0") == 1
    assert check("v1.1.0") == 0


@pytest.mark.parametrize("flag", ["--require-five", "--check-version"])
@pytest.mark.parametrize("proof", [
    "local-only.md", "docs/requirements/register.json::unknown_test", "   ", None,
    "docs/requirements/register.json::", "docs/requirements::test",
])
def test_five_gains_must_have_resolvable_evidence_in_candidate(history, flag, proof):
    repo, _ = history
    snapshot(repo, range(1, 8))
    statuses = repo / "docs/requirements/status.json"
    records = json.loads(statuses.read_text())
    records["REQ-QA-0007"]["evidence"] = [proof]
    statuses.write_text(json.dumps(records))
    (repo / "release-manifest.template.json").write_text(json.dumps({"distribution_tag": "v1.1.0"}))
    git(repo, "add", "docs", "release-manifest.template.json")
    git(repo, "commit", "-qm", "Five gains with an invalid fifth reference")
    candidate = git(repo, "rev-parse", "HEAD")
    (repo / "local-only.md").write_text("Proof in a later commit")
    git(repo, "add", "local-only.md")
    git(repo, "commit", "-qm", "Later proof")
    result = audit(repo, "--published-tag", "v1.0.0", "--candidate", candidate, flag)
    assert result.returncode == 1
    assert "REQ-QA-0007" in result.stderr and candidate in result.stderr
    assert "Traceback" not in result.stderr


@pytest.mark.parametrize(("source", "expected_line"), [
    ('"""Example:\ndef test_proof(): pass\n"""\n', None),
    ("def test_proof():\n", None),
    ("def test_proof(): pass\ndef test_proof(): pass\n", None),
    ("def wrapper():\n    def test_proof(): pass\n", None),
    ("\n\n@marker\nasync def test_proof(): pass\n", 4),
    ("\n\ndef test_proof (): pass\n", 3),
])
def test_evidence_selector_resolves_one_real_top_level_definition(history, source, expected_line):
    repo, _ = history
    snapshot(repo, range(1, 8))
    statuses = repo / "docs/requirements/status.json"
    records = json.loads(statuses.read_text())
    reference = "proof.py::test_proof"
    records["REQ-QA-0007"]["evidence"] = [reference]
    statuses.write_text(json.dumps(records))
    (repo / "proof.py").write_text(source)
    (repo / "release-manifest.template.json").write_text(json.dumps({"distribution_tag": "v1.1.0"}))
    git(repo, "add", "docs", "proof.py", "release-manifest.template.json")
    git(repo, "commit", "-qm", "Evidence selector")
    head = git(repo, "rev-parse", "HEAD")
    (repo / "proof.py").write_text("def test_proof(): pass\n")
    for flag in ("--inventory", "--check-version", "--require-five"):
        result = audit(repo, "--published-tag", "v1.0.0", flag)
        if expected_line is None:
            assert result.returncode == 1
            assert reference in result.stderr and head in result.stderr and "REQ-QA-0007" in result.stderr
            assert "Traceback" not in result.stderr
        else:
            assert result.returncode == 0, result.stderr
            if flag == "--inventory":
                url = json.loads(result.stdout)["evidence_urls"][reference]
                assert url.endswith(f"/blob/{head}/proof.py#L{expected_line}")


@pytest.mark.parametrize("flag", ["--require-five", "--check-version", "--inventory"])
@pytest.mark.parametrize("duplicate", ["REQ-QA-0007", "status", "evidence"])
def test_conflicting_keys_cannot_supply_a_fifth_pass(history, flag, duplicate):
    repo, _ = history
    snapshot(repo, range(1, 8))
    path = repo / "docs/requirements/status.json"
    records = json.loads(path.read_text())
    last = records.pop("REQ-QA-0007")
    prefix = json.dumps(records)[:-1] + ', "REQ-QA-0007": '
    conflicts = {
        "REQ-QA-0007": '{"status":"FAIL"}, "REQ-QA-0007": ' + json.dumps(last),
        "status": '{"status":"FAIL", ' + json.dumps(last)[1:],
        "evidence": '{"evidence":[], ' + json.dumps(last)[1:],
    }
    path.write_text(prefix + conflicts[duplicate] + "}")
    (repo / "release-manifest.template.json").write_text(json.dumps({"distribution_tag": "v1.1.0"}))
    git(repo, "add", "docs", "release-manifest.template.json")
    git(repo, "commit", "-qm", "Conflicting fifth decision")
    result = audit(repo, "--published-tag", "v1.0.0", flag)
    assert result.returncode == 1 and not result.stdout
    assert "Duplicate" in result.stderr and duplicate in result.stderr and "Traceback" not in result.stderr
