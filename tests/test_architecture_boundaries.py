"""REQ-ARCH-0006: service import cycles, foreign imports and foreign DSNs are checked."""
import importlib.util
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/audit/check_architecture.py"


def load():
    spec = importlib.util.spec_from_file_location("check_architecture", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_repository_has_no_service_boundary_violations():
    result = subprocess.run([sys.executable, str(SCRIPT), "--check"], cwd=ROOT, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert "architecture OK" in result.stdout


def test_a_top_level_import_cycle_is_reported(tmp_path):
    package = tmp_path / "app"
    package.mkdir()
    (package / "a.py").write_text("import app.b\n", encoding="utf-8")
    (package / "b.py").write_text("import app.a\n", encoding="utf-8")
    cycles = load().find_cycles(load().modules(package))
    assert cycles == [["app.a", "app.b"]]


def test_an_import_inside_a_function_is_not_a_cycle(tmp_path):
    package = tmp_path / "app"
    package.mkdir()
    (package / "a.py").write_text("def load_b():\n    import app.b\n", encoding="utf-8")
    (package / "b.py").write_text("import app.a\n", encoding="utf-8")
    assert load().find_cycles(load().modules(package)) == []


def test_a_foreign_database_name_is_rejected(tmp_path):
    checker = load()
    text = "dsn = 'postgresql://shop:secret@db:5432/support'\n"
    found = [match.group("db") for match in checker.DSN.finditer(text)]
    assert found == ["support"]
