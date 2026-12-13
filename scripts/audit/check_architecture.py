#!/usr/bin/env python3
"""Архитектурные инварианты сервисов (REQ-ARCH-0006): циклы импортов и границы доступа.

Три независимые проверки, без запуска приложений и без ключей:

1. Все новые циклические связи при загрузке модулей запрещены.
   --strict также отклоняет известные взаимные импорты с app.main.
   Импорты внутри функций не участвуют в проверке.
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

import argparse
import ast
import importlib.util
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


# Only these pairs of edges predate relative-import analysis. Remove each pair
# when its registration code is decoupled. New edges within an SCC still fail.
MAIN_REGISTRATIONS = {
    'shop': frozenset({
        'admin_api', 'admin_auth_api', 'auth_api', 'backups_api', 'content_branding_api',
        'customer_api', 'customer_ops_api', 'enterprise_api', 'marketing_api',
        'notifications_status_api', 'operations_api', 'payment_platform_api', 'payments_api',
        'recovery_api', 'schedulers', 'staging_e2e_api',
    }),
    'support-pro': frozenset({'email_admin', 'email_inbound', 'helpdesk_admin', 'operations', 'portal'}),
}


def known_edges(service: str) -> set[tuple[str, str]]:
    return {(a, b) for name in MAIN_REGISTRATIONS[service]
            for a, b in [('app.main', f'app.{name}'), (f'app.{name}', 'app.main')]}


def modules(tree: Path) -> dict[str, Path]:
    """Модули пакета: 'app', 'app.gateways', 'app.models', …"""
    found: dict[str, Path] = {}
    for path in sorted(tree.rglob('*.py')):
        rel = path.relative_to(tree.parent)
        name = '.'.join(rel.with_suffix('').parts)
        found[name] = path
    return found


def top_level_imports(path: Path, module_name: str) -> set[str]:
    """Collect module and class-body imports, including relative ones, without executing the file."""
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    package = module_name.rpartition('.')[0]
    found: set[str] = set()

    class Imports(ast.NodeVisitor):
        def visit_FunctionDef(self, node):
            # Functions (including methods) run later. Class bodies run when imported.
            return None

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_Import(self, node):
            found.update(alias.name for alias in node.names)

        def visit_ImportFrom(self, node):
            base = importlib.util.resolve_name('.' * node.level + (node.module or ''), package)
            if node.module:
                found.add(base)
            found.update(f'{base}.{alias.name}' for alias in node.names if alias.name != '*')

    Imports().visit(tree)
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


def dependency_graph(own: dict[str, Path], imports: dict[str, set[str]]) -> dict[str, set[str]]:
    graph = {name: set() for name in own}
    for name, imported in imports.items():
        for symbol in imported:
            target = resolve(symbol, own, {})
            if target:
                dep = target.split(':', 1)[1]
                if dep != name:
                    graph[name].add(dep)
    return graph


def find_cycles(own: dict[str, Path]) -> list[list[str]]:
    imports = {name: top_level_imports(path, name) for name, path in own.items()}
    return components(dependency_graph(own, imports))


def components(graph: dict[str, set[str]]) -> list[list[str]]:
    """Циклы импортов верхнего уровня (Tarjan SCC, итеративный)."""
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


def cycle_edges(graph: dict[str, set[str]]) -> set[tuple[str, str]]:
    return {(src, dst) for group in components(graph) for src in group for dst in graph[src] if dst in group}


def main(*, strict: bool = False) -> int:
    errors: list[str] = []
    sets = {name: modules(path) for name, path in TREES.items()}
    own_names = {name: set(mods) for name, mods in sets.items()}

    for name, tree in TREES.items():
        other_name = 'support-pro' if name == 'shop' else 'shop'
        own, other = sets[name], sets[other_name]
        own_set, other_set = own_names[name], own_names[other_name]

        imports = {key: top_level_imports(path, key) for key, path in own.items()}
        for module_name, path in sorted(own.items()):
            for imported in sorted(imports[module_name]):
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
                        f'{path.relative_to(ROOT)}: DSN чужой базы `{db}` '
                        f'(ожидалась база `{expected}`)'
                    )

        actual = cycle_edges(dependency_graph(own, imports))
        known = known_edges(name)
        for src, dst in sorted(actual & known):
            print(f'{name}: известный циклический импорт {src} -> {dst}')
        for src, dst in sorted(actual if strict else actual - known):
            errors.append(f'{name}: цикл импортов верхнего уровня, связь {src} -> {dst}')
        if not strict:
            for src, dst in sorted(known - actual):
                errors.append(f'{name}: удалите устаревшее исключение {src} -> {dst}')

    for error in errors:
        print(f'x:1:1: {error}', file=sys.stderr)
    print('architecture ' + ('FAILED' if errors else 'OK'))
    return 1 if errors else 0


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Check service boundaries and forbid new cycles')
    parser.add_argument('--strict', action='store_true', help='Reject existing cycles as well')
    raise SystemExit(main(strict=parser.parse_args().strict))
