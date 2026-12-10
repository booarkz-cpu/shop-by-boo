#!/usr/bin/env python3
"""Архитектурные инварианты сервисов (REQ-ARCH-0006): циклы импортов и границы доступа.

Три независимые проверки, без запуска приложений и без ключей:

1. Циклические импорты. Внутри каждого пакета `app`
   (`services/backend/app`, `services/support-pro/app`) не должно быть циклов
   импортов верхнего уровня. Граф строится по AST; рёбра — только импорты,
   выполняющиеся при загрузке модуля (тело модуля, включая верхнеуровневый
   `try:`). Ленивые импорты внутри функций — осознанный способ разорвать цикл
   и рёбрами не считаются.
2. Границы сервисов. Магазин и Support Pro — два процесса с разными базами.
   Support Pro не импортирует модули магазина, магазин не импортирует модули
   Support Pro. Канонический канал связи — HTTP: `shop_bridge.py` →
   `SHOP_BRIDGE_URL` и `POST /email/inbound` у Support Pro.
3. Границы баз данных. В исходниках сервиса не должно быть DSN чужой базы:
   `…/vpnshop` у Support Pro, `…/support` у магазина (по тексту DSN
   `postgresql://…@host:5432/<dbname>`).

    python scripts/audit/check_architecture.py           # проверить
    python scripts/audit/check_architecture.py --check   # то же; флаг для единообразия CI
"""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TREES = {
    'shop': ROOT / 'services/backend/app',
    'support-pro': ROOT / 'services/support-pro/app',
}
# DSN чужой базы: postgresql[+driver]://user:pass@host:port/dbname
DSN = re.compile(r"postgresql(?:\+\w+)?://[^\s'\"@]+(?::[^\s'\"@]+)?@(?P<host>[^\s'\"/:]+):(?P<port>\d+)/(?P<db>\w+)")


def modules(tree: Path) -> dict[str, Path]:
    """Модули пакета: 'app', 'app.gateways', 'app.models', …"""
    found: dict[str, Path] = {}
    for path in sorted(tree.rglob('*.py')):
        rel = path.relative_to(tree.parent)
        name = '.'.join(rel.with_suffix('').parts)
        found[name] = path
    return found


def top_level_imports(path: Path) -> set[str]:
    """Импорты уровня модуля (тело модуля и его верхнеуровневые блоки)."""
    tree = ast.parse(path.read_text(encoding='utf-8'))
    found: set[str] = set()

    def scan(statements: list[ast.stmt]) -> None:
        for node in statements:
            if isinstance(node, ast.Import):
                for alias in node.names:
                    found.add(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    found.add(node.module)
                for alias in node.names:
                    if node.module:
                        found.add(f'{node.module}.{alias.name}')
                    elif node.level and alias.name:
                        found.add(alias.name)
            elif isinstance(node, (ast.Try, ast.If, ast.With)):
                scan(list(node.body) + list(node.orelse))

    scan(list(tree.body))
    return found


def resolve(name: str, own: dict[str, Path], other: dict[str, Path]) -> str | None:
    """Куда ведёт импорт: внутри своего дерева, в чужое дерево или мимо."""
    parts = name.split('.')
    for end in range(len(parts), 0, -1):
        candidate = '.'.join(parts[:end])
        if candidate in own:
            return 'own:' + candidate
        if candidate in other:
            return 'other:' + candidate
    return None


def find_cycles(own: dict[str, Path]) -> list[list[str]]:
    """Циклы импортов верхнего уровня (Tarjan SCC, итеративный)."""
    graph: dict[str, set[str]] = {}
    for name, path in own.items():
        graph.setdefault(name, set())
        for imported in top_level_imports(path):
            target = resolve(imported, own, {})
            if target and target.startswith('own:'):
                dep = target.split(':', 1)[1]
                if dep != name:
                    graph[name].add(dep)
    index, low, stack, on_stack, counter, cycles = {}, {}, [], set(), [0], []
    for root in graph:
        if root in index:
            continue
        work = [(root, iter(sorted(graph[root])))]
        index[root] = low[root] = counter[0] = counter[0] + 1
        stack.append(root)
        on_stack.add(root)
        while work:
            node, it = work[-1]
            advanced = False
            for nxt in it:
                if nxt not in index:
                    index[nxt] = low[nxt] = counter[0] = counter[0] + 1
                    stack.append(nxt)
                    on_stack.add(nxt)
                    work.append((nxt, iter(sorted(graph[nxt]))))
                    advanced = True
                    break
                if nxt in on_stack:
                    low[node] = min(low[node], index[nxt])
            if advanced:
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index[node]:
                component = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    component.append(member)
                    if member == node:
                        break
                if len(component) > 1:
                    cycles.append(sorted(component))
    return cycles


def main() -> int:
    errors: list[str] = []
    sets = {name: modules(path) for name, path in TREES.items()}
    own_names = {name: set(mods) for name, mods in sets.items()}

    for name, tree in TREES.items():
        other_name = 'support-pro' if name == 'shop' else 'shop'
        own, other = sets[name], sets[other_name]
        own_set, other_set = own_names[name], own_names[other_name]

        for module_name, path in sorted(own.items()):
            for imported in sorted(top_level_imports(path)):
                resolved = resolve(imported, own_set, other_set)
                if resolved and resolved.startswith('other:'):
                    errors.append(
                        f'{path.relative_to(ROOT)}: импорт чужого сервиса `{imported}` '
                        f'(-> {resolved.split(":", 1)[1]}). Канал связи — HTTP, не импорт.'
                    )
            text = path.read_text(encoding='utf-8')
            for match in DSN.finditer(text):
                db = match.group('db')
                expected = 'vpnshop' if name == 'shop' else 'support'
                if db != expected:
                    errors.append(
                        f'{path.relative_to(ROOT)}: DSN чужой базы `{match.group(0)}` '
                        f'(ожидалась база `{expected}`)'
                    )

        for cycle in find_cycles(own):
            errors.append(
                f'{tree.relative_to(ROOT)}: цикл импортов верхнего уровня: '
                + ' -> '.join(cycle + [cycle[0]])
            )

    for error in errors:
        print(f'x:1:1: {error}', file=sys.stderr)
    print('architecture ' + ('FAILED' if errors else 'OK'))
    return 1 if errors else 0


if __name__ == '__main__':
    raise SystemExit(main())
