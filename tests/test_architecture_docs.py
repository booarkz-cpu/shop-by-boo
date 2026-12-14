"""docs/architecture: the set the master prompt names exists, and its generated parts are current."""
import pathlib
import re
import subprocess
import sys

import pytest
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs/architecture"
REQUIRED = ["SYSTEM_OVERVIEW.md", "CONTEXT_MAP.md", "CONTAINER_DIAGRAM.md", "DATA_FLOW.md", "DOMAIN_BOUNDARIES.md", "API_CATALOG.md",
            "EVENT_CATALOG.md", "THREAT_MODEL.md", "DEPLOYMENT_TOPOLOGY.md"]


def test_the_named_documents_exist_and_are_not_stubs():
    for name in REQUIRED:
        text = (DOCS / name).read_text(encoding="utf-8")
        assert text.startswith("# ") and len(text) > 400, name
    assert (DOCS / "ADR").is_dir()


def test_generated_documents_are_current():
    result = subprocess.run([sys.executable, str(ROOT / "scripts/generate-architecture-docs.py"), "--check"], capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr


def test_every_decision_record_has_the_required_parts():
    from datetime import date

    folder = DOCS / "ADR"
    records = sorted(p for p in folder.glob("[0-9]*.md") if not p.name.startswith("0000-"))
    index = (folder / "README.md").read_text(encoding="utf-8")
    rows = re.findall(
        r"^\| \[(\d{4})\]\(([^)]+)\) \| ([^|]+) \| (\d{4}-\d{2}-\d{2}) \| ([^|]+) \|$",
        index, re.MULTILINE,
    )
    assert len(records) >= 17
    assert [row[1] for row in rows] == [path.name for path in records]
    parts = ["Контекст", "Варианты", "Решение", "Последствия", "Риски", "Обратимость"]
    for number, (path, row) in enumerate(zip(records, rows, strict=True), start=1):
        key, filename, title, recorded_on, status = row
        assert key == f"{number:04d}" and filename.startswith(key + "-")
        text = path.read_text(encoding="utf-8")
        assert text.startswith(f"# {key}. {title}\n"), path
        assert f"- Дата: {date.fromisoformat(recorded_on).isoformat()}\n" in text, path
        assert re.fullmatch(r"принято|предложено|отменено|заменено записью \d{4}", status.lower()), path
        assert f"- Статус: {status.lower()}\n" in text, path
        sections = re.split(r"^## (.+)$", text, flags=re.MULTILINE)
        assert [heading for heading in sections[1::2] if heading in parts] == parts, path
        assert all(body.strip() for body in sections[2::2]), path
        options = sections[sections.index("Варианты") + 1]
        assert len(re.findall(r"^\d+\. \S", options, re.MULTILINE)) >= 2, path
        for href in re.findall(r"\]\(([^)]+)\)", text):
            if href.startswith(("https://", "#")):
                continue
            target = (folder / href.split("#")[0]).resolve()
            assert target.is_relative_to(ROOT) and target.exists(), (path, href)


def test_every_compose_service_is_described():
    services = yaml.safe_load((ROOT / "docker-compose.yml").read_text(encoding="utf-8"))["services"]
    text = (DOCS / "CONTAINER_DIAGRAM.md").read_text(encoding="utf-8")
    assert all(f"| `{name}` |" in text for name in services)

@pytest.mark.parametrize(
    ("heading", "compose"),
    [
        ("Магазин и встроенный Support Pro", "docker-compose.yml"),
        ("Автономный Support Pro", "services/support-pro/docker-compose.yml"),
        ("Тестовый магазин", "docker-compose.test.yml"),
        ("Интеграционный тестовый профиль", "docker-compose.integration.yml"),
    ],
)
def test_service_contracts_cover_every_compose_service(heading, compose):
    services = yaml.safe_load((ROOT / compose).read_text(encoding="utf-8"))["services"]
    text = (DOCS / "SERVICE_CONTRACTS.md").read_text(encoding="utf-8")
    section = text.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]
    rows = re.findall(r"^\| `([a-z_]+)` \| (.+) \|$", section, re.MULTILINE)
    assert [name for name, _ in rows] == list(services)
    for name, fields in rows:
        cells = fields.split(" | ")
        assert len(cells) == 6 and all(cell.strip() for cell in cells), name


def test_container_diagram_shows_the_standby_inheritance_and_network_isolation():
    text = (DOCS / "CONTAINER_DIAGRAM.md").read_text(encoding="utf-8")
    standby = next(line for line in text.splitlines() if line.startswith("| `backend_standby` |"))
    cells = standby.strip("|").split("|")
    assert "services/backend/Dockerfile" in cells[2]
    assert cells[4].strip() == "есть"
    assert all(f"`{service}`" in cells[5] for service in ("db", "redis", "volume_init"))
    default_network = next(line for line in text.splitlines() if line.startswith("| `default` |"))
    assert "`volume_init`" not in default_network


def test_domain_contracts_cover_every_context_route_and_table():
    import ast
    from collections import Counter

    master = (ROOT / "docs/prompts/MASTER_PROMPT_V6.md").read_text()
    scope = next(line for line in master.splitlines() if line.startswith("- Разделить bounded contexts:"))
    expected = set(re.findall(r"`([a-z_]+)`", scope))
    text = (DOCS / "DOMAIN_OWNERSHIP.md").read_text()
    catalog = (ROOT / "docs/API_ENDPOINTS.md").read_text()
    contracts, tables = text.split("## Таблицы по областям\n")
    rows = [line.strip("|").strip().split(" | ") for line in contracts.splitlines() if line.startswith("| `")]
    assert len(rows) == len(expected) == 12
    assert {fields[0].strip("`") for fields in rows} == expected
    for domain, responsibility, module, contract, event, dependencies in rows:
        key = domain.strip("`")
        assert len(responsibility) >= 15 and len(event) >= 20
        source = (ROOT / module.strip("`")).read_text()
        if key == "vpn_client":
            assert dependencies == "Нет" and "fun fromText(" in source and "Profile.fromText" in contract
            continue
        method, url = contract.strip("`").split()
        assert f"| `{method}` | `{url}` |" in catalog
        assert any(isinstance(n, ast.Call) and getattr(n.func, "attr", None) == method.lower()
                   and n.args and getattr(n.args[0], "value", None) == url
                   for n in ast.walk(ast.parse(source))), domain
        targets = [name.strip("`") for name in dependencies.split(", ")]
        assert set(targets) <= expected - {key, "vpn_client"} and len(targets) == len(set(targets))
    entries = [line.strip("|").strip().split(" | ") for line in tables.splitlines() if line.startswith("| `")]
    assert {domain.strip("`") for domain, _, _ in entries} == expected - {"vpn_client"}
    actual = Counter()
    for domain, service, names in entries:
        assert service in ("backend", "support-pro")
        if service == "support-pro":
            assert domain == "`support`"
        actual.update((service, name.strip("`")) for name in names.split(", "))
    models = Counter()
    for service in ("backend", "support-pro"):
        for path in (ROOT / "services" / service / "app").rglob("*.py"):
            source = path.read_text()
            if "__tablename__" not in source:
                continue
            for node in ast.walk(ast.parse(source)):
                if isinstance(node, (ast.Assign, ast.AnnAssign)):
                    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                    if any(getattr(t, "id", None) == "__tablename__" for t in targets):
                        models[service, ast.literal_eval(node.value)] += 1
    assert actual == models
    assert set(actual.values()) == {1}
