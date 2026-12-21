#!/usr/bin/env python3
"""Report every release requirement; never infer production verification from a successful build."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

if __package__:
    from .requirements_register import load_decisions
else:
    from requirements_register import load_decisions

ROOT = Path(__file__).resolve().parents[2]
PUBLISHED_TAG = "v29.8.0"
# The owner accepted this distribution in issue 541, comment 7372611913.
# Hash the complete candidate including the manifest, register and workflows.
# Normalize the digest literal itself to avoid a self-referential checksum.
ISSUE_541_PREVIOUS_TAG = "v28.161.0"
ISSUE_541_TAG = "v29.1.0"
ISSUE_541_TREE_SHA256 = "097ed59e070db922f3f72c5081249b9fb098be068b93c30e06dbf253d7bffa8a"
# https://github.com/booarkz-cpu/shop-by-boo/issues/558#issuecomment-7379542904
ISSUE_558_PREVIOUS_TAG = "v29.1.0"
ISSUE_558_TAG = "v29.2.0"
ISSUE_558_TREE_SHA256 = "4b6ad323d542ce6f9f6ee747bf4e07ecbf9622ca3951fc96eea1a00fec420320"
# https://github.com/booarkz-cpu/shop-by-boo/issues/576#issuecomment-7653196793
ISSUE_576_PREVIOUS_TAG = "v29.2.0"
ISSUE_576_TAG = "v29.3.0"
ISSUE_576_TREE_SHA256 = "1a350256d6acca0c4f13c07aa6bc6789c3909c8876508860ed395abdbbcf0eb9"
# Owner authorized the interim v29.4.0 distribution on 2026-12-13 (PR #656).
# As for #576, this applies only to one tag pair and one immutable tree.
ISSUE_656_PREVIOUS_TAG = "v29.3.0"
ISSUE_656_TAG = "v29.4.0"
ISSUE_656_TREE_SHA256 = "8fad1128f8ece3db2320a8f2da9c0fe9a91c523d3e4e86b220f97ddb616304d0"
# Interim v29.5.0 under #576 / #605. The owner delegated acceptance after five
# new PASS. Bind this decision to one reviewed tree and one tag transition.
ISSUE_605_PREVIOUS_TAG = "v29.4.0"
ISSUE_605_TAG = "v29.5.0"
ISSUE_605_TREE_SHA256 = "56013e3d6c4fe3f812fb8a3329ec8ff1f698df8d44c96b54539d3a25d64e05dd"
# Four QA requirements from #594 complete the five-item batch under #576 / #605.
# Delegated interim acceptance covers only this transition and the pinned tree.
ISSUE_594_PREVIOUS_TAG = "v29.5.0"
ISSUE_594_TAG = "v29.6.0"
ISSUE_594_TREE_SHA256 = "3a8eebc7ccc1ea06b2eb43983a5cd2b7d238b65f1db4bd3bc4c27ca389940ddc"
# Delegated interim distribution under PR #708 and issues #576 / #605.
# Only this 298-PASS tree and transition qualify. Production flags stay false.
ISSUE_708_PREVIOUS_TAG = "v29.6.0"
ISSUE_708_TAG = "v29.7.0"
ISSUE_708_TREE_SHA256 = "cbf8a8f86f8657b5f85f3d280fa51d98849f5a614ff32b20be9a8bb6a58466f3"
# Delegated interim distribution under PR #759 and issues #576 / #605.
# Restricted to this 303-PASS tree. Final readiness and CI are separate checks.
ISSUE_759_PREVIOUS_TAG = "v29.7.0"
ISSUE_759_TAG = "v29.8.0"
ISSUE_759_TREE_SHA256 = "9bee0de8cf148700e9e49a1488f303d4a5c70f67c68eae20b9c75228ed938c20"
# Delegated interim distribution under PR #761 and issues #576 / #605.
# Restricted to this 308-PASS tree. Final readiness and CI are separate checks.
ISSUE_761_PREVIOUS_TAG = "v29.8.0"
ISSUE_761_TAG = "v29.9.0"
ISSUE_761_TREE_SHA256 = "1f4ed32567a4dd7a6ccbfef09d5c440772aa1849c921cdeb1c15ef1a7a74bdbf"
ACCEPTED = {"PASS", "NOT_APPLICABLE", "RETIRED_BY_OWNER"}
STATES = ACCEPTED | {"PARTIAL", "FAIL", "NOT_IMPLEMENTED", "NOT_TESTED", "BLOCKED_EXTERNAL",
                     "BLOCKED_SECRETS", "SOURCE_UNAVAILABLE"}
FLAGS = ("production_ready", "full_function_transfer", "production_e2e_verified", "signed")


def candidate_tree_digest(root: Path, tree: str = "HEAD", *, issue: int = 541) -> str:
    """Hash the candidate tree with only the selected decision's checksum value blanked."""
    declaration = f"ISSUE_{issue:d}_TREE_SHA256".encode("ascii")
    entries = subprocess.check_output(["git", "ls-tree", "-r", "-z", "--full-tree", tree], cwd=root)
    policy = b"scripts/audit/check_release_readiness.py"
    digest = hashlib.sha256()
    for entry in entries.split(b"\0"):
        if not entry:
            continue
        header, path = entry.split(b"\t", 1)
        if path == policy:
            mode, kind, oid = header.split()
            source = subprocess.check_output(["git", "cat-file", "blob", oid], cwd=root)
            normalized, count = re.subn(rb"(?m)^" + declaration + rb' = "[0-9a-f]{64}"$',
                                        declaration + b' = ""', source)
            if count != 1:
                raise ValueError("Invalid distribution acceptance checksum declaration")
            header = b" ".join((mode, kind, hashlib.sha256(normalized).hexdigest().encode("ascii")))
        digest.update(header + b"\t" + path + b"\0")
    return digest.hexdigest()


def inspect(root: Path) -> dict:
    register = load_decisions((root / "docs/requirements/register.json").read_text(encoding="utf-8"))
    status = load_decisions((root / "docs/requirements/status.json").read_text(encoding="utf-8"))
    manifest = load_decisions((root / "release-manifest.template.json").read_text(encoding="utf-8"))
    ids = [item["id"] for item in register]
    if not ids or len(ids) != len(set(ids)) or any(not re.fullmatch(r"REQ-[A-Z]+-\d{4}", item) for item in ids):
        raise ValueError("Requirement IDs are empty, duplicated or invalid")
    if set(status) - set(ids):
        raise ValueError("Status records without source requirements")
    counts = Counter()
    pending = []
    for identity in ids:
        record = status.get(identity, {})
        state = record.get("status", "NOT_TESTED")
        if state not in STATES:
            raise ValueError(f"{identity}: unknown status")
        counts[state] += 1
        if state == "PASS":
            if not record.get("evidence"):
                raise ValueError(f"{identity}: PASS without evidence")
            for name in record["evidence"]:
                path = (root / name.split("::")[0].split("#")[0]).resolve()
                if not path.is_relative_to(root.resolve()) or not path.exists():
                    raise ValueError(f"{identity}: missing or external evidence path")
        elif state in ACCEPTED and not record.get("note"):
            raise ValueError(f"{identity}: owner decision/reason is required")
        if state not in ACCEPTED:
            pending.append({"id": identity, "status": state, "note": record.get("note", "")})
    flags = {name: manifest.get(name) is True for name in FLAGS}
    return {"distribution_tag": manifest["distribution_tag"], "requirements": len(ids),
            "counts": dict(sorted(counts.items())), "pending": pending, "flags": flags,
            "ready": not pending and all(flags.values())}


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--require-ready", action="store_true")
    mode.add_argument("--new-release-only", action="store_true")
    parser.add_argument("--published-tag", default=PUBLISHED_TAG,
                        help="Stable tag returned by the publisher's releases/latest lookup")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = inspect(root)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Release readiness check failed: {exc}", file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Release readiness: {'READY' if report['ready'] else 'NOT READY'}; "
              f"{report['requirements']} requirements; {report['counts']}")
        print("Declared verification flags: " + json.dumps(report["flags"], sort_keys=True))
        for item in report["pending"]:
            print(f"{item['id']}: {item['status']}: {item['note']}")
    confirmation_output = sys.stderr if args.json else sys.stdout
    if args.new_release_only and report["distribution_tag"] == args.published_tag:
        print("Existing immutable published tag: no new release is authorized by this exception.",
              file=confirmation_output)
        return 0
    approvals = {
        (ISSUE_541_PREVIOUS_TAG, ISSUE_541_TAG): (541, ISSUE_541_TREE_SHA256),
        (ISSUE_558_PREVIOUS_TAG, ISSUE_558_TAG): (558, ISSUE_558_TREE_SHA256),
        (ISSUE_576_PREVIOUS_TAG, ISSUE_576_TAG): (576, ISSUE_576_TREE_SHA256),
        (ISSUE_656_PREVIOUS_TAG, ISSUE_656_TAG): (656, ISSUE_656_TREE_SHA256),
        (ISSUE_605_PREVIOUS_TAG, ISSUE_605_TAG): (605, ISSUE_605_TREE_SHA256),
        (ISSUE_594_PREVIOUS_TAG, ISSUE_594_TAG): (594, ISSUE_594_TREE_SHA256),
        (ISSUE_708_PREVIOUS_TAG, ISSUE_708_TAG): (708, ISSUE_708_TREE_SHA256),
        (ISSUE_759_PREVIOUS_TAG, ISSUE_759_TAG): (759, ISSUE_759_TREE_SHA256),
        (ISSUE_761_PREVIOUS_TAG, ISSUE_761_TAG): (761, ISSUE_761_TREE_SHA256),
    }
    approval = approvals.get((args.published_tag, report["distribution_tag"]))
    if args.new_release_only and approval is not None:
        issue, accepted_digest = approval
        try:
            subprocess.run(["git", "diff", "--quiet", "HEAD", "--"], cwd=root, check=True)
            if candidate_tree_digest(root, issue=issue) == accepted_digest:
                print(f"Issue #{issue}: distribution acceptance matches {report['distribution_tag']} and its tree.",
                      file=confirmation_output)
                return 0
        except (OSError, ValueError, subprocess.CalledProcessError) as exc:
            print(f"Cannot verify the accepted candidate: {exc}", file=sys.stderr)
    if (args.require_ready or args.new_release_only) and not report["ready"]:
        print("New release refused: mandatory requirements or factual verification flags are incomplete.",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
