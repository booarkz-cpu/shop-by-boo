#!/usr/bin/env python3
"""Build the Lucy Admin parity document from the API catalogue and client call sites."""
import argparse
import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOC = Path("docs/ADMIN_FEATURE_PARITY_MATRIX.md")
WEB = Path("apps/lucy-admin/web/src")
ANDROID = Path("apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt")
IOS = Path("apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift")
PANELS = Path("services/backend/app/mobile_panels.py")
CATALOGUE = Path("docs/API_ENDPOINTS.md")
ROW = re.compile(r"^\| `(GET|POST|PUT|PATCH|DELETE|HEAD|OPTIONS)` \| `(/api/admin/[^`]+)` \| ([^|]+) \| (.+?) \|$", re.M)
URL = r"""(?P<quote>["'`])(?P<url>/api/admin/[^"'`\s]*)(?P=quote)"""
METHOD = r"GET|POST|PUT|PATCH|DELETE"


def shape(path):
    """Unify a single variable segment only; keep the literal parts of the path distinct."""
    return re.sub(r"\{[^/{}]*\}", "{}", path.split("?", 1)[0])


def template_text(text):
    # JS and Kotlin interpolation; optInt("id") includes quotes inside the literal.
    return re.sub(r"\$\{[^{}\n]*\}|\$[A-Za-z_]\w*|\\\([A-Za-z_]\w*\)", "{}", text)


def web_calls(text):
    # Resolve module-level literal routes used as the first request argument. Leave computed routes unknown.
    for match in re.finditer(r"^const (\w+)\s*=\s*" + URL + r";\s*$", text, re.M):
        name = match[1]
        if len(re.findall(r"\b(?:const|let|var)\s+" + re.escape(name) + r"\b", text)) != 1:
            continue
        call = r"(\b(?:request|req|fetch)\(\s*)"
        text = re.sub(call + re.escape(name) + r"(?=\s*[,\)])",
                      lambda found, route=match["url"]: found[1] + '"' + route + '"', text)
        text = re.sub(call + r"`\$\{" + re.escape(name) + r"\}(?=/|`|\?)",
                      lambda found, route=match["url"]: found[1] + "`" + route, text)
    source = template_text(text)
    for match in re.finditer(r"\b(?:request|req|fetch)\(\s*" + URL, source):
        tail = source[match.end():].lstrip()
        method = re.match(r""",\s*\{\s*method\s*:\s*["'](""" + METHOD + r""")["']""", tail)
        if method:
            yield method[1], shape(match["url"])
        elif tail.startswith(")"):
            yield "GET", shape(match["url"])
        else:
            helper = re.match(r",\s*(post|put)\(", tail)
            if helper and re.search(rf"""const {helper[1]}\s*=\s*\([^;\n]*=>\s*\(\{{\s*method:\s*["']{helper[1].upper()}["']""", source):
                yield helper[1].upper(), shape(match["url"])
    # The main navigation builds a per-tab table and calls req(u[tab]) to load its data.
    if "req(u[tab])" in source:
        table = re.search(r"const u:any=\{([^;]+?)\};", text)
        if table:
            for match in re.finditer(r'\b\w+:\s*' + URL, table[1]):
                yield "GET", shape(match["url"])


def native_calls(text, platform):
    pattern = (r"\.(get|put|post|delete)\(\s*" if platform == "Android" else
               r'\.call\(\s*"(' + METHOD + r')"\s*,\s*')
    for match in re.finditer(pattern + URL, template_text(text)):
        yield match[1].upper(), shape(match["url"])
    # iOS shares its authenticated GET helper between public and admin branding.
    if platform == "iOS" and 'api.call("GET", path)' in text:
        for match in re.finditer(r"logoImage\(api,\s*" + URL, text):
            yield "GET", shape(match["url"])


def literal_path(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(part.value if isinstance(part, ast.Constant) else "{}" for part in node.values)
    return ""


def panel_cards(source):
    functions = {item.name: item for item in source.body if isinstance(item, ast.AsyncFunctionDef)}
    builders = next(item for item in source.body if isinstance(item, ast.Assign)
                    and any(isinstance(name, ast.Name) and name.id == "BUILDERS" for name in item.targets))
    for builder in builders.value.elts:
        function = functions[builder.id]
        result = next(item.value for item in function.body if isinstance(item, ast.Return))
        fields = {key.value: value for key, value in zip(result.keys, result.values)}
        actions = set()
        for call in ast.walk(function):
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name):
                continue
            if call.func.id not in {"action", "toggle"}:
                continue
            offset = 1 if call.func.id == "action" else 3
            method, url = call.args[offset:offset + 2]
            path = literal_path(url)
            if not path.startswith("/api/admin/") or method.value not in {"POST", "PUT", "DELETE"}:
                raise ValueError(f"Review mobile action in {function.name}")
            actions.add((method.value, shape(path)))
        yield fields["title"].value, sorted(actions)


def route_handlers():
    """Find qualified handler names for literal admin paths; ambiguous names stay separate."""
    handlers = {}
    base = ROOT / "services/backend"
    for file in sorted((base / "app").rglob("*.py")):
        module = ".".join(file.relative_to(base).with_suffix("").parts)
        for function in ast.parse(file.read_text()).body:
            if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for decorator in function.decorator_list:
                if not isinstance(decorator, ast.Call) or not isinstance(decorator.func, ast.Attribute) or not decorator.args:
                    continue
                path = literal_path(decorator.args[0])
                method = decorator.func.attr.upper()
                if path.startswith("/api/admin/") and method in METHOD.split("|"):
                    handlers.setdefault(f"{module}.{function.name}", []).append((method, shape(path)))
    return handlers


def api_tests():
    """Map explicit browser coverage, HTTP calls and calls to imported endpoint functions."""
    tests = {}
    handlers = route_handlers()
    for path in sorted((ROOT / "apps/lucy-admin/web/e2e").glob("*.spec.ts")):
        for annotation in re.findall(r"//\s*covers:\s*([^\n]+)", path.read_text()):
            for method, route in re.findall(r"(" + METHOD + r") (/api/admin/[^,\s]+)", annotation):
                tests.setdefault((method, shape(route)), path.relative_to(ROOT))
    for path in sorted((ROOT / "tests").rglob("test_*.py")):
        tree = ast.parse(path.read_text())
        aliases = {alias.asname or alias.name: f"{item.module}.{alias.name}"
                   for item in tree.body if isinstance(item, ast.ImportFrom) and
                   (item.module == "app" or (item.module or "").startswith("app.")) for alias in item.names}
        for function in tree.body:
            if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)) or not function.name.startswith("test_"):
                continue
            for call in (item for item in ast.walk(function) if isinstance(item, ast.Call)):
                if isinstance(call.func, ast.Name):
                    qualified = aliases.get(call.func.id)
                elif isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Name):
                    qualified = f"{aliases.get(call.func.value.id)}.{call.func.attr}"
                else:
                    continue
                for key in handlers.get(qualified, []):
                    tests.setdefault(key, path.relative_to(ROOT))
        for call in ast.walk(tree):
            if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Attribute) or not call.args:
                continue
            method = call.func.attr.upper()
            if method not in METHOD.split("|"):
                continue
            url = literal_path(call.args[0])
            if not url.startswith("/api/admin/"):
                continue
            # A mapping.get("/api/...") reads a key, not the HTTP API.
            receiver = ast.unparse(call.func.value)
            if receiver.split(".")[-1] not in {"client", "http", "ac", "api_client"}:
                continue
            tests.setdefault((method, shape(url)), path.relative_to(ROOT))
    return tests


def link(title, path):
    return f"[{title}](../{path.as_posix()})"


def render():
    rows = ROW.findall((ROOT / CATALOGUE).read_text())
    if not rows or len(set((method, path) for method, path, _, _ in rows)) != len(rows):
        raise ValueError("Missing or duplicate administrative operations in the API catalogue")
    web = {}
    for file in sorted((ROOT / WEB).rglob("*")):
        if file.suffix not in {".ts", ".tsx"}:
            continue
        for key in web_calls(file.read_text()):
            web.setdefault(key, file.relative_to(ROOT))
    android = set(native_calls((ROOT / ANDROID).read_text(), "Android"))
    ios = set(native_calls((ROOT / IOS).read_text(), "iOS"))
    cards = list(panel_cards(ast.parse((ROOT / PANELS).read_text())))
    card_routes = {key for _, actions in cards for key in actions}
    keys = {(method, shape(path)) for method, path, _, _ in rows}
    if card_routes - keys or android - keys or ios - keys:
        raise ValueError(f"Mobile routes absent from the API catalogue: {(card_routes | ios | android) - keys}")
    tests = api_tests()
    lines = [
        "# Соответствие функций Lucy Admin", "",
        f"Число административных операций — **{len(rows)}**. Метод HTTP и путь взяты из "
        "[каталога OpenAPI](API_ENDPOINTS.md). Для каждого интерфейса ссылка указывает на исходник вызова. "
        "Права проверяет сервер. В последнем столбце приведено условие доступа из каталога.", "",
        "Число в столбце «Статус» показывает, у скольких из трёх интерфейсов найден вызов. "
        "«—» означает, что прямой вызов с этим методом и шаблоном пути не сопоставлен. "
        "Часть веб-компонентов собирает запросы во время работы. Возможность открыть веб-панель "
        "с одноразовым билетом указана отдельной операцией.", "",
        "«Карточка» означает, что сервер присылает действие и его параметры. Кнопка доступна, когда "
        "пользователь видит эту карточку, данные удовлетворяют её условиям и роль допускает действие. "
        "Приёмку на устройствах, совпадение параметров и результат операций проверяют отдельно.", "",
        "В столбце «Тест» дана ссылка на тест с HTTP-запросом, вызовом соответствующего обработчика или объявленным сценарием Playwright. "
        "Пустая ячейка оставляет покрытие открытым для ручной сверки. Результат запуска тестов в эту матрицу не входит.", "",
        "## Операции API", "",
        "| Функция | Метод и путь API | Web | Android | iOS | Статус | Тест | Доступ и ограничения |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]
    for method, path, summary, access in rows:
        key = method, shape(path)
        web_col = link("Вызов", web[key]) if key in web else "—"
        mobile = []
        for direct, source in ((android, ANDROID), (ios, IOS)):
            if key in direct:
                mobile.append(link("Вызов", source))
            elif key in card_routes:
                mobile.append(link("Карточка", PANELS))
            else:
                mobile.append("—")
        count = sum(column != "—" for column in [web_col, *mobile])
        test = link("Тест", tests[key]) if key in tests else "—"
        lines.append(f"| {summary} | `{method} {path}` | {web_col} | {mobile[0]} | {mobile[1]} | {count}/3 | {test} | {access} |")
    lines += ["", "## Серверные карточки на Android и iOS", "",
              "Операционный центр получает данные через `GET /api/admin/mobile/panels`. "
              "Два клиента отрисовывают строки данных и отправляют выбранное действие. "
              "Карточки со сведениями доступны для просмотра; перечень действий зависит от данных магазина.", "",
              "| Карточка | Возможные действия через API |", "| --- | --- |"]
    for title, actions in cards:
        lines.append(f"| {title} | " + (", ".join(f"`{m} {p}`" for m, p in actions) or "Просмотр") + " |")
    lines += ["", "## Действия вне административного HTTP API", "",
              "| Функция | Web | Android | iOS | API | Статус | Тест | Ограничения |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |",
              "| Выбор сохранённого профиля магазина | — | " + link("Хранилище профилей", ANDROID.with_name("AdminProfiles.kt"))
              + " | " + link("Смена профиля", IOS) + " | Локальный выбор | 2/3 | — | Следующий сетевой запрос использует выбранный магазин. |",
              "| Разблокировка сохранённой сессии | — | " + link("BiometricPrompt", ANDROID)
              + " | " + link("deviceOwnerAuthentication", IOS) + " | Проверка ОС | 2/3 | — | Зависит от настроенных средств разблокировки устройства. |",
              "| Экспорт отображаемых данных в CSV | " + link("Сериализация", WEB / "csvExport.ts")
              + " | — | — | Обработка в браузере | 1/3 | " + link("Сценарий скачивания", Path("apps/lucy-admin/web/e2e/csv-export.spec.ts")) + " | Выгружаются отображаемые данные. |",
              "| Проверка обновления APK панели | — | " + link("Проверка манифеста", ANDROID.parent / "update/AppUpdate.kt")
              + " | — | Манифест мобильного выпуска | 1/3 | " + link("Проверка источника и версии", Path("apps/lucy-admin/android/app/src/androidTest/java/shop/remnawave/admin/AdminScreensTest.kt")) + " | Проверяется манифест APK администратора. |",
              "", "## Проверка интерфейсов", "",
              "Веб-разделы и их назначение перечислены в [каталоге модулей](ru/new/ADMIN_MODULES.md). "
              "Проверки изменяющих обработчиков и наличие снимков разделов сведены в [отчёте панели](ru/new/ADMIN_VERIFICATION.md).",
              "", "Экраны мобильного обзора, платежей, мониторинга и готовности на фиксированных данных проверяет "
              + link("тест интерфейса Android", Path("apps/lucy-admin/android/app/src/androidTest/java/shop/remnawave/admin/AdminScreensTest.kt")) + ". "
              "Сценарии подтверждения и отправки серверных действий доступны в " + link("Android", ANDROID)
              + " и " + link("iOS", IOS) + ". " + link("Проверка серверных карточек", Path("tests/test_payment_methods.py")) + ".",
              "", "Обновить документ после изменения API или интерфейса можно командой "
              "`python scripts/audit/admin_feature_parity.py`. Параметр `--check` сверяет сохранённый документ с исходниками.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    body = render()
    if args.check:
        if (ROOT / DOC).read_text() != body:
            raise SystemExit(f"Stale parity matrix: {DOC}")
    else:
        (ROOT / DOC).write_text(body)


if __name__ == "__main__":
    main()
