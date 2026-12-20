"""Regenerate the inventory of version-controlled interface captures and store artwork."""
import argparse
import hashlib
import re
import struct
import subprocess
import zlib
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TARGET = ROOT / "docs/SCREENSHOT_COVERAGE.md"
GROUPS = (
    ("Корги Люси Клиент · языки настроек", "docs/screenshots/client/settings-*.png", "apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt"),
    ("Корги Люси Клиент · плитка Android", "docs/screenshots/client/quick-tile-*.png", "apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/QuickTileInstrumentedTest.kt"),
    ("Lucy Admin Web · проверенные настройки", "docs/screenshots/admin/*.png", "apps/lucy-admin/web/e2e/preferences-help.spec.ts"),
    ("Lucy Admin Web · обращения клиентов", "docs/screenshots/support/*.png", "apps/lucy-admin/web/e2e/support-attachments.spec.ts"),
    ("Кабинет · проверенные пользовательские сценарии", "docs/screenshots/cabinet/*.png", "apps/lucy-admin/web/e2e/cabinet-design.spec.ts"),
    ("Мобильные VPN Shop и Lucy Admin · проверенные сценарии", "docs/screenshots/mobile/*.png", ".github/workflows/mobile-screenshots.yml"),
    ("Lucy Admin Web", "screenshots/admin_panel/**/*.png", "apps/lucy-admin/web/scripts/screenshots-catalog.mjs"),
    ("Кабинет", "screenshots/storefront_user/*.png", "apps/lucy-admin/web/scripts/screenshots-catalog.mjs"),
    ("VPN Shop Android", "screenshots/mobile/android-*.png", ".github/workflows/mobile-screenshots.yml"),
    ("VPN Shop iOS", "screenshots/mobile/ios-*.png", ".github/workflows/mobile-screenshots.yml"),
    ("Lucy Admin Android", "screenshots/mobile/android-admin-*.png", ".github/workflows/mobile-screenshots.yml"),
    ("Lucy Admin iOS", "screenshots/mobile/ios-admin-*.png", ".github/workflows/mobile-screenshots.yml"),
    ("Corgi Lucy Client Android", "screenshots/client/*.png", "apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt"),
    ("Telegram Mini App", "docs/img/miniapp-*.png", "scripts/screenshots/miniapp.mjs"),
    ("Превью чата бота", "docs/img/bot-*.png", "scripts/screenshots/bot_chat.py"),
    ("Карточки магазинов Android и iOS", "mobile/store/screenshots/**/*.png", "scripts/store/render.py"),
)


def png_dimensions(raw: bytes, name: str) -> tuple[int, int]:
    # Validate chunk boundaries and CRCs even when the PNG signature and final IEND survived a damaged upload.
    if len(raw) < 33 or raw[:16] != b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR":
        raise ValueError(f"Invalid PNG: {name}")
    width, height = struct.unpack_from(">II", raw, 16)
    if not width or not height:
        raise ValueError(f"Zero-sized PNG: {name}")
    data = memoryview(raw)
    offset = 8
    has_image_data = False
    while offset + 12 <= len(raw):
        size, kind = struct.unpack_from(">I4s", raw, offset)
        end = offset + 8 + size
        if end + 4 > len(raw) or zlib.crc32(data[offset + 4:end]) != struct.unpack_from(">I", raw, end)[0]:
            break
        if kind == b"IHDR" and offset != 8:
            break
        offset = end + 4
        if kind == b"IDAT" and size:
            has_image_data = True
        if kind == b"IEND":
            if size == 0 and offset == len(raw) and has_image_data:
                return width, height
            break
    raise ValueError(f"Invalid PNG: {name}")


def check_capture_metadata(readme: Path, captures: dict) -> None:
    """Compare the published evidence rows with the tracked PNG bytes and dimensions."""
    documented = set()
    for line in readme.read_text(encoding="utf-8").splitlines():
        if not line.lstrip().startswith("| ["):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        link = re.fullmatch(r"\[[^\]]+\]\(([^)]+)\)", cells[0])
        if len(cells) != 4 or link is None:
            raise ValueError(f"Invalid capture metadata row in {readme}")
        name = link.group(1)
        if name in documented or name not in captures:
            raise ValueError(f"Unexpected or duplicate capture metadata: {name}")
        documented.add(name)
        (width, height), digest = captures[name]
        dimensions = re.search(r"(\d+)\s*×\s*(\d+)\s*$", cells[1])
        if (dimensions is None or tuple(map(int, dimensions.groups())) != (width, height)
                or cells[3] != f"`{digest}`" or not cells[2]):
            raise ValueError(f"Mismatched capture metadata: {name}")
    missing = captures.keys() - documented
    if missing:
        raise ValueError("Missing capture metadata: " + ", ".join(sorted(missing)))


def render(root=ROOT):
    tracked = set(subprocess.check_output(["git", "ls-files", "-z", "--", "screenshots", "mobile/store/screenshots", "docs/img", "docs/screenshots"],
                                          cwd=root).decode().split("\0"))
    rows = []
    seen = defaultdict(list)
    paths = set()
    captures = {}
    for product, pattern, source in GROUPS:
        files = sorted(file for file in root.glob(pattern) if file.relative_to(root).as_posix() in tracked)
        if product.startswith("VPN Shop"):
            files = [file for file in files if "-admin-" not in file.name]
        if not files or not (root / source).is_file():
            raise ValueError(f"Missing evidence in {pattern} or {source}")
        sizes = Counter()
        for file in files:
            name = file.relative_to(root).as_posix()
            if name in paths:
                raise ValueError(f"Capture classified twice: {name}")
            paths.add(name)
            raw = file.read_bytes()
            size = png_dimensions(raw, name)
            digest = hashlib.sha256(raw).hexdigest()
            sizes[size] += 1
            seen[digest].append(name)
            if name.startswith("docs/screenshots/"):
                captures[name.removeprefix("docs/screenshots/")] = (size, digest)
        dimensions = ", ".join(f"{w}×{h} ({n})" for (w, h), n in sorted(sizes.items(), key=lambda x: (-x[1], x[0])))
        rows.append(f"| {product} | {len(files)} | {dimensions} | [{source}](../{source}) |")

    expected = {name for name in tracked if name.lower().endswith(".png") and
                name.startswith(("docs/screenshots/", "screenshots/", "mobile/store/screenshots/", "docs/img/miniapp-", "docs/img/bot-"))}
    missing = sorted(expected - paths)
    if missing:
        raise ValueError("Unclassified screenshot: " + ", ".join(missing))

    if captures or "docs/screenshots/README.md" in tracked:
        check_capture_metadata(root / "docs/screenshots/README.md", captures)

    lines = ["# Покрытие экранов изображениями", "",
             f"В проверяемых каталогах {len(paths)} PNG-файлов и {len(seen)} различных значений SHA-256. "
             "Таблица учитывает сохранённые изображения. Источник указывает сценарий их получения.", "",
             "| Интерфейс или материал | Файлов | Размеры в пикселях (количество) | Сценарий |",
             "| --- | ---: | --- | --- |", *rows, "", "## Одинаковые файлы", ""]
    duplicates = [sorted(group) for group in seen.values() if len(group) > 1]
    for group in sorted(duplicates):
        lines.append("- " + ", ".join(f"[{name}](../{name})" for name in group))
    if not duplicates:
        lines.append("Совпадений по SHA-256 нет.")
    lines.extend(["", "## Какие сценарии остаются открытыми", "",
        "| Поверхность | Что доступно для сверки | Что требует отдельной приёмки |",
        "| --- | --- | --- |",
        "| Витрина и кабинет | Сохранённые экраны кабинета в [галерее](../screenshots/README.md) | Отдельная витрина, выдача после платежа, ошибки и мобильная ширина для каждого маршрута |",
        "| Mini App и бот | Снимки Mini App и четыре иллюстрации диалога в таблице выше | Загрузка, ошибки, платёжные и диалоговые сценарии в работающем Telegram |",
        "| Lucy Admin | Веб-разделы и отдельные экраны Android и iOS | Выполнение действий, ошибки и доступность элементов по каждому сценарию на каждой платформе |",
        "| VPN-клиент | [Настройки на трёх языках и добавление плитки Android](screenshots/README.md#android-1106) | Остальные платформы и результат подключения для каждой проверяемой сборки |",
        "| Установщик, обслуживание нод и автовыбор | Разделы веб-панели входят в общую галерею | Отдельные кадры этапов установки, восстановления и резервного выбора ноды |", "",
        "Состав обязательных сценариев и их текущие статусы приведены в [реестре требований](REQUIREMENTS_MASTER_REGISTER.md). "
        "Для каждой новой съёмки фиксируйте приложение, модуль, маршрут, версию и коммит, дату, сценарий, "
        "ожидаемый и наблюдаемый результат, путь к кадру, статус и ссылку на запуск.",
        "", "## Границы проверки", "",
        "Браузерные сценарии и мобильные сборки используют демонстрационные данные. "
        "Превью Telegram-бота смоделированы по текстам и баннерам бота. Карточки магазинов оформлены из исходных снимков.",
        "Для подтверждения оплаты, соединения VPN или запуска на физическом устройстве нужны отдельные результаты тестов. "
        "Для привязки к новой версии сохраните ссылку на запуск, ревизию сборки и результат сценария.",
        "При пересчёте проверяются границы и контрольные суммы блоков PNG. Декодирование пикселей всех снимков "
        "и наличие изображений для пунктов меню Lucy Admin Web проверяет [test_screenshots.py](../tests/test_screenshots.py).",
        "", "Пересчёт выполняется командой `python3 scripts/audit/check_screenshots.py`. "
        "Для проверки сохранённой таблицы используйте `python3 scripts/audit/check_screenshots.py --check`.", ""])
    return "\n".join(lines)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    output = render()
    if args.check:
        if not TARGET.is_file() or TARGET.read_text(encoding="utf-8") != output:
            raise SystemExit("Screenshot inventory is stale")
    else:
        TARGET.write_text(output, encoding="utf-8")
