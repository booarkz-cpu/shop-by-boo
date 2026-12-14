#!/usr/bin/env python3
"""Run repository consistency checks and retain a complete, explicitly limited audit report."""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from itertools import zip_longest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHECKS = (
    ("requirements", "scripts/audit/requirements_register.py", "--check"),
    ("source-traceability", "scripts/audit/source_traceability.py", "--check"),
    ("architecture", "scripts/audit/check_architecture.py", "--check"),
    ("project-matrices", "scripts/audit/project_matrices.py", "--check"),
    ("state-tracking", "scripts/audit/state_tracking.py", "--check"),
    ("admin-feature-parity", "scripts/audit/admin_feature_parity.py", "--check"),
    ("project-map", "scripts/generate-project-map.py", "--check"),
    ("screenshot-inventory", "scripts/audit/check_screenshots.py", "--check"),
    ("release-notes", "scripts/audit/check_release_changelog.py"),
    ("documentation-links", "scripts/check-doc-links.py"),
    ("runtime-placeholders", "scripts/check-runtime-placeholders.py"),
    ("tracked-secrets", "scripts/ci/secret-leak-check.py"),
)
LIMITATIONS = [
    "Проверена согласованность исходников и документов; полный набор продуктовых тестов здесь не запускается.",
    "Статусы и пути evidence объявлены реестром. Этот запуск не подтверждает повторное выполнение исторических проверок.",
    "Критерии и зависимости, не выделенные в структурированные поля, остаются в полном исходном тексте; неизвестные связи не выдумываются.",
    "Сборки, платежи, VPN, физические устройства, VPS, подписи и production-проверки требуют отдельных подтверждений.",
]


def module(root: Path, name: str):
    qualified = f"{__package__}.{name}" if __package__ else "audit_" + name
    spec = importlib.util.spec_from_file_location(qualified, root / "scripts/audit" / (name + ".py"))
    if spec is None or spec.loader is None:
        raise ValueError("Audit module could not be loaded: " + name)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def redact(value: str) -> str:
    for key, secret in os.environ.items():
        if re.search(r"secret|token|password|credential|api_?key", key, re.I) and len(secret) >= 8:
            value = value.replace(secret, "[REDACTED]")
    value = re.sub(r"(?i)(authorization\s*[:=]\s*(?:bearer|basic)\s+)\S+", r"\1[REDACTED]", value)
    return re.sub(r"(https?://)[^\s/@]+:[^\s/@]+@", r"\1[REDACTED]@", value)


def run_check(root: Path, command: list[str], timeout: float = 180) -> dict:
    start = time.monotonic()
    try:
        result = subprocess.run(command, cwd=root, capture_output=True, text=True, errors="replace",
                                timeout=timeout, check=False)
        code, output = result.returncode, result.stdout + result.stderr
        reason = None
    except subprocess.TimeoutExpired as exc:
        def decoded(value):
            return value.decode(errors="replace") if isinstance(value, bytes) else value or ""
        code, output, reason = 124, decoded(exc.stdout) + decoded(exc.stderr), "timeout"
    except OSError as exc:
        code, output, reason = 127, str(exc), "execution_error"
    return {"command": [redact(value) for value in command], "exit_code": code, "status": "PASS" if code == 0 else "FAIL",
            "reason": reason, "duration_seconds": round(time.monotonic() - start, 3),
            "output": redact(output)}


def checklist(root: Path, canonical: list[dict], register: list[dict], statuses: dict) -> list[dict]:
    expected = [{key: item[key] for key in ("id", "lines", "sha", "path")} for item in canonical]
    ids = [item["id"] for item in canonical]
    if not ids or len(ids) != len(set(ids)) or expected != register or set(statuses) - set(ids):
        raise ValueError("Canonical requirements do not match the registered identities, hashes or order")
    rows = []
    for item in canonical:
        identity = item["id"]
        record = statuses.get(identity)
        state = record.get("status") if isinstance(record, dict) else None
        if not isinstance(state, str) or not state.strip():
            raise ValueError(f"{identity}: missing explicit requirement status")
        evidence = record.get("evidence", [])
        if not isinstance(evidence, list) or any(not isinstance(ref, str) or not ref.strip() for ref in evidence):
            raise ValueError(f"{identity}: invalid evidence reference")
        if state in {"PASS", "PARTIAL"} and not evidence:
            raise ValueError(f"{identity}: missing evidence")
        note = record.get("note", "")
        if not isinstance(note, str) or (state != "PASS" and not note.strip()):
            raise ValueError(f"{identity}: missing explanation for {state}")
        rows.append({
            "id": item["id"], "product": item["product"],
            "source": {key: item[key] for key in ("path", "lines", "sha", "text")},
            "declared_status": state,
            "declared_evidence": evidence,
            "note": note, "platforms": record.get("platforms"),
            "acceptance_criteria": record.get("acceptance_criteria"),
            "dependencies": record.get("dependencies"),
            "declared_release_evidence": record.get("release_evidence", []),
            "execution_in_this_audit": None,
        })
    return rows


def render_acceptance_inventory(requirements: list[dict]) -> str:
    """Generate a reproducible inventory without claiming new acceptance evidence."""
    lines = [
        "# Autonomous acceptance checklist", "",
        "Source: docs/prompts/MASTER_PROMPT_V6.md, docs/requirements/register.json and "
        "docs/requirements/status.json. Statuses are declared, not newly certified.", "",
        "| ID | Original wording | Description / section | Criteria | Dependencies | Status | "
        "Code / evidence references | Test | Evidence note | Date | Version |",
        "|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for item in requirements:
        source = item["source"]
        cells = [
            item["id"], source["text"], source["path"],
            item["acceptance_criteria"] or "Проверить исходное требование целиком",
            item["dependencies"] or "Не зафиксированы", item["declared_status"],
            "; ".join(item["declared_evidence"]) or "—", "Не выделен отдельно",
            item["note"] or "См. реестр статусов; независимая проверка не выполнялась", "—", "—",
        ]
        lines.append("| " + " | ".join(escape(cell) for cell in cells) + " |")
    return "\n".join(lines) + "\n"


def validate_acceptance_inventory(root: Path, requirements: list[dict]) -> None:
    """Reject missing, duplicated or stale acceptance inventory rows."""
    path = root / "docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md"
    expected = render_acceptance_inventory(requirements).splitlines()
    actual = path.read_text(encoding="utf-8").splitlines()
    for number, (canonical, saved) in enumerate(zip_longest(expected, actual), start=1):
        if canonical != saved:
            raise ValueError(
                f"Stale acceptance inventory at line {number}. "
                "Regenerate with python scripts/audit/run_full_audit.py --write-acceptance-inventory"
            )


def collect(root: Path, *, validate_inventory: bool = True) -> tuple[list[dict], dict]:
    parser = module(root, "requirements_register")
    register = parser.load_decisions((root / "docs/requirements/register.json").read_text(encoding="utf-8"))
    statuses = parser.load_decisions((root / "docs/requirements/status.json").read_text(encoding="utf-8"))
    readiness = module(root, "check_release_readiness").inspect(root)
    requirements = checklist(root, parser.parse(), register, statuses)
    if validate_inventory:
        validate_acceptance_inventory(root, requirements)
    return requirements, readiness


def git_value(root: Path, *args: str) -> str | None:
    try:
        result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True,
                                timeout=10, check=False)
        return result.stdout.strip() if result.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired):
        return None


def escape(value: object) -> str:
    return str(value).replace("|", r"\|").replace("\n", " ").replace("<", "&lt;").replace(">", "&gt;")


def render(report: dict) -> str:
    meta = report["run"]
    rows = ["# Полный перечень требований: отчёт ограниченного автономного аудита", "",
            "Проверки этого запуска охватывают согласованность реестра, исходников и документации. "
            "Зелёный аудит не означает готовность продукта к релизу.", "",
            f"Commit: `{meta['commit']}`; branch: `{meta['branch']}`; "
            f"environment: `{meta['environment']}`; UTC: `{meta['generated_at']}`.",
            f"Python: `{meta['python_version']}`; Git: `{meta['git_version']}`.",
            f"Workflow: {meta['workflow_run_url'] or 'Не сопоставлен'}.", "",
            f"Результат проверок аудита: **{'PASS' if report['audit_passed'] else 'FAIL'}**. "
            f"Полнота перечня: **{report['checklist_complete']}**. "
            "Повторное выполнение всех продуктовых проверок: **нет**.", "",
            "## Выполненные команды", "",
            "| Проверка | Команда | Код выхода | Результат | Секунды | Лог |",
            "| --- | --- | ---: | --- | ---: | --- |"]
    for check in report["checks"]:
        rows.append("| " + " | ".join(escape(value) for value in (
            check["id"], " ".join(check["command"]), check["exit_code"],
            check["status"], check["duration_seconds"], check["log_path"])) + " |")
    rows += ["", "## Заявленные статусы требований", "",
             "`checklist-results.json` содержит полный исходный текст, диапазон, SHA, продукт, статус, "
             "примечание и объявленные evidence каждого требования. Неизвестные критерии и зависимости "
             "не подменяются автоматически придуманными связями.", "",
             "| Статус | Требований |", "| --- | ---: |"]
    if report["requirement_counts"] is None:
        rows.append("| Не удалось прочитать реестр | — |")
    else:
        rows += [f"| {name} | {count} |" for name, count in report["requirement_counts"].items()]
    readiness = report["release_readiness_declarations"]
    if readiness is not None:
        rows += ["", f"Объявленная готовность к новому релизу: **{readiness['ready']}**. "
                 f"Незавершённых требований: **{len(readiness['pending'])}**.",
                 "Флаги манифеста: `" + json.dumps(readiness["flags"], sort_keys=True) + "`."]
    rows += ["", "## Полный перечень", "",
             "| ID | Заявленный статус | Источник и SHA | Примечание |",
             "| --- | --- | --- | --- |"]
    for item in report["requirements"]:
        source = item["source"]
        rows.append("| " + " | ".join(escape(value) for value in (
            item["id"], item["declared_status"],
            f"{source['path']}; L{source['lines'][0]}–L{source['lines'][1]}; {source['sha']}",
            item["note"] or "Не сопоставлено")) + " |")
    rows += ["", "## Ошибки аудита", ""]
    rows += ["- " + escape(error) for error in report["errors"]] or ["Ошибок согласованности не обнаружено."]
    rows += ["", "## Ограничения", ""]
    rows += ["- " + item for item in report["limitations"]]
    rows += ["", "Счётчики продуктовых тестов, skipped tests и coverage этим запуском не измеряются. "
             "Поля test_counts и skipped_tests остаются null. Скриншоты не создаются; "
             "ссылки на отдельные внешние артефакты не придумываются.", ""]
    return "\n".join(rows)


def verify_results(root: Path, output: Path) -> None:
    """Check a successful report against this checkout without executing commands from the report."""
    parser = module(ROOT, "requirements_register")
    report = parser.load_decisions((output / "checklist-results.json").read_text(encoding="utf-8"))
    commit = git_value(root, "rev-parse", "HEAD")
    if not commit or report["run"]["commit"] != commit:
        raise ValueError("Audit does not match the checked-out commit")
    if (report["schema_version"] != 1 or report["audit_passed"] is not True
            or report["checklist_complete"] is not True or report["full_product_verification"] is not False
            or report["errors"] != [] or report["limitations"] != LIMITATIONS):
        raise ValueError("Expected a complete, successful consistency audit")
    rows, readiness = collect(root)
    counts = Counter(item["declared_status"] for item in rows)
    totals = {name: counts[name] for name in parser.STATUSES}
    if (report["requirements"] != rows or report["release_readiness_declarations"] != readiness
            or report["requirement_counts"] != totals or sum(totals.values()) != len(rows)):
        raise ValueError("Audit inventory or readiness differs from source")
    for result, (identity, *args) in zip(report["checks"], CHECKS, strict=True):
        relative = f"logs/{identity}.txt"
        if (result["id"] != identity or result["log_path"] != relative or result["status"] != "PASS"
                or type(result["exit_code"]) is not int or result["exit_code"] != 0
                or result["reason"] is not None or result["command"][1:] != args):
            raise ValueError(f"Inconsistent audit result for {identity}")
        if hashlib.sha256((output / relative).read_bytes()).hexdigest() != result["log_sha256"]:
            raise ValueError(f"Audit log checksum mismatch for {identity}")
    if (output / "FULL_AUDIT_REPORT.md").read_text(encoding="utf-8") != render(report):
        raise ValueError("Markdown audit does not match JSON")


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-ready", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--verify-results", action="store_true", help="Verify saved audit reports and command logs")
    mode.add_argument("--write-acceptance-inventory", action="store_true",
                        help="Regenerate the Markdown inventory from canonical requirements")
    args = parser.parse_args(argv)
    if args.write_acceptance_inventory:
        requirements, _ = collect(root, validate_inventory=False)
        path = root / "docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md"
        path.write_text(render_acceptance_inventory(requirements), encoding="utf-8")
        validate_acceptance_inventory(root, requirements)
        print(f"Acceptance inventory generated: {len(requirements)} requirements")
        return 0
    output = root / "artifacts/audit"
    if args.verify_results:
        if args.require_ready:
            parser.error("--require-ready requires a fresh audit")
        try:
            verify_results(root, output)
        except (OSError, ValueError, KeyError, TypeError, ImportError, SyntaxError) as exc:
            print("Audit verification failed:", redact(str(exc)), file=sys.stderr)
            return 1
        print("Audit reports and command logs match this checkout")
        return 0
    output.mkdir(parents=True, exist_ok=True)
    (output / "logs").mkdir(exist_ok=True)
    checks = []
    for identity, script, *options in CHECKS:
        result = run_check(root, [sys.executable, script, *options])
        log_path = "logs/" + identity + ".txt"
        log = result.pop("output").encode("utf-8")
        (output / log_path).write_bytes(log)
        result["log_sha256"] = hashlib.sha256(log).hexdigest()
        checks.append({"id": identity, **result, "log_path": log_path})
    errors = []
    requirement_counts = None
    try:
        requirements, readiness = collect(root)
        counts = Counter(item["declared_status"] for item in requirements)
        statuses = module(ROOT, "requirements_register").STATUSES
        if set(counts) - set(statuses):
            raise ValueError("Invalid requirement status in checklist")
        requirement_counts = {name: counts[name] for name in statuses}
    except (OSError, ValueError, KeyError, TypeError, ImportError, SyntaxError) as exc:
        requirements, readiness = [], None
        errors.append(redact(str(exc)))
    run_id = os.environ.get("GITHUB_RUN_ID")
    repository = os.environ.get("GITHUB_REPOSITORY")
    report = {
        "schema_version": 1,
        "run": {"commit": git_value(root, "rev-parse", "HEAD"),
                "branch": git_value(root, "symbolic-ref", "--quiet", "--short", "HEAD"),
                "workflow_ref": os.environ.get("GITHUB_REF"),
                "environment": "GitHub Actions" if os.environ.get("GITHUB_ACTIONS") == "true" else "local",
                "generated_at": datetime.now(timezone.utc).isoformat(),
                "python_version": sys.version.split()[0], "git_version": git_value(root, "--version"),
                "workflow_run_url": f"https://github.com/{repository}/actions/runs/{run_id}" if repository and run_id else None},
        "audit_passed": not errors and all(item["exit_code"] == 0 for item in checks),
        "checklist_complete": not errors, "full_product_verification": False,
        "requirement_counts": requirement_counts,
        "checks": checks, "requirements": requirements, "release_readiness_declarations": readiness,
        "test_counts": None, "skipped_tests": None, "screenshots": [], "artifact_links": [],
        "errors": errors, "limitations": LIMITATIONS,
    }
    (output / "checklist-results.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output / "FULL_AUDIT_REPORT.md").write_text(render(report), encoding="utf-8")
    print(f"Autonomous audit: {'PASS' if report['audit_passed'] else 'FAIL'}; "
          f"requirements: {len(requirements)}; release declarations ready: {readiness['ready'] if readiness else False}")
    print("Reports: artifacts/audit/checklist-results.json; artifacts/audit/FULL_AUDIT_REPORT.md")
    return 0 if report["audit_passed"] and (not args.require_ready or readiness is not None and readiness["ready"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
