"""Keep the Lucy Admin navigation inventory aligned with the master prompt and actual routes."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_admin_module_inventory_matches_prompt_and_tabs():
    prompt = (ROOT / "docs/prompts/MASTER_PROMPT_V6.md").read_text(encoding="utf-8")
    modules = prompt.split("##### Modules\n\n")[1].splitlines()[0].rstrip(".").split("; ")
    sections = (ROOT / "apps/lucy-admin/web/src/sections.ts").read_text(encoding="utf-8")
    tabs = set(re.findall(r'\btab: "([^"]+)"', sections))
    inventory = ROOT / "docs/ADMIN_MODULE_COVERAGE.md"
    rows = [line.split("|")[1:-1] for line in inventory.read_text(encoding="utf-8").splitlines()
            if re.match(r"^\| \d+ \|", line)]
    assert [row[1].strip() for row in rows] == modules
    for number, (index, module, routes, note) in enumerate(rows, 1):
        assert int(index) == number
        assert note.strip(), module
        if routes.strip() != "—":
            for route in routes.strip().split(", "):
                assert route.strip("`") in tabs, (module, route)
        for link in re.findall(r"\]\(([^)]+)\)", note):
            assert (inventory.parent / link).is_file(), (module, link)
