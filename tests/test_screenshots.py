"""v28.76.0 (stage 17): every section of the admin panel has a screenshot, and the README shows only files that exist.

The set is rebuilt by ``apps/lucy-admin/web/scripts/screenshots-catalog.mjs`` (Playwright on the browser fixture with demo data);
numbers of existing sections are kept, new sections get the next numbers."""
import re
import runpy
import shutil
import subprocess

import pytest
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "screenshots/admin_panel"


def tabs() -> list[str]:
    """Sections of the side menu (SECTION_GROUPS); EXTRA_SECTIONS are reached from other screens."""
    text = (ROOT / "apps/lucy-admin/web/src/sections.ts").read_text()
    menu = text[text.index("export const SECTION_GROUPS"):text.index("export const EXTRA_SECTIONS")]
    return re.findall(r'\{tab: "([A-Za-z0-9]+)"', menu)


def test_every_admin_section_has_a_screenshot():
    files = {m.group(1): name for name in (p.name for p in SHOTS.glob("*.png"))
             if (m := re.match(r"^\d{2,3}_([A-Za-z0-9]+)\.png$", name))}
    missing = [t for t in tabs() if t not in files]
    assert not missing, f"no screenshot for sections {missing}: run apps/lucy-admin/web/scripts/screenshots-catalog.mjs"
    numbers = [name.split("_", 1)[0] for name in files.values()]
    assert len(numbers) == len(set(numbers)), "two screenshots share a number"


def test_readme_images_exist():
    for doc in ("README.md", "README.en.md", "README.uk.md", "screenshots/README.md"):
        path = ROOT / doc
        source = path.read_text()
        refs = re.findall(r"!\[[^\]]*\]\(([^)\s]+)\)", source)
        refs += re.findall(r'<img\b[^>]*\bsrc="([^"]+)"', source)
        for ref in refs:
            if not ref.startswith(("https://", "http://")):
                assert (path.parent / ref).is_file(), f"{doc}: {ref} is missing"


def test_checkout_receipt_has_its_own_screenshot():
    cabinet = ROOT / "screenshots/storefront_user"
    overview = (cabinet / "03_overview.png").read_bytes()
    receipt = (cabinet / "05_checkout_success.png").read_bytes()
    assert receipt != overview, "checkout receipt was replaced by the account overview"


def test_catalog_png_pixels_decode():
    audit = runpy.run_path(str(ROOT / "scripts/audit/check_screenshots.py"))
    tracked = set(subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT).decode().split("\0"))
    files = {path for _, pattern, _ in audit["GROUPS"] for path in ROOT.glob(pattern)
             if path.relative_to(ROOT).as_posix() in tracked}
    for path in sorted(files):
        with Image.open(path) as image:
            assert image.format == "PNG", path
            image.load()


def test_screenshot_tag_uses_capture_revision_and_imports_its_inventories():
    import yaml

    workflow = yaml.safe_load((ROOT / '.github/workflows/mobile-screenshots.yml').read_text())
    steps = workflow['jobs']['commit']['steps']
    checkout = next(step for step in steps if step.get('uses', '').startswith('actions/checkout@'))
    assert checkout['with']['ref'] == '${{ github.sha }}'
    script = next(step['run'] for step in steps if 'git push origin' in step.get('run', ''))
    notice = next(line for line in script.splitlines() if '::notice title=screenshots::' in line)
    for path in ('screenshots', 'docs/SCREENSHOT_COVERAGE.md', 'docs/PROJECT_FILE_MAP.md'):
        assert path in notice.split('git checkout $tag -- ', 1)[1].strip('"').split()


def test_regenerating_gallery_preserves_the_landing_page(tmp_path):
    import json
    import sys

    script = Path("scripts/screenshots/readme_admin.py")
    gallery = Path("screenshots/README.md")
    for path in (script, gallery, Path("README.md")):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / path, tmp_path / path)
    shot = "02_dashboard.png"
    index = tmp_path / "index.json"
    index.write_text(json.dumps([{"group": "Магазин", "label": "Обзор", "description": "Сводка", "file": shot}]))
    before = (tmp_path / gallery).read_text()
    subprocess.run([sys.executable, str(tmp_path / script), str(index)], check=True)
    after = (tmp_path / gallery).read_text()
    start, end = "#### Админ-панель\n", "#### Личный кабинет пользователя\n"
    assert after.split(start)[0] == before.split(start)[0]
    assert after.split(end)[1] == before.split(end)[1]
    assert f"![Обзор](admin_panel/{shot})" in after and (SHOTS / shot).is_file()
    assert (tmp_path / "README.md").read_bytes() == (ROOT / "README.md").read_bytes()


def test_inventory_counts_identical_tracked_frames_once_and_ignores_local_captures(tmp_path, monkeypatch):
    render = runpy.run_path(str(ROOT / "scripts/audit/check_screenshots.py"))["render"]
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    group = tmp_path / "screenshots"
    group.mkdir()
    source = ROOT / "screenshots/storefront_user/03_overview.png"
    for name in ("first.png", "copy.png", "untracked.png"):
        shutil.copyfile(source, group / name)
    scenario = tmp_path / "scenario.js"
    scenario.touch()
    subprocess.run(["git", "add", "screenshots/first.png", "screenshots/copy.png", "scenario.js"], cwd=tmp_path, check=True)
    monkeypatch.setitem(render.__globals__, "GROUPS", (("Кабинет", "screenshots/*.png", "scenario.js"),))
    output = render(tmp_path)
    assert output == render(tmp_path)
    assert "| Кабинет | 2 | 1440×900 (2) |" in output
    assert "screenshots/copy.png" in output and "screenshots/first.png" in output
    assert "untracked.png" not in output
    damaged = bytearray(source.read_bytes())
    damaged[damaged.index(b"IDAT") + 4] ^= 1
    (group / "first.png").write_bytes(damaged)
    with pytest.raises(ValueError, match="Invalid PNG: screenshots/first.png"):
        render(tmp_path)
    (group / "first.png").write_bytes(b"invalid screenshot")
    with pytest.raises(ValueError, match="Invalid PNG"):
        render(tmp_path)
    shutil.copyfile(source, group / "first.png")
    (group / "new-client").mkdir()
    extra = group / "new-client/home.png"
    shutil.copyfile(source, extra)
    subprocess.run(["git", "add", "screenshots/new-client/home.png"], cwd=tmp_path, check=True)
    with pytest.raises(ValueError, match="Unclassified screenshot: screenshots/new-client/home.png"):
        render(tmp_path)


@pytest.mark.parametrize("change", ["hash", "dimensions", "missing", "duplicate", "untracked"])
def test_documented_capture_requires_matching_evidence(tmp_path, monkeypatch, change):
    render = runpy.run_path(str(ROOT / "scripts/audit/check_screenshots.py"))["render"]
    group = tmp_path / "docs/screenshots/admin"
    group.mkdir(parents=True)
    name = "login-field-help.png"
    shutil.copyfile(ROOT / "docs/screenshots/admin" / name, group / name)
    receipt = group.parent / "README.md"
    original = (ROOT / "docs/screenshots/README.md").read_text()
    row = next(line for line in original.splitlines() if line.startswith("| [admin/" + name))
    receipt.write_text(row + "\n")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    subprocess.run(["git", "add", "docs/screenshots"], cwd=tmp_path, check=True)
    monkeypatch.setitem(render.__globals__, "GROUPS", (
        ("Admin", "docs/screenshots/admin/*.png", "docs/screenshots/README.md"),
    ))
    assert "390×844" in render(tmp_path)
    broken = {
        "hash": re.sub(r"`[a-f0-9]{64}`", "`" + "0" * 64 + "`", row),
        "dimensions": row.replace("390 × 844", "844 × 390"),
        "missing": "",
        "duplicate": row + "\n" + row,
        "untracked": row + "\n" + row.replace(name, "absent.png"),
    }
    receipt.write_text(broken[change] + "\n")
    with pytest.raises(ValueError, match="capture metadata"):
        render(tmp_path)
