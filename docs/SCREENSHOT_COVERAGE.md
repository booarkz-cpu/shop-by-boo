# Покрытие экранов изображениями

В проверяемых каталогах 236 PNG-файлов и 235 различных значений SHA-256. Таблица учитывает сохранённые изображения. Источник указывает сценарий их получения.

| Интерфейс или материал | Файлов | Размеры в пикселях (количество) | Сценарий |
| --- | ---: | --- | --- |
| Корги Люси Клиент · языки настроек | 3 | 1080×2146 (3) | [apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt](../apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt) |
| Корги Люси Клиент · плитка Android | 2 | 1080×2400 (2) | [apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/QuickTileInstrumentedTest.kt](../apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/QuickTileInstrumentedTest.kt) |
| Lucy Admin Web · проверенные настройки | 12 | 362×585 (1), 362×628 (1), 362×1754 (1), 366×762 (1), 366×780 (1), 366×801 (1), 390×844 (1), 828×462 (1), 864×473 (1), 944×371 (1), 944×564 (1), 1280×720 (1) | [apps/lucy-admin/web/e2e/preferences-help.spec.ts](../apps/lucy-admin/web/e2e/preferences-help.spec.ts) |
| Lucy Admin Web · обращения клиентов | 2 | 362×1196 (1), 1280×720 (1) | [apps/lucy-admin/web/e2e/support-attachments.spec.ts](../apps/lucy-admin/web/e2e/support-attachments.spec.ts) |
| Кабинет · проверенные пользовательские сценарии | 9 | 1280×720 (2), 358×310 (1), 358×328 (1), 390×844 (1), 896×222 (1), 896×298 (1), 896×307 (1), 896×413 (1) | [apps/lucy-admin/web/e2e/cabinet-design.spec.ts](../apps/lucy-admin/web/e2e/cabinet-design.spec.ts) |
| Мобильные VPN Shop и Lucy Admin · проверенные сценарии | 4 | 1080×2400 (2), 1206×2622 (2) | [.github/workflows/mobile-screenshots.yml](../.github/workflows/mobile-screenshots.yml) |
| Lucy Admin Web | 114 | 1440×900 (100), 390×844 (7), 543×1158 (1), 1104×157 (1), 1104×341 (1), 1104×387 (1), 1104×430 (1), 1104×693 (1), 1104×766 (1) | [apps/lucy-admin/web/scripts/screenshots-catalog.mjs](../apps/lucy-admin/web/scripts/screenshots-catalog.mjs) |
| Кабинет | 23 | 1440×900 (23) | [apps/lucy-admin/web/scripts/screenshots-catalog.mjs](../apps/lucy-admin/web/scripts/screenshots-catalog.mjs) |
| VPN Shop Android | 11 | 1080×2400 (11) | [.github/workflows/mobile-screenshots.yml](../.github/workflows/mobile-screenshots.yml) |
| VPN Shop iOS | 10 | 1206×2622 (10) | [.github/workflows/mobile-screenshots.yml](../.github/workflows/mobile-screenshots.yml) |
| Lucy Admin Android | 6 | 1080×2400 (6) | [.github/workflows/mobile-screenshots.yml](../.github/workflows/mobile-screenshots.yml) |
| Lucy Admin iOS | 6 | 1206×2622 (6) | [.github/workflows/mobile-screenshots.yml](../.github/workflows/mobile-screenshots.yml) |
| Corgi Lucy Client Android | 10 | 1080×2209 (10) | [apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt](../apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt) |
| Telegram Mini App | 8 | 780×1688 (8) | [scripts/screenshots/miniapp.mjs](../scripts/screenshots/miniapp.mjs) |
| Превью чата бота | 4 | 780×1688 (4) | [scripts/screenshots/bot_chat.py](../scripts/screenshots/bot_chat.py) |
| Карточки магазинов Android и iOS | 12 | 1080×1920 (6), 1320×2868 (6) | [scripts/store/render.py](../scripts/store/render.py) |

## Одинаковые файлы

- [screenshots/client/home-v150.png](../screenshots/client/home-v150.png), [screenshots/client/home.png](../screenshots/client/home.png)

## Какие сценарии остаются открытыми

| Поверхность | Что доступно для сверки | Что требует отдельной приёмки |
| --- | --- | --- |
| Витрина и кабинет | Сохранённые экраны кабинета в [галерее](../screenshots/README.md) | Отдельная витрина, выдача после платежа, ошибки и мобильная ширина для каждого маршрута |
| Mini App и бот | Снимки Mini App и четыре иллюстрации диалога в таблице выше | Загрузка, ошибки, платёжные и диалоговые сценарии в работающем Telegram |
| Lucy Admin | Веб-разделы и отдельные экраны Android и iOS | Выполнение действий, ошибки и доступность элементов по каждому сценарию на каждой платформе |
| VPN-клиент | [Настройки на трёх языках и добавление плитки Android](screenshots/README.md#android-1106) | Остальные платформы и результат подключения для каждой проверяемой сборки |
| Установщик, обслуживание нод и автовыбор | Разделы веб-панели входят в общую галерею | Отдельные кадры этапов установки, восстановления и резервного выбора ноды |

Состав обязательных сценариев и их текущие статусы приведены в [реестре требований](REQUIREMENTS_MASTER_REGISTER.md). Для каждой новой съёмки фиксируйте приложение, модуль, маршрут, версию и коммит, дату, сценарий, ожидаемый и наблюдаемый результат, путь к кадру, статус и ссылку на запуск.

## Границы проверки

Браузерные сценарии и мобильные сборки используют демонстрационные данные. Превью Telegram-бота смоделированы по текстам и баннерам бота. Карточки магазинов оформлены из исходных снимков.
Для подтверждения оплаты, соединения VPN или запуска на физическом устройстве нужны отдельные результаты тестов. Для привязки к новой версии сохраните ссылку на запуск, ревизию сборки и результат сценария.
При пересчёте проверяются границы и контрольные суммы блоков PNG. Декодирование пикселей всех снимков и наличие изображений для пунктов меню Lucy Admin Web проверяет [test_screenshots.py](../tests/test_screenshots.py).

Пересчёт выполняется командой `python3 scripts/audit/check_screenshots.py`. Для проверки сохранённой таблицы используйте `python3 scripts/audit/check_screenshots.py --check`.
