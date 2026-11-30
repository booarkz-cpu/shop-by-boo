"""The Microsoft apt feed on GitHub-hosted Ubuntu must not fail apt-get update."""
from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/ci/drop-microsoft-apt-feed.sh"


def _run(root: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(SCRIPT), "--root", str(root)],
        check=False, capture_output=True, text=True,
    )


def test_script_parses():
    subprocess.run(["bash", "-n", str(SCRIPT)], check=True)


def test_dedicated_microsoft_list_is_removed(tmp_path: Path):
    listed = tmp_path / "etc/apt/sources.list.d"
    listed.mkdir(parents=True)
    feed = listed / "microsoft-prod.list"
    feed.write_text(
        "deb [arch=amd64 signed-by=/usr/share/keyrings/microsoft-prod.gpg] "
        "https://packages.microsoft.com/ubuntu/24.04/prod noble main\n",
        encoding="utf-8",
    )
    ubuntu = listed / "ubuntu.sources"
    ubuntu.write_text(
        "Types: deb\nURIs: http://archive.ubuntu.com/ubuntu\nSuites: noble\nComponents: main\n",
        encoding="utf-8",
    )
    result = _run(tmp_path)
    assert result.returncode == 0, result.stderr
    assert not feed.exists()
    assert "archive.ubuntu.com" in ubuntu.read_text(encoding="utf-8")
    assert f"removed {feed}" in result.stdout


def test_mixed_sources_list_keeps_ubuntu_lines(tmp_path: Path):
    apt = tmp_path / "etc/apt"
    apt.mkdir(parents=True)
    sources = apt / "sources.list"
    sources.write_text(
        "deb http://archive.ubuntu.com/ubuntu noble main\n"
        "deb https://packages.microsoft.com/ubuntu/24.04/prod noble main\n"
        "deb http://security.ubuntu.com/ubuntu noble-security main\n",
        encoding="utf-8",
    )
    result = _run(tmp_path)
    assert result.returncode == 0, result.stderr
    text = sources.read_text(encoding="utf-8")
    assert "packages.microsoft.com" not in text
    assert "archive.ubuntu.com" in text
    assert "security.ubuntu.com" in text


def test_deb822_microsoft_stanza_is_dropped_and_neighbours_stay(tmp_path: Path):
    listed = tmp_path / "etc/apt/sources.list.d"
    listed.mkdir(parents=True)
    mixed = listed / "extra.sources"
    mixed.write_text(
        "Types: deb\n"
        "URIs: https://packages.microsoft.com/ubuntu/24.04/prod\n"
        "Suites: noble\n"
        "Components: main\n"
        "\n"
        "Types: deb\n"
        "URIs: http://archive.ubuntu.com/ubuntu\n"
        "Suites: noble\n"
        "Components: universe\n",
        encoding="utf-8",
    )
    result = _run(tmp_path)
    assert result.returncode == 0, result.stderr
    text = mixed.read_text(encoding="utf-8")
    assert "packages.microsoft.com" not in text
    assert "archive.ubuntu.com" in text


def test_missing_apt_directory_is_a_no_op(tmp_path: Path):
    result = _run(tmp_path)
    assert result.returncode == 0, result.stderr
    assert result.stdout == ""
