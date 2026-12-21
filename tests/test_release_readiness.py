"""Readiness fixtures validate refusal behavior; they are not production verification evidence."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from scripts.audit.check_release_readiness import FLAGS, PUBLISHED_TAG, inspect, main  # noqa: E402


def write(root, *, state="PASS", flags=True, evidence=True, tag="v999.0.0"):
    path = root / "docs/requirements"
    path.mkdir(parents=True, exist_ok=True)
    (path / "register.json").write_text(json.dumps([{"id": "REQ-QA-0001"}]), encoding="utf-8")
    record = {"status": state, "evidence": ["evidence.txt"] if evidence else [], "note": "Fixture decision"}
    (path / "status.json").write_text(json.dumps({"REQ-QA-0001": record}), encoding="utf-8")
    (root / "evidence.txt").write_text("Parser fixture, not production evidence.", encoding="utf-8")
    (root / "release-manifest.template.json").write_text(
        json.dumps({"distribution_tag": tag, **dict.fromkeys(FLAGS, flags)}), encoding="utf-8")


@pytest.mark.parametrize("state", ["PARTIAL", "FAIL", "NOT_IMPLEMENTED", "NOT_TESTED",
                                 "BLOCKED_EXTERNAL", "BLOCKED_SECRETS", "SOURCE_UNAVAILABLE"])
def test_every_unfinished_or_blocked_requirement_prevents_a_new_release(tmp_path, state):
    write(tmp_path, state=state)
    assert not inspect(tmp_path)["ready"]
    assert main(["--require-ready"], tmp_path) == 1
    assert main(["--new-release-only"], tmp_path) == 1


def test_verification_flags_must_be_boolean_true_not_strings(tmp_path):
    write(tmp_path, flags="true")
    assert not inspect(tmp_path)["ready"]
    assert main(["--require-ready"], tmp_path) == 1


def test_missing_evidence_or_unknown_source_records_cannot_pass(tmp_path):
    write(tmp_path, evidence=False)
    with pytest.raises(ValueError, match="without evidence"):
        inspect(tmp_path)
    write(tmp_path)
    (tmp_path / "evidence.txt").unlink()
    with pytest.raises(ValueError, match="evidence path"):
        inspect(tmp_path)
    status = tmp_path / "docs/requirements/status.json"
    status.write_text(json.dumps({"REQ-QA-9999": {"status": "PASS"}}), encoding="utf-8")
    with pytest.raises(ValueError, match="without source"):
        inspect(tmp_path)


def test_duplicate_trace_ids_are_refused(tmp_path):
    write(tmp_path)
    (tmp_path / "docs/requirements/register.json").write_text(
        json.dumps([{"id": "REQ-QA-0001"}, {"id": "REQ-QA-0001"}]), encoding="utf-8")
    with pytest.raises(ValueError, match="duplicated"):
        inspect(tmp_path)


def test_published_tag_exception_does_not_report_readiness(tmp_path):
    write(tmp_path, state="PARTIAL", flags=False, tag=PUBLISHED_TAG)
    assert main(["--new-release-only"], tmp_path) == 0
    assert not inspect(tmp_path)["ready"]
    assert main(["--require-ready"], tmp_path) == 1


def test_published_tag_exception_keeps_machine_readable_output(tmp_path, capsys):
    write(tmp_path, state="PARTIAL", flags=False, tag=PUBLISHED_TAG)
    assert main(["--new-release-only", "--json"], tmp_path) == 0
    result = capsys.readouterr()
    report = json.loads(result.out)
    assert report["distribution_tag"] == PUBLISHED_TAG and report["ready"] is False
    assert "Existing immutable published tag" in result.err


def test_complete_declarations_are_distinct_from_real_product_verification(tmp_path):
    write(tmp_path)
    assert inspect(tmp_path)["ready"]
    assert main(["--require-ready"], tmp_path) == 0


def test_missing_status_record_is_not_silently_treated_as_pass(tmp_path):
    write(tmp_path)
    status = tmp_path / "docs/requirements/status.json"
    status.write_text("{}", encoding="utf-8")
    report = inspect(tmp_path)
    assert report["counts"]["NOT_TESTED"] == 1
    assert report["pending"][0]["id"] == "REQ-QA-0001"
    assert not report["ready"]
    assert main(["--new-release-only"], tmp_path) == 1


@pytest.mark.parametrize(("issue", "previous", "candidate"), [
    (541, "v28.161.0", "v29.1.0"),
    (558, "v29.1.0", "v29.2.0"),
    (576, "v29.2.0", "v29.3.0"),
    (656, "v29.3.0", "v29.4.0"),
    (605, "v29.4.0", "v29.5.0"),
    (594, "v29.5.0", "v29.6.0"),
    (708, "v29.6.0", "v29.7.0"),
    (759, "v29.7.0", "v29.8.0"),
    (761, "v29.8.0", "v29.9.0"),
])
def test_owner_approval_is_bound_to_one_distribution_transition_and_tree(tmp_path, monkeypatch, capsys, issue, previous, candidate):
    from scripts.audit import check_release_readiness as policy

    def git(*args):
        subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.test", *args],
                       cwd=tmp_path, check=True, capture_output=True)

    write(tmp_path, state="PARTIAL", flags=False, tag=candidate)
    policy_file = tmp_path / "scripts/audit/check_release_readiness.py"
    policy_file.parent.mkdir(parents=True)
    policy_file.write_text(Path(policy.__file__).read_text())
    workflow = tmp_path / ".github/workflows/ci.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text("name: original\n")
    git("init", "-q")
    git("add", ".")
    git("commit", "-qm", "Candidate")

    attribute = f"ISSUE_{issue}_TREE_SHA256"
    approved = policy.candidate_tree_digest(tmp_path, issue=issue)
    policy_file.write_text(policy_file.read_text().replace(getattr(policy, attribute), approved))
    git("commit", "-qam", "Record acceptance")
    monkeypatch.setattr(policy, attribute, approved)
    release = ["--new-release-only", "--published-tag", previous]
    assert main(release, tmp_path) == 0
    capsys.readouterr()
    assert main([*release, "--json"], tmp_path) == 0
    result = capsys.readouterr()
    report = json.loads(result.out)
    assert report["distribution_tag"] == candidate and report["ready"] is False
    assert f"Issue #{issue}: distribution acceptance matches" in result.err
    assert main(["--require-ready"], tmp_path) == 1
    assert main(["--new-release-only", "--published-tag", "v28.160.0"], tmp_path) == 1

    other_digest = policy.ISSUE_558_TREE_SHA256 if issue == 541 else policy.ISSUE_541_TREE_SHA256
    policy_file.write_text(policy_file.read_text().replace(other_digest, "f" * 64))
    git("commit", "-qam", "Alter another decision")
    assert main(release, tmp_path) == 1
    git("revert", "--no-edit", "HEAD")
    assert main(release, tmp_path) == 0

    workflow.write_text("name: changed\n")
    assert main(release, tmp_path) == 1
    git("commit", "-qam", "Alter the build workflow")
    assert main(release, tmp_path) == 1
    assert main(["--new-release-only", "--published-tag", candidate], tmp_path) == 0
    assert main(["--require-ready"], tmp_path) == 1


def test_each_verification_flag_is_individually_required(tmp_path):
    for missing in FLAGS:
        write(tmp_path)
        manifest = tmp_path / "release-manifest.template.json"
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data[missing] = False
        manifest.write_text(json.dumps(data), encoding="utf-8")
        report = inspect(tmp_path)
        assert report["flags"][missing] is False
        assert not report["ready"]
        assert main(["--new-release-only"], tmp_path) == 1


def test_conflicting_manifest_flags_prevent_release(tmp_path):
    write(tmp_path)
    manifest = tmp_path / "release-manifest.template.json"
    manifest.write_text('{"signed": false, ' + manifest.read_text()[1:])
    assert main(["--require-ready"], tmp_path) == 1
