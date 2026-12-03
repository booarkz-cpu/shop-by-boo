#!/usr/bin/env python3
"""Compare confirmed requirement IDs between a published distribution and a candidate."""
import argparse
import json
import re
import subprocess
import sys

from requirements_register import STATUSES

THRESHOLD = 5


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()


def passing_ids(commit):
    register = json.loads(git("show", f"{commit}:docs/requirements/register.json"))
    statuses = json.loads(git("show", f"{commit}:docs/requirements/status.json"))
    ids = {entry["id"] for entry in register}
    if not ids or len(ids) != len(register) or not isinstance(statuses, dict) or statuses.keys() - ids:
        raise ValueError(f"Invalid requirement inventory at {commit}")
    passed = set()
    for identity, record in statuses.items():
        if not isinstance(record, dict) or record.get("status") not in STATUSES:
            raise ValueError(f"Invalid status for {identity} at {commit}")
        if record["status"] == "PASS":
            if not isinstance(record.get("evidence"), list) or not record["evidence"]:
                raise ValueError(f"PASS without evidence for {identity} at {commit}")
            passed.add(identity)
    return passed


def compare(published_tag, candidate):
    if not re.fullmatch(r"v\d+\.\d+\.\d+", published_tag):
        raise ValueError("The baseline must be the published stable distribution tag")
    baseline = git("rev-parse", "--verify", "--end-of-options", f"refs/tags/{published_tag}^{{commit}}")
    head = git("rev-parse", "--verify", "--end-of-options", f"{candidate}^{{commit}}")
    ancestor = subprocess.run(["git", "merge-base", "--is-ancestor", baseline, head], capture_output=True)
    if ancestor.returncode:
        raise ValueError("The published tag must be an ancestor of the candidate in the available Git history")
    past, present = passing_ids(baseline), passing_ids(head)
    added = sorted(present - past)
    return {"published_tag": published_tag, "published_commit": baseline, "candidate_commit": head,
            "baseline_pass": len(past), "candidate_pass": len(present),
            "added": added, "lost": sorted(past - present),
            "threshold": THRESHOLD, "threshold_reached": len(added) >= THRESHOLD}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--published-tag", required=True)
    parser.add_argument("--candidate", default="HEAD")
    parser.add_argument("--require-five", action="store_true", help="Fail when fewer than five distinct IDs gained PASS")
    args = parser.parse_args()
    try:
        report = compare(args.published_tag, args.candidate)
    except (ValueError, TypeError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        print(f"Release cadence check failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    return int(args.require_five and not report["threshold_reached"])


if __name__ == "__main__":
    sys.exit(main())
