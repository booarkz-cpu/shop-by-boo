#!/usr/bin/env python3
"""Собрать живые документы состояния из реестра требований (REQ-GOV-0012).

Пишет три файла и ничего не выдумывает сверх status.json:

    python scripts/audit/state_tracking.py
    python scripts/audit/state_tracking.py --check
"""
from __future__ import annotations

import importlib.util
import json
import sys
from collections import Counter
from pathlib import Path


def _load_register():
    path = Path(__file__).resolve().parent / "requirements_register.py"
    spec = importlib.util.spec_from_file_location("requirements_register_for_state", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("requirements_register.py is missing")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


register = _load_register()

ROOT = register.ROOT
DOCS = ROOT / "docs"
TARGETS = (
    "IMPLEMENTATION_STATUS.md",
    "MASTER_ROADMAP.md",
    "KNOWN_LIMITATIONS.md",
)
BLOCKED = ("BLOCKED_EXTERNAL", "BLOCKED_SECRETS", "SOURCE_UNAVAILABLE")
OPEN = ("PARTIAL", "NOT_IMPLEMENTED", "NOT_TESTED", *BLOCKED, "FAIL")


def load() -> tuple[list[dict], dict]:
    items = register.parse()
    status = json.loads(register.STATUS.read_text(encoding="utf-8"))
    return items, status


def state_of(status: dict, item: dict) -> str:
    return status.get(item["id"], {}).get("status", "NOT_TESTED")


def note_of(status: dict, item: dict) -> str:
    return (status.get(item["id"], {}).get("note") or "").replace("\n", " ").strip()


def cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def distribution() -> tuple[str, str]:
    manifest = json.loads((ROOT / "release-manifest.template.json").read_text(encoding="utf-8"))
    return manifest["distribution_tag"], manifest["version"]


def render_status(items: list[dict], status: dict) -> str:
    tag, version = distribution()
    counts = Counter(state_of(status, item) for item in items)
    total = len(items)
    lines = [
        "# Статус реализации",
        "",
        "Файл собирает `scripts/audit/state_tracking.py` из `docs/requirements/status.json`. Вручную его не правят.",
        "",
        f"Дистрибутив `{tag}`, runtime/API `{version}`. Требований: **{total}**. "
        f"Подтверждено (`PASS`): **{counts['PASS']}**.",
        "",
        "Журнал этапов до 16.11.2026 лежит в [ru/new/IMPLEMENTATION_STATUS.md](ru/new/IMPLEMENTATION_STATUS.md). "
        "Там 653 требования и счётчики той даты. Текущие числа — только в таблице ниже.",
        "",
        "| Статус | Сколько |",
        "| --- | ---: |",
    ]
    for name in register.STATUSES:
        lines.append(f"| `{name}` | {counts[name]} |")
    lines += [
        "",
        "| Раздел | Всего | PASS | PARTIAL | Не сделано | Блок | Не сверено | FAIL | Не применимо или отменено |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for prefix, title in register.AREA.items():
        group = [item for item in items if item["prefix"] == prefix]
        if not group:
            continue
        counted = Counter(state_of(status, item) for item in group)
        blocked = sum(counted[name] for name in BLOCKED)
        lines.append(
            f"| {title} | {len(group)} | {counted['PASS']} | {counted['PARTIAL']} | "
            f"{counted['NOT_IMPLEMENTED']} | {blocked} | {counted['NOT_TESTED']} | "
            f"{counted['FAIL']} | {counted['NOT_APPLICABLE'] + counted['RETIRED_BY_OWNER']} |"
        )
    lines += [
        "",
        "Подробности и доказательства: [реестр](REQUIREMENTS_MASTER_REGISTER.md), "
        "[матрица выполнения](PROJECT_COMPLETION_MATRIX.md), [журнал](AUTOMATION_LOG.md).",
        "Открытая очередь: [дорожная карта](MASTER_ROADMAP.md). "
        "Внешние препятствия: [известные ограничения](KNOWN_LIMITATIONS.md).",
        "",
    ]
    return "\n".join(lines)


def render_roadmap(items: list[dict], status: dict) -> str:
    lines = [
        "# Дорожная карта",
        "",
        "Файл собирает `scripts/audit/state_tracking.py`. Календарных сроков здесь нет: объём указан числом требований.",
        "Закрытое требование имеет статус `PASS`, `NOT_APPLICABLE` или `RETIRED_BY_OWNER`. Остальные остаются в очереди.",
        "",
        "Полный список открытых идентификаторов со ссылкой на формулировку: "
        "[матрица предстоящих работ](PROJECT_WORKLOAD_MATRIX.md).",
        "История выполнения и исходные критерии приёмки: [полный реестр закрытых задач GitHub](tasks/closed/README.md).",
        "",
        "## Что нельзя закрыть из репозитория",
        "",
        "Статусы `BLOCKED_EXTERNAL`, `BLOCKED_SECRETS` и `SOURCE_UNAVAILABLE` не переводятся в `PASS` "
        "без названного внешнего условия. Текст условия — в [известных ограничениях](KNOWN_LIMITATIONS.md).",
        "",
        "## Чего в коде ещё нет",
        "",
        "| ID | Что осталось |",
        "| --- | --- |",
    ]
    missing = [item for item in items if state_of(status, item) == "NOT_IMPLEMENTED"]
    if not missing:
        lines.append("| — | Нет |")
    for item in missing:
        lines.append(f"| `{item['id']}` | {cell(note_of(status, item) or item['text'])} |")
    lines += [
        "",
        "## Очередь по разделам",
        "",
        "Сначала сверяются требования `NOT_TESTED`, если код или документ уже есть. "
        "Затем закрывается остаток у `PARTIAL`. Заблокированные и несделанные строки выше не обходятся.",
        "",
        "| Раздел | PARTIAL | NOT_TESTED | Не сделано | Блок | FAIL |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for prefix, title in register.AREA.items():
        group = [item for item in items if item["prefix"] == prefix]
        counted = Counter(state_of(status, item) for item in group)
        blocked = sum(counted[name] for name in BLOCKED)
        if not any(counted[name] for name in OPEN):
            continue
        lines.append(
            f"| {title} | {counted['PARTIAL']} | {counted['NOT_TESTED']} | "
            f"{counted['NOT_IMPLEMENTED']} | {blocked} | {counted['FAIL']} |"
        )
    lines += [
        "",
        "Один открытый pull request. Статус `PASS` ставится только с путём к файлу, который есть в дереве, "
        "и с примечанием, что именно проверено.",
        "",
    ]
    return "\n".join(lines)


def render_limits(items: list[dict], status: dict) -> str:
    lines = [
        "# Известные ограничения",
        "",
        "Файл собирает `scripts/audit/state_tracking.py` из записей реестра со статусами "
        "`BLOCKED_EXTERNAL`, `BLOCKED_SECRETS` и `SOURCE_UNAVAILABLE`.",
        "Более ранний список, не пересобранный из текущего реестра: "
        "[ru/new/KNOWN_LIMITATIONS.md](ru/new/KNOWN_LIMITATIONS.md).",
        "",
        "| ID | Статус | Что мешает | Доказательство |",
        "| --- | --- | --- | --- |",
    ]
    blocked = [item for item in items if state_of(status, item) in BLOCKED]
    if not blocked:
        lines.append("| — | — | Нет | — |")
    for item in blocked:
        record = status.get(item["id"], {})
        evidence = ", ".join(f"`{path}`" for path in record.get("evidence", [])) or "—"
        lines.append(
            f"| `{item['id']}` | `{state_of(status, item)}` | "
            f"{cell(note_of(status, item) or 'примечание не записано')} | {cell(evidence)} |"
        )
    lines += [
        "",
        "Требования со статусом `NOT_IMPLEMENTED` перечислены в [дорожной карте](MASTER_ROADMAP.md). "
        "Это отсутствие функции, а не внешняя блокировка.",
        "",
    ]
    return "\n".join(lines)


def documents(items: list[dict], status: dict) -> dict[str, str]:
    return {
        "IMPLEMENTATION_STATUS.md": render_status(items, status),
        "MASTER_ROADMAP.md": render_roadmap(items, status),
        "KNOWN_LIMITATIONS.md": render_limits(items, status),
    }


def main(argv: list[str] | None = None) -> int:
    check = "--check" in (argv if argv is not None else sys.argv[1:])
    rendered = documents(*load())
    stale = []
    for name, contents in rendered.items():
        path = DOCS / name
        if check:
            if not path.is_file() or path.read_text(encoding="utf-8") != contents:
                stale.append(name)
        else:
            path.write_text(contents, encoding="utf-8")
            print(path.relative_to(ROOT))
    if stale:
        print("Обновите документы: python scripts/audit/state_tracking.py: " + ", ".join(stale), file=sys.stderr)
        return 1
    if check:
        print("state tracking documents OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
