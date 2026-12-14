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


def test_relative_imports_inside_nested_packages_form_real_cycles(tmp_path):
    package = tmp_path / "app"
    nested = package / "features"
    nested.mkdir(parents=True)
    (package / "a.py").write_text("from .features import b\n")
    (nested / "b.py").write_text("from .. import a\n")
    checker = load()
    assert checker.find_cycles(checker.modules(package)) == [["app.a", "app.features.b"]]


def test_imports_on_exception_cleanup_and_context_paths_are_checked(tmp_path):
    package = tmp_path / "app"
    package.mkdir()
    (package / "a.py").write_text(
        "try:\n    import missing\nexcept ImportError:\n    from . import b\n"
        "finally:\n    from . import c\nwith scope():\n    import app.d\n"
        "class E:\n    from . import e\n    def later(self):\n        from . import lazy\n")
    for name in ("b", "c", "d", "e", "lazy"):
        (package / f"{name}.py").write_text("from .a import E\n")
    checker = load()
    assert checker.find_cycles(checker.modules(package)) == [["app.a", "app.b", "app.c", "app.d", "app.e"]]


def test_foreign_database_diagnostic_never_prints_the_connection_string(tmp_path, monkeypatch, capsys):
    checker = load()
    monkeypatch.setattr(checker, "ROOT", tmp_path)
    trees = {key: tmp_path / key / "app" for key in ("shop", "support-pro")}
    monkeypatch.setattr(checker, "TREES", trees)
    monkeypatch.setattr(checker, "MAIN_REGISTRATIONS", dict.fromkeys(trees, frozenset()))
    for tree in trees.values():
        tree.mkdir(parents=True)
    (trees["shop"] / "a.py").write_text("dsn = 'postgresql://fixture:masked-value@db:5432/support'\n")
    assert checker.main() == 1
    error = capsys.readouterr().err
    assert "support" in error and "vpnshop" in error and "masked-value" not in error


def test_new_edge_between_known_routes_and_stale_exceptions_fail(tmp_path, monkeypatch, capsys):
    checker = load()
    monkeypatch.setattr(checker, "ROOT", tmp_path)
    trees = {key: tmp_path / key / "app" for key in ("shop", "support-pro")}
    monkeypatch.setattr(checker, "TREES", trees)
    monkeypatch.setattr(checker, "MAIN_REGISTRATIONS", {"shop": {"a", "b"}, "support-pro": set()})
    for tree in trees.values():
        tree.mkdir(parents=True)
    shop = trees["shop"]
    (shop / "main.py").write_text("from . import a, b\n")
    for route in ["a", "b"]:
        (shop / f"{route}.py").write_text("from . import main\n")
    assert checker.main() == 0
    assert checker.main(strict=True) == 1
    assert "app.main -> app.b" in capsys.readouterr().err
    (shop / "a.py").write_text("from . import main, b\n")
    assert checker.main() == 1
    assert "app.a -> app.b" in capsys.readouterr().err
    (shop / "a.py").write_text("")
    assert checker.main() == 1
    assert "устаревшее исключение" in capsys.readouterr().err


def test_support_pro_has_no_import_cycles_or_exceptions():
    checker = load()
    assert not checker.known_edges("support-pro")
    assert not checker.find_cycles(checker.modules(checker.TREES["support-pro"]))
