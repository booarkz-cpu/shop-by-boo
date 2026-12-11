"""Branch maintenance against a temporary bare remote and a controlled PR listing."""
import os
from pathlib import Path
import subprocess

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/cleanup-branches.sh"


@pytest.fixture
def checkout(tmp_path):
    remote, work = tmp_path / "remote.git", tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", remote], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", work], check=True)
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=work, text=True).strip()
    git("config", "user.email", "fixture@example.test")
    git("config", "user.name", "Fixture")
    git("remote", "add", "origin", str(remote))
    git("commit", "-qm", "base", "--allow-empty")
    for branch in ("merged", "active", "destination", "automation/dependabot-queue", "mobile-updates"):
        git("branch", branch)
    git("switch", "-qc", "pending")
    git("commit", "-qm", "pending change", "--allow-empty")
    git("switch", "-q", "main")
    git("push", "-q", "--all", "origin")
    gh = tmp_path / "gh"
    gh.write_text('#!/bin/sh\nset -eu\n' +
                  'if [ -n "${PR_FIXTURE_HOOK:-}" ]; then sh "$PR_FIXTURE_HOOK"; fi\n' +
                  'printf "%s\\n" active destination\nexit "${PR_FIXTURE_EXIT:-0}"\n')
    gh.chmod(0o755)
    def run(*args, **env):
        return subprocess.run(["bash", SCRIPT, *args], cwd=work, capture_output=True, text=True,
                              env={**os.environ, "PATH": str(tmp_path) + ":" + os.environ["PATH"],
                                   "REPO": "fixture/shop", **env})
    return git, run


def test_preview_and_apply_preserve_open_and_unmerged_branches(checkout):
    git, run = checkout
    before = git("ls-remote", "--refs", "origin")
    preview = run()
    assert preview.returncode == 0 and "candidate merged " in preview.stdout
    assert git("ls-remote", "--refs", "origin") == before
    assert run("--apply").returncode == 0
    assert git("ls-remote", "--refs", "origin").splitlines() == [
        line for line in before.splitlines() if not line.endswith("refs/heads/merged")]


def test_failed_pr_listing_preserves_all_refs(checkout):
    git, run = checkout
    before = git("ls-remote", "--refs", "origin")
    assert run("--apply", PR_FIXTURE_EXIT="3").returncode != 0
    assert git("ls-remote", "--refs", "origin") == before


def test_concurrent_push_survives_cleanup(checkout, tmp_path):
    git, run = checkout
    hook = tmp_path / "advance.sh"
    hook.write_text('git push --quiet origin pending:merged\n')
    assert run("--apply", PR_FIXTURE_HOOK=str(hook)).returncode != 0
    assert git("ls-remote", "origin", "refs/heads/merged").split()[0] == git("rev-parse", "pending")
