"""The workload and completion documents use the same product scopes as the register."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = Path("scripts/audit/project_matrices.py")


class ProjectMatricesTest(unittest.TestCase):
    def test_committed_matrices_and_guidance_are_current(self):
        result = subprocess.run([sys.executable, SCRIPT, "--check"], cwd=ROOT, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        guide = (ROOT / "docs/PROJECT_BALANCED_DEVELOPMENT.md").read_text(encoding="utf-8")
        self.assertIn("](prompts/MASTER_PROMPT_V6.md?plain=1#L851)", guide)
        for name in ("PROJECT_WORKLOAD_MATRIX.md", "PROJECT_COMPLETION_MATRIX.md"):
            self.assertIn(f"]({name})", guide)

    def test_every_open_identity_links_once_to_its_exact_source_line(self):
        entries = json.loads((ROOT / "docs/requirements/register.json").read_text(encoding="utf-8"))
        status = json.loads((ROOT / "docs/requirements/status.json").read_text(encoding="utf-8"))
        expected = sorted((entry["id"], str(entry["lines"][0])) for entry in entries
                          if status.get(entry["id"], {}).get("status") not in
                          {"PASS", "NOT_APPLICABLE", "RETIRED_BY_OWNER"})
        workload = (ROOT / "docs/PROJECT_WORKLOAD_MATRIX.md").read_text(encoding="utf-8")
        actual = re.findall(r"\[(REQ-[A-Z]+-\d+)\]\(prompts/MASTER_PROMPT_V6\.md\?plain=1#L(\d+)\)", workload)
        self.assertEqual(sorted(actual), expected)

    def test_doc_link_checker_validates_the_file_for_source_view_links(self):
        checker = Path("scripts/check-doc-links.py")
        with tempfile.TemporaryDirectory() as directory:
            checkout = Path(directory)
            (checkout / checker.parent).mkdir()
            shutil.copy(ROOT / checker, checkout / checker)
            source = checkout / "Source text.md"
            source.write_text("first\nsecond\n", encoding="utf-8")
            (checkout / "README.md").write_text("[Source](Source%20text.md?plain=1#L2)\n", encoding="utf-8")
            passed = subprocess.run([sys.executable, checker], cwd=checkout, capture_output=True, text=True)
            self.assertEqual(passed.returncode, 0, passed.stdout)
            source.unlink()
            failed = subprocess.run([sys.executable, checker], cwd=checkout, capture_output=True, text=True)
            self.assertEqual(failed.returncode, 1)
            self.assertIn("missing Source%20text.md?plain=1#L2", failed.stdout)

    def test_scope_and_status_transitions(self):
        from scripts.audit.project_matrices import render

        scopes = [("Клиент", "CLIENT", "0001"), ("Магазин", "SHOP", "0001"),
                  ("Админка", "ADMIN", "0001"), ("Все три", "PAY", "0001"),
                  ("Магазин", "BRAND", "0001"), ("Все три", "QA", "0001")]
        entries = [{"product": scope, "prefix": prefix, "id": f"REQ-{prefix}-{number}", "lines": [i, i]}
                   for i, (scope, prefix, number) in enumerate(scopes, 1)]
        states = {"REQ-CLIENT-0001": {"status": "PARTIAL"}, "REQ-SHOP-0001": {"status": "PASS"},
                  "REQ-PAY-0001": {"status": "BLOCKED_SECRETS"}, "REQ-BRAND-0001": {"status": "NOT_APPLICABLE"},
                  "REQ-QA-0001": {"status": "RETIRED_BY_OWNER"}}
        workload, completion = render(entries, states)
        self.assertEqual(sorted(re.findall(r'\[(REQ-[A-Z]+-\d+)\]', workload)),
                         ["REQ-ADMIN-0001", "REQ-CLIENT-0001", "REQ-PAY-0001"])
        self.assertIn("| Всего | 1 | 2 | 1 | 2 | 6 |", completion)
        self.assertIn("| `NOT_TESTED` | 0 | 0 | 1 | 0 | 1 |", completion)
        self.assertIn("| `BLOCKED_SECRETS` | 0 | 0 | 0 | 1 | 1 |", completion)
        states["REQ-CLIENT-0001"]["status"] = "PASS"
        workload, completion = render(entries, states)
        self.assertNotIn("REQ-CLIENT-0001", workload)
        self.assertIn("| `PASS` | 1 | 1 | 0 | 0 | 2 |", completion)

    def test_check_refuses_stale_or_missing_documents_without_rewriting(self):
        with tempfile.TemporaryDirectory() as directory:
            checkout = Path(directory)
            for name in (SCRIPT, "scripts/audit/requirements_register.py", "docs/prompts/MASTER_PROMPT_V6.md",
                         "docs/requirements/status.json"):
                (checkout / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / name, checkout / name)
            result = subprocess.run([sys.executable, SCRIPT], cwd=checkout, capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            (checkout / "docs/PROJECT_COMPLETION_MATRIX.md").write_text("stale\n")
            (checkout / "docs/PROJECT_WORKLOAD_MATRIX.md").unlink()
            result = subprocess.run([sys.executable, SCRIPT, "--check"], cwd=checkout, capture_output=True, text=True)
            self.assertEqual(result.returncode, 1)
            self.assertIn("PROJECT_COMPLETION_MATRIX.md", result.stderr)
            self.assertIn("PROJECT_WORKLOAD_MATRIX.md", result.stderr)
            self.assertEqual((checkout / "docs/PROJECT_COMPLETION_MATRIX.md").read_text(), "stale\n")
            self.assertFalse((checkout / "docs/PROJECT_WORKLOAD_MATRIX.md").exists())


def test_every_open_item_names_the_reason_in_the_workload_report():
    from scripts.audit.project_matrices import CLOSED
    status = json.loads((ROOT / "docs/requirements/status.json").read_text())
    workload = (ROOT / "docs/PROJECT_WORKLOAD_MATRIX.md").read_text()
    rows = [line for line in workload.splitlines() if line.startswith("| [REQ-")]
    expected = {key: record for key, record in status.items() if record["status"] not in CLOSED}
    assert len(rows) == len(expected)
    for line in rows:
        identity, section, label, reason = line[2:-2].split(" | ")
        key = identity.split("]")[0][1:]
        record = expected.pop(key)
        assert section and label == "`" + record["status"] + "`"
        source = " ".join(record["note"].strip().splitlines())
        assert reason and reason == source.replace("|", r"\|").replace("<", "&lt;").replace(">", "&gt;")
        assert not re.fullmatch(r"То же, что REQ-[A-Z]+-\d+\.", reason)
    assert not expected


def test_workload_renders_a_multiline_reason_in_one_cell():
    from scripts.audit.project_matrices import render
    key = "REQ-QA-0001"
    item = {"product": "Все три", "prefix": "QA", "id": key, "lines": [10, 10]}
    status = {key: {"status": "NOT_TESTED", "note": "A | B\n<test>"}}
    workload, _ = render([item], status)
    assert r"A \| B &lt;test&gt;" in workload
