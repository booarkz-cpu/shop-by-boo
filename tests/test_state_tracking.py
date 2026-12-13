"""REQ-GOV-0012: the live state documents are generated from the register and reject drift."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/audit/state_tracking.py"
DOCS = (
    ROOT / "docs/IMPLEMENTATION_STATUS.md",
    ROOT / "docs/MASTER_ROADMAP.md",
    ROOT / "docs/KNOWN_LIMITATIONS.md",
)


def run(*args: str):
    return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=ROOT, capture_output=True, text=True)


def test_committed_state_documents_match_the_register():
    result = run("--check")
    assert result.returncode == 0, result.stderr
    for path in DOCS:
        text = path.read_text(encoding="utf-8")
        assert text.startswith("# ") and "state_tracking.py" in text
        assert "днях" not in text or path.name != "MASTER_ROADMAP.md"


def test_a_stale_counter_is_rejected(tmp_path, monkeypatch):
    import importlib.util

    spec = importlib.util.spec_from_file_location("state_tracking", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    target = tmp_path / "docs"
    target.mkdir()
    monkeypatch.setattr(module, "DOCS", target)
    items, status = module.load()
    for name, contents in module.documents(items, status).items():
        (target / name).write_text(contents.replace("PASS", "PASS ", 1), encoding="utf-8")
    assert module.main(["--check"]) == 1


def test_every_blocked_requirement_is_listed():
    status = json.loads((ROOT / "docs/requirements/status.json").read_text(encoding="utf-8"))
    limits = (ROOT / "docs/KNOWN_LIMITATIONS.md").read_text(encoding="utf-8")
    blocked = [key for key, record in status.items() if record.get("status", "").startswith("BLOCKED_")]
    assert blocked
    for key in blocked:
        assert f"`{key}`" in limits
    roadmap = (ROOT / "docs/MASTER_ROADMAP.md").read_text(encoding="utf-8")
    missing = [key for key, record in status.items() if record.get("status") == "NOT_IMPLEMENTED"]
    for key in missing:
        assert f"`{key}`" in roadmap


def test_failure_only_area_stays_in_the_queue_and_counts_are_explicit():
    import importlib.util

    spec = importlib.util.spec_from_file_location("state_tracking", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    item = {"id": "REQ-QA-0001", "prefix": "QA"}
    title = module.register.AREA["QA"]
    failed = {item["id"]: {"status": "FAIL"}}
    assert f"| {title} | 0 | 0 | 0 | 0 | 1 |" in module.render_roadmap([item], failed)
    summary = module.render_status([item], failed)
    assert f"| {title} | 1 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |" in summary
    assert "| `FAIL` | 1 |" in summary
    assert "| `NOT_TESTED` | 0 |" in summary
    passed = {item["id"]: {"status": "PASS"}}
    assert "| `FAIL` | 0 |" in module.render_status([item], passed)
    assert f"| {title} |" not in module.render_roadmap([item], passed)
