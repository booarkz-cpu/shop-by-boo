"""Audit reports distinguish checked consistency from declared product acceptance."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT))
from scripts.audit import run_full_audit as audit  # noqa: E402


def sample():
    item = {"id": "REQ-QA-0001", "lines": [1, 1], "sha": "a" * 12, "path": "Source",
            "text": "Full source wording without abbreviation.", "product": "Все три"}
    register = [{key: item[key] for key in ("id", "lines", "sha", "path")}]
    return item, register


def test_inventory_keeps_full_source_and_does_not_promote_declared_pass_to_execution():
    item, register = sample()
    rows = audit.checklist(ROOT, [item], register, {
        item["id"]: {"status": "PASS", "evidence": ["tests/example.py"], "note": "Historic declaration"}})
    assert len(rows) == 1
    assert rows[0]["source"]["text"] == item["text"]
    assert rows[0]["declared_status"] == "PASS"
    assert rows[0]["execution_in_this_audit"] is None
    assert rows[0]["acceptance_criteria"] is None
    assert rows[0]["dependencies"] is None


@pytest.mark.parametrize("mutation", ["missing", "hash", "range", "unknown", "duplicate"])
def test_missing_or_replaced_source_identity_cannot_produce_a_complete_checklist(mutation):
    item, register = sample()
    statuses = {}
    if mutation == "missing":
        register = []
    elif mutation == "hash":
        register[0]["sha"] = "b" * 12
    elif mutation == "range":
        register[0]["lines"] = [2, 2]
    elif mutation == "unknown":
        statuses = {"REQ-QA-9999": {"status": "PASS"}}
    else:
        register += register
    with pytest.raises(ValueError, match="Canonical requirements"):
        audit.checklist(ROOT, [item], register, statuses)


def test_command_failure_and_timeout_have_real_nonzero_results(tmp_path):
    failed = audit.run_check(tmp_path, [sys.executable, "-c", "print('failed check'); raise SystemExit(7)"])
    assert failed["exit_code"] == 7
    assert failed["status"] == "FAIL"
    assert "failed check" in failed["output"]
    timed = audit.run_check(tmp_path, [sys.executable, "-c", "import time; time.sleep(10)"], timeout=0.05)
    assert timed["exit_code"] == 124
    assert timed["reason"] == "timeout"
    assert timed["status"] == "FAIL"


def test_command_logs_remove_known_secrets_and_basic_http_credentials(tmp_path, monkeypatch):
    monkeypatch.setenv("AUDIT_FIXTURE_TOKEN", "fixture-secret-value-123")
    result = audit.run_check(tmp_path, [sys.executable, "-c",
        "print('fixture-secret-value-123 https://user:password@example.org/ Authorization: Bearer abc123')"])
    assert result["exit_code"] == 0
    assert "fixture-secret-value-123" not in result["output"]
    assert "user:password" not in result["output"]
    assert "abc123" not in result["output"]
    assert "[REDACTED]" in result["output"]


def fixture_run(tmp_path, monkeypatch, *, code=0, corrupt=False):
    item, register = sample()
    rows = audit.checklist(tmp_path, [item], register, {
        item["id"]: {"status": "NOT_TESTED", "note": "The fixture only executes a consistency check."}})
    (tmp_path / "fixture.py").write_text(f"print('consistency fixture'); raise SystemExit({code})", encoding="utf-8")
    monkeypatch.setattr(audit, "CHECKS", (("fixture", "fixture.py"),))
    def collect(root):
        if corrupt:
            raise ValueError("Broken source inventory")
        return rows, {"ready": False, "pending": [{"id": item["id"]}], "flags": {"signed": False}}
    monkeypatch.setattr(audit, "collect", collect)
    return tmp_path / "artifacts/audit"


def test_failed_check_still_retains_machine_readable_report_and_log(tmp_path, monkeypatch):
    output = fixture_run(tmp_path, monkeypatch, code=7)
    assert audit.main([], tmp_path) == 1
    report = json.loads((output / "checklist-results.json").read_text(encoding="utf-8"))
    assert report["checks"][0]["exit_code"] == 7
    assert not report["audit_passed"]
    assert report["checklist_complete"]
    assert (output / "logs/fixture.txt").read_text(encoding="utf-8").startswith("consistency fixture")
    assert "FAIL" in (output / "FULL_AUDIT_REPORT.md").read_text(encoding="utf-8")


def test_green_consistency_keeps_unfinished_products_and_strict_release_gate(tmp_path, monkeypatch):
    output = fixture_run(tmp_path, monkeypatch)
    assert audit.main([], tmp_path) == 0
    report = json.loads((output / "checklist-results.json").read_text(encoding="utf-8"))
    assert report["audit_passed"]
    assert not report["full_product_verification"]
    assert not report["release_readiness_declarations"]["ready"]
    assert report["requirements"][0]["declared_status"] == "NOT_TESTED"
    assert report["test_counts"] is None
    assert report["skipped_tests"] is None
    assert audit.main(["--require-ready"], tmp_path) == 1


def test_invalid_inventory_is_reported_as_failure_with_no_false_completeness(tmp_path, monkeypatch):
    output = fixture_run(tmp_path, monkeypatch, corrupt=True)
    assert audit.main([], tmp_path) == 1
    report = json.loads((output / "checklist-results.json").read_text(encoding="utf-8"))
    assert not report["checklist_complete"]
    assert not report["audit_passed"]
    assert report["errors"] == ["Broken source inventory"]


def test_runtime_report_creation_does_not_make_committed_source_metadata_stale(tmp_path, monkeypatch):
    from scripts.audit import requirements_register as register
    monkeypatch.setattr(register, "ROOT", tmp_path)
    item, _ = sample()
    item.update({"prefix": "QA", "files": ["artifacts/audit/FULL_AUDIT_REPORT.md"]})
    item["files"].extend(["artifacts/audit/checklist-results.json", "artifacts/audit/unknown.json"])
    before = register.render([item], {})
    assert before.count("формируется при запуске аудита") == 2
    assert "`artifacts/audit/unknown.json` — нет" in before
    artifact = tmp_path / "artifacts/audit/FULL_AUDIT_REPORT.md"
    artifact.parent.mkdir(parents=True)
    artifact.write_text("A real generated audit output.", encoding="utf-8")
    assert register.render([item], {}) == before


@pytest.mark.parametrize("mutation", [
    "valid", "missing", "duplicate", "columns", "header", "extra",
    "id", "wording", "section", "criteria", "dependencies", "status", "evidence", "test", "note", "date", "version",
])
def test_acceptance_inventory_rejects_drift(tmp_path, mutation):
    item, register = sample()
    item["text"] = "Source | wording"
    requirements = audit.checklist(tmp_path, [item], register, {
        item["id"]: {"status": "PASS", "evidence": ["tests/example.py"], "note": "Note | example",
                     "acceptance_criteria": "Criteria", "dependencies": "REQ-QA-0002"}})
    content = audit.render_acceptance_inventory(requirements)
    header, row = content.rstrip("\n").rsplit("\n", 1)
    header += "\n"
    row += "\n"
    fields = ["id", "wording", "section", "criteria", "dependencies", "status",
              "evidence", "test", "note", "date", "version"]
    if mutation in fields:
        cells = row[2:-3].split(" | ")
        assert len(cells) == len(fields)
        cells[fields.index(mutation)] = "Changed" if mutation != "id" else "REQ-QA-9999"
        content = header + "| " + " | ".join(cells) + " |\n"
    elif mutation == "columns":
        content = header + row.rstrip() + " extra |\n"
    elif mutation == "missing":
        content = header
    elif mutation == "duplicate":
        content += row
    elif mutation == "header":
        content = content.replace("Evidence note", "Deployment result")
    elif mutation == "extra":
        content += "| UNKNOWN | invented result |\n"
    path = tmp_path / "docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md"
    path.parent.mkdir()
    path.write_text(content, encoding="utf-8")
    if mutation == "valid":
        audit.validate_acceptance_inventory(tmp_path, requirements)
    else:
        with pytest.raises(ValueError, match="[Aa]cceptance inventory"):
            audit.validate_acceptance_inventory(tmp_path, requirements)


def test_acceptance_inventory_cli_regenerates_deterministically(tmp_path, monkeypatch):
    item, register = sample()
    item["text"] = "Full source | wording <example>"
    rows = audit.checklist(tmp_path, [item], register, {
        item["id"]: {"status": "PASS", "evidence": ["tests/example.py"], "note": "Historic"}})
    calls = []

    def collect(root, *, validate_inventory=True):
        calls.append(validate_inventory)
        assert root == tmp_path
        return rows, {}

    monkeypatch.setattr(audit, "collect", collect)
    path = tmp_path / "docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md"
    path.parent.mkdir()
    path.write_text("stale", encoding="utf-8")
    assert audit.main(["--write-acceptance-inventory"], tmp_path) == 0
    first = path.read_bytes()
    assert r"Full source \| wording &lt;example&gt;" in first.decode("utf-8")
    assert audit.main(["--write-acceptance-inventory"], tmp_path) == 0
    assert path.read_bytes() == first
    assert calls == [False, False]
    assert not (tmp_path / "artifacts").exists()
    audit.validate_acceptance_inventory(tmp_path, rows)


def test_requirement_totals_distinguish_zero_from_missing_inventory(tmp_path, monkeypatch):
    output = fixture_run(tmp_path, monkeypatch, code=7)
    assert audit.main([], tmp_path) == 1
    data = output / "checklist-results.json"
    markdown = output / "FULL_AUDIT_REPORT.md"
    counts = json.loads(data.read_text(encoding="utf-8"))["requirement_counts"]
    assert counts["FAIL"] == 0
    assert counts["NOT_TESTED"] == sum(counts.values()) == 1
    assert "| FAIL | 0 |" in markdown.read_text(encoding="utf-8")

    fixture_run(tmp_path, monkeypatch, corrupt=True)
    assert audit.main([], tmp_path) == 1
    assert json.loads(data.read_text(encoding="utf-8"))["requirement_counts"] is None
    assert "| FAIL | 0 |" not in markdown.read_text(encoding="utf-8")


def test_unknown_status_cannot_disappear_from_totals(tmp_path, monkeypatch):
    output = fixture_run(tmp_path, monkeypatch)
    rows, readiness = audit.collect(tmp_path)
    rows[0]["declared_status"] = "UNKNOWN"
    monkeypatch.setattr(audit, "collect", lambda root: (rows, readiness))
    assert audit.main([], tmp_path) == 1
    report = json.loads((output / "checklist-results.json").read_text(encoding="utf-8"))
    assert report["requirement_counts"] is None
    assert not report["checklist_complete"]
    assert report["errors"] == ["Invalid requirement status in checklist"]


@pytest.mark.parametrize("record", [
    None, {}, {"status": ["PASS"]}, {"status": " ", "note": "Explanation"}, {"note": "Unreviewed source"}, {"status": "NOT_TESTED"},
    {"status": "NOT_TESTED", "note": "   "}, {"status": "NOT_IMPLEMENTED", "note": []},
    {"status": "BLOCKED_EXTERNAL", "note": None}, {"status": "FAIL", "note": 1},
    {"status": "PASS", "evidence": ["  "]}, {"status": "PASS", "evidence": "path"},
])
def test_inventory_rejects_an_implicit_status_or_unexplained_outcome(record):
    item, register = sample()
    identity = item["id"]
    with pytest.raises(ValueError, match=identity):
        audit.checklist(ROOT, [item], register, {} if record is None else {identity: record})


def test_entire_register_has_explicit_decisions_and_verifiable_references():
    rows, readiness = audit.collect(ROOT)
    records = json.loads((ROOT / "docs/requirements/status.json").read_text())
    assert {row["id"] for row in rows} == set(records)
    pending = {entry["id"]: entry["note"] for entry in readiness["pending"]}
    for row in rows:
        key = row["id"]
        assert row["declared_status"] == records[key]["status"]
        if key in pending:
            assert pending[key].strip() == row["note"].strip() != ""
        if row["declared_status"] == "PASS":
            assert row["declared_evidence"]
        for ref in row["declared_evidence"]:
            target = (ROOT / ref.split("::")[0].split("#")[0]).resolve()
            assert target.is_relative_to(ROOT) and target.exists(), (key, ref)


@pytest.mark.parametrize("damage", [
    "commit", "source", "totals", "exit", "path", "command", "missing-check",
    "checksum", "missing-log", "markdown", "duplicate-key", "scope",
])
def test_saved_audit_detects_damage_without_replacing_evidence(tmp_path, monkeypatch, damage):
    output = fixture_run(tmp_path, monkeypatch)
    monkeypatch.setattr(audit, "git_value", lambda *args: "a" * 40)
    assert audit.main([], tmp_path) == 0
    assert audit.main(["--verify-results"], tmp_path) == 0
    path = output / "checklist-results.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    check = report["checks"][0]
    log = output / check["log_path"]
    if damage == "commit":
        report["run"]["commit"] = "b" * 40
    elif damage == "source":
        report["requirements"][0]["source"]["text"] = "changed"
    elif damage == "totals":
        report["requirement_counts"]["PASS"] += 1
    elif damage == "exit":
        check["exit_code"] = 1
    elif damage == "path":
        check["log_path"] = "../fixture.txt"
    elif damage == "command":
        check["command"][1] = "other.py"
    elif damage == "missing-check":
        report["checks"].clear()
    elif damage == "checksum":
        log.write_bytes(b"edited")
    elif damage == "missing-log":
        log.unlink()
    elif damage == "scope":
        report["full_product_verification"] = True
    content = json.dumps(report)
    if damage == "duplicate-key":
        content = '{"audit_passed":false,' + content[1:]
    path.write_text(content, encoding="utf-8")
    markdown = output / "FULL_AUDIT_REPORT.md"
    markdown.write_text("changed" if damage == "markdown" else audit.render(report), encoding="utf-8")
    before = {p: p.read_bytes() for p in output.rglob("*") if p.is_file()}
    assert audit.main(["--verify-results"], tmp_path) == 1
    assert before == {p: p.read_bytes() for p in output.rglob("*") if p.is_file()}
