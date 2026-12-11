"""Fail-closed inventory and caller contracts; these do not simulate Docker acceptance."""
from __future__ import annotations

import os
from pathlib import Path
import runpy
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]
verify = runpy.run_path(str(ROOT / "scripts/ci/check-caddy-image.py"))["verify"]
MANIFEST = (ROOT / "infrastructure/reverse-proxy/caddy/go.mod").read_text()
IMAGE = "sha256:" + "a" * 64
INSPECT = [{"Id": IMAGE, "Config": {"User": "10001:10001"}}]
# Relevant records from the independently built candidate; no Docker result is fabricated here.
BUILD_INFO = """go go1.27.4
path github.com/caddyserver/caddy/v2/cmd/caddy
mod github.com/caddyserver/caddy/v2 v2.11.9
dep github.com/go-jose/go-jose/v4 v4.1.9
dep github.com/klauspost/compress v1.20.2
dep github.com/smallstep/certificates v0.30.3-0.20261105213751-6d5a251fbe01
dep go.step.sm/crypto v0.92.0
dep golang.org/x/net v0.62.0
"""


def test_complete_candidate_inventory_matches_manifest():
    result = verify(IMAGE, INSPECT, BUILD_INFO, MANIFEST)
    assert result["image_id"] == IMAGE and not result["runtime_go_jose_v3"]


@pytest.mark.parametrize("broken", [
    BUILD_INFO + "dep github.com/go-jose/go-jose/v3 v3.0.5\n",
    BUILD_INFO.replace("v1.20.2", "v1.20.1"),
    BUILD_INFO.replace("v0.62.0", "v0.60.0"),
    BUILD_INFO.replace("v2.11.9", "v2.11.8"),
    BUILD_INFO.replace("go1.27.4", "go1.27.3"),
    BUILD_INFO.replace("dep github.com/go-jose/go-jose/v4 v4.1.9\n", ""),
    BUILD_INFO + "dep github.com/go-jose/go-jose/v4 v4.1.9\n",
    BUILD_INFO + "=> example.invalid/fork v1.0.0\n",
    "v2.11.9\n",
])
def test_inventory_rejects_vulnerable_missing_duplicate_or_replaced_modules(broken):
    with pytest.raises(ValueError):
        verify(IMAGE, INSPECT, broken, MANIFEST)


@pytest.mark.parametrize("images", [[], INSPECT * 2,
    [{"Id": "sha256:" + "b" * 64, "Config": {"User": "10001:10001"}}],
    [{"Id": IMAGE, "Config": {"User": "0"}}],
    [{"Id": IMAGE, "Config": {}}],
])
def test_inventory_rejects_a_different_image_or_root_user(images):
    with pytest.raises(ValueError):
        verify(IMAGE, images, BUILD_INFO, MANIFEST)


@pytest.mark.parametrize("reference", [None, "caddy:2.11-alpine", "sha256:1234", "caddy@" + IMAGE])
def test_live_helper_requires_a_built_image_before_external_calls(tmp_path, reference):
    env = {**os.environ, "GITHUB_WORKSPACE": str(ROOT), "CADDY_EVIDENCE_DIR": str(tmp_path / "evidence")}
    env.pop("CADDY_CANDIDATE_IMAGE", None)
    if reference is not None:
        env["CADDY_CANDIDATE_IMAGE"] = reference
    result = subprocess.run(["bash", "scripts/ci/caddy-on-demand-live.sh"], cwd=ROOT, env=env,
                            capture_output=True, text=True, timeout=10)
    assert result.returncode == (1 if reference is None else 2)
    assert "image" in result.stderr.lower()
    assert not (tmp_path / "evidence").exists(), "reject the caller before any external tool or artifact work"
