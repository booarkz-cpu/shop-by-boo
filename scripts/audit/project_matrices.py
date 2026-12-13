#!/usr/bin/env python3
"""Generate the three-product workload and completion matrices from the canonical register."""
from __future__ import annotations

import argparse
import sys
from collections import Counter, defaultdict

if __package__:
    from . import requirements_register as register
else:
    import requirements_register as register


PRODUCTS = {
    "Клиент": "Корги Люси: Клиент",
    "Магазин": "VPN Shop by Corgi Lucy",
    "Админка": "Lucy Admin",
    "Все три": "Общие требования",
}
CLOSED = {"PASS", "NOT_APPLICABLE", "RETIRED_BY_OWNER"}


def render(entries: list[dict], statuses: dict) -> tuple[str, str]:
    counts = {product: Counter() for product in PRODUCTS}
    queue = defaultdict(list)
    seen = set()
    for entry in entries:
        identity = entry["id"]
        state = statuses.get(identity, {}).get("status", "NOT_TESTED")
        if identity in seen or state not in register.STATUSES:
            raise ValueError(f"Повтор идентификатора или неизвестный статус: {identity} ({state})")
        seen.add(identity)
        product = entry["product"]
        counts[product][state] += 1
        if state not in CLOSED:
            first = entry["lines"][0]
            link = f"[{identity}](prompts/MASTER_PROMPT_V6.md?plain=1#L{first})"
            note = statuses.get(identity, {}).get("note", "")
            reason = " ".join(note.strip().splitlines()) if isinstance(note, str) else ""
            reason = reason or "Нет пояснения в реестре"
            reason = reason.replace("|", r"\|").replace("<", "&lt;").replace(">", "&gt;")
            queue[product, entry["prefix"], state].append((link, reason))
    if statuses.keys() - seen:
        raise ValueError("В реестре статусов есть требования, отсутствующие в исходном задании")

    workload = [
        "# Матрица предстоящих работ", "",
        "В таблицах указано, что осталось проверить или реализовать. Ссылка в первом столбце ведёт "
        "к исходной формулировке. Пути к доказательствам собраны в [реестре](REQUIREMENTS_MASTER_REGISTER.md).",
        "", "Каждый идентификатор входит в очередь один раз. Требования со статусами "
        "`PASS`, `NOT_APPLICABLE` и `RETIRED_BY_OWNER` исключены из очереди. "
        "Объём указан в требованиях, без оценки в часах.",
        "", "[Правила планирования](PROJECT_BALANCED_DEVELOPMENT.md) · "
        "[Сводка по продуктам](PROJECT_COMPLETION_MATRIX.md)",
    ]
    for product, title in PRODUCTS.items():
        workload.extend(["", f"## {title}", "", "| Требование | Раздел | Статус | Что осталось |",
                         "| --- | --- | --- | --- |"])
        if not any(scope == product for scope, _, _ in queue):
            workload.append("| — | Все разделы | — | Открытых требований нет |")
        for prefix, area in register.AREA.items():
            for state in register.STATUSES:
                for link, reason in queue.get((product, prefix, state), []):
                    workload.append(f"| {link} | {area} | `{state}` | {reason} |")

    completion = [
        "# Матрица выполнения требований", "",
        "Каждая колонка соответствует области из исходного реестра. Общие требования учитываются "
        "один раз. Строка `PASS` показывает число принятых требований с доказательствами. "
        "Отсутствующую запись сводка учитывает в `NOT_TESTED`, а полный аудит отклоняет.",
        "", "| Статус | " + " | ".join(PRODUCTS.values()) + " | Итого |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for state in register.STATUSES:
        values = [counts[product][state] for product in PRODUCTS]
        if sum(values):
            completion.append(f"| `{state}` | " + " | ".join(map(str, values)) + f" | {sum(values)} |")
    totals = [sum(c.values()) for c in counts.values()]
    completion.extend(["| Всего | " + " | ".join(map(str, totals)) + f" | {sum(totals)} |", "",
                       "[Открытые требования](PROJECT_WORKLOAD_MATRIX.md) · "
                       "[Правила планирования](PROJECT_BALANCED_DEVELOPMENT.md) · "
                       "[Реестр доказательств](REQUIREMENTS_MASTER_REGISTER.md)"])
    return "\n".join(workload) + "\n", "\n".join(completion) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="check both documents without rewriting them")
    args = parser.parse_args()
    try:
        statuses = register.load_decisions(register.STATUS.read_text(encoding="utf-8"))
    except ValueError as exc:
        print(f"{register.STATUS}: {exc}", file=sys.stderr)
        return 1
    documents = render(register.parse(), statuses)
    stale = []
    for name, contents in zip(("PROJECT_WORKLOAD_MATRIX.md", "PROJECT_COMPLETION_MATRIX.md"), documents):
        path = register.ROOT / "docs" / name
        if args.check:
            if not path.is_file() or path.read_text(encoding="utf-8") != contents:
                stale.append(name)
        else:
            path.write_text(contents, encoding="utf-8")
    if stale:
        print("Обновите матрицы командой python scripts/audit/project_matrices.py: " + ", ".join(stale), file=sys.stderr)
    return int(bool(stale))


if __name__ == "__main__":
    raise SystemExit(main())
