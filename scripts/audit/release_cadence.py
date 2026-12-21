#!/usr/bin/env python3
"""Compare confirmed requirement IDs between a published distribution and a candidate."""
import argparse
import ast
import json
import re
import subprocess
import sys
from urllib.parse import quote

if __package__:
    from .requirements_register import STATUSES, load_decisions
else:
    from requirements_register import STATUSES, load_decisions

THRESHOLD = 5


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout.strip()


def passing_ids(commit):
    register = load_decisions(git("show", f"{commit}:docs/requirements/register.json"))
    statuses = load_decisions(git("show", f"{commit}:docs/requirements/status.json"))
    ids = {entry["id"] for entry in register}
    if not ids or len(ids) != len(register) or not isinstance(statuses, dict) or statuses.keys() - ids:
        raise ValueError(f"Invalid requirement inventory at {commit}")
    passed = set()
    for identity, record in statuses.items():
        if not isinstance(record, dict) or record.get("status") not in STATUSES:
            raise ValueError(f"Invalid status for {identity} at {commit}")
        if record["status"] == "PASS":
            evidence = record.get("evidence")
            if not isinstance(evidence, list) or not evidence or any(
                not isinstance(reference, str) or not reference.strip() for reference in evidence
            ):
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
    lost = sorted(past - present)
    return {"published_tag": published_tag, "published_commit": baseline, "candidate_commit": head,
            "baseline_pass": len(past), "candidate_pass": len(present),
            "added": added, "lost": lost,
            "threshold": THRESHOLD, "threshold_reached": len(added) >= THRESHOLD and not lost}


def inventory(commit):
    """Check declared evidence against the selected Git tree, never the working copy."""
    records = load_decisions(git("show", f"{commit}:docs/requirements/status.json"))
    register = load_decisions(git("show", f"{commit}:docs/requirements/register.json"))
    paths = {}
    for entry in git("ls-tree", "-r", "-t", "-z", commit).split("\0"):
        if entry:
            header, path = entry.split("\t", 1)
            paths[path] = header.split()[1]
    declared, pending, links = {}, {}, {}
    for identity in sorted(item["id"] for item in register):
        record = records.get(identity, {})
        status = record.get("status", "NOT_TESTED")
        if status != "PASS":
            pending[identity] = status
            continue
        declared[identity] = record["evidence"]
        for reference in record["evidence"]:
            path, separator, selector = reference.partition("::")
            if paths.get(path) not in {"tree", "blob"}:
                raise ValueError(f"{identity}: missing evidence {reference} at {commit}")
            url = f"https://github.com/booarkz-cpu/shop-by-boo/{paths[path]}/{commit}/{quote(path)}"
            if separator:
                if not selector.strip() or paths[path] != "blob":
                    raise ValueError(f"{identity}: invalid selector {reference} at {commit}")
                # Parse the original blob without stripping leading blank lines or importing test code.
                source = subprocess.check_output(["git", "show", f"{commit}:{path}"])
                try:
                    module = ast.parse(source, filename=path)
                except (SyntaxError, ValueError) as exc:
                    raise ValueError(f"{identity}: invalid Python evidence {reference} at {commit}") from exc
                matches = [node.lineno for node in module.body
                           if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == selector]
                if len(matches) != 1:
                    raise ValueError(f"{identity}: missing or ambiguous selector {reference} at {commit}")
                url += f"#L{matches[0]}"
            links[reference] = url
    return {"product_verification": False, "declared_pass": declared, "evidence_urls": links,
            "pending": pending}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--published-tag", required=True)
    parser.add_argument("--candidate", default="HEAD")
    parser.add_argument("--require-five", action="store_true", help="Require five distinct new PASS IDs and no lost PASS IDs")
    parser.add_argument("--inventory", action="store_true", help="Include declared IDs and commit-pinned evidence URLs")
    parser.add_argument("--check-version", action="store_true", help="Require a new version exactly when due")
    args = parser.parse_args()
    try:
        report = compare(args.published_tag, args.candidate)
        if args.check_version:
            manifest = load_decisions(git("show", report["candidate_commit"] + ":release-manifest.template.json"))
            tag = manifest["distribution_tag"]
            if report["threshold_reached"]:
                if not re.fullmatch(r"v[0-9]+[.][0-9]+[.][0-9]+", tag) or (
                    tuple(map(int, tag[1:].split("."))) <= tuple(map(int, args.published_tag[1:].split(".")))
                ):
                    raise ValueError(f"{THRESHOLD} new PASS reached: prepare the next distribution before merging")
            elif tag != args.published_tag:
                if report["lost"]:
                    raise ValueError(f"Distribution version changed with lost PASS: {', '.join(report['lost'])}")
                raise ValueError(f"Distribution version changed before {THRESHOLD} new PASS")
        # The compact CI and publisher checks must validate the same committed evidence
        # as the downloadable inventory, even when its full contents are not printed.
        if args.inventory or args.require_five or args.check_version:
            evidence = inventory(report["candidate_commit"])
            if args.inventory:
                report.update(evidence)
    except (ValueError, TypeError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        print(f"Release cadence check failed: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(report, indent=2))
    if args.require_five and report["lost"]:
        print(f"Release cadence check failed: lost PASS: {', '.join(report['lost'])}", file=sys.stderr)
    return int(args.require_five and not report["threshold_reached"])


if __name__ == "__main__":
    sys.exit(main())
