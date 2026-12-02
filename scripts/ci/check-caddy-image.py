"""Fail closed if the final image or its executable differs from the pinned build."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def verify(image_id: str, images: list[dict], build_info: str, manifest: str) -> dict:
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", image_id):
        raise ValueError("a full immutable local image ID is required")
    if len(images) != 1 or images[0].get("Id") != image_id:
        raise ValueError("inventory does not describe the selected image")
    if images[0].get("Config", {}).get("User") != "10001:10001":
        raise ValueError("the final image must retain USER 10001:10001")
    expected = dict(re.findall(r"^\s*([^\s]+)\s+(v[^\s]+)\s*$", manifest, re.MULTILINE))
    go = re.search(r"^go ([\d.]+)$", manifest, re.MULTILINE)
    if not go or "github.com/caddyserver/caddy/v2" not in expected:
        raise ValueError("missing pinned Caddy/toolchain manifest")
    modules = {}
    toolchain = None
    for line in build_info.splitlines():
        fields = line.split()
        if fields[:1] == ["go"] and len(fields) == 2:
            toolchain = fields[1]
        elif fields[:1] in (["mod"], ["dep"]):
            if len(fields) < 3 or fields[1] in modules:
                raise ValueError("malformed or duplicate module inventory")
            modules[fields[1]] = fields[2]
        elif fields[:1] == ["=>"]:
            raise ValueError("unexpected replacement in the compiled module inventory")
    if toolchain != "go" + go.group(1):
        raise ValueError("compiled Go toolchain differs from the manifest")
    if "github.com/go-jose/go-jose/v3" in modules:
        raise ValueError("the final executable still includes go-jose/v3")
    for name, version in expected.items():
        if modules.get(name) != version:
            raise ValueError(f"compiled {name} differs from pinned {version}")
    return {"image_id": image_id, "user": "10001:10001", "go": toolchain,
            "pinned_modules": expected, "runtime_go_jose_v3": False}


def main() -> None:
    image_id, directory = sys.argv[1:]
    evidence = Path(directory)
    result = verify(image_id, json.loads((evidence / "image-inspect.json").read_text()),
                    (evidence / "build-info.txt").read_text(),
                    (ROOT / "infrastructure/reverse-proxy/caddy/go.mod").read_text())
    (evidence / "inventory-result.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
