# Лицензия проекта и сторонние компоненты

Авторский код магазина распространяется по **Corgi Lusi VPN Shop Source License 2.9** из [LICENSE](../LICENSE). Собственный коммерческий VPN-магазин разрешён без отдельного согласия. Условия распространения исходников, самостоятельного продукта и контейнерных образов остаются в пункте 3 лицензии. Этот проект не объявляется MIT/AGPL и не объявляется полностью перенесённым.

Лицензия проекта не заменяет лицензии зависимостей. При распространении собранных приложений/образов сохраните корневой LICENSE, уведомления об авторских правах и тексты лицензий реально включённых библиотек. При внутренней сборке используйте зафиксированные версии и включайте notices в доступный получателю раздел приложения/пакета. Публичная поставка конкретного бинарника требует сверки его фактического состава; эта таблица не сертификат всех транзитивных зависимостей.

## Где зафиксирован состав

| Контур | Источник состава |
| --- | --- |
| Backend и бот | `services/backend/requirements.txt`; тестовые зависимости отдельно в `services/backend/requirements-test.txt` |
| Кабинет / общий Mini App | `apps/user-cabinet/package-lock.json`; тестовые пакеты в devDependencies |
| Админка | `apps/lucy-admin/web/package-lock.json` |
| Отдельная оболочка Mini App | `apps/telegram-mini-app/package-lock.json` |
| Support Pro | `services/support-pro/requirements.txt`, `requirements-dev.txt` |
| Android | Gradle-конфигурация каждого приложения и разрешённый граф runtime-зависимостей сборки |
| iOS | Swift Package Manager / package resolution конкретного приложения |
| Docker | Закреплённые базовые образы, их пакеты ОС и зависимости приложения |
| Баннеры бота и Mini App | Шрифт Roboto Condensed (SIL OFL 1.1, `scripts/bot-banners/fonts/OFL-RobotoCondensed.txt`) в генераторе `scripts/bot-banners/render.py`; стикеры корги Люси — авторские иллюстрации проекта (`scripts/bot-banners/source/stickers/`) |

Поле `license` в lock-файле помогает составить список, но не заменяет полный LICENSE/COPYING установленного пакета. Проверяйте пакет из закреплённой версии, сохраняйте полный текст и copyright, а не только короткое имя лицензии. Установленные в тестовой среде версии не обязательно совпадают с production lock-файлом.

Для выпускного CycloneDX состава CI использует
[CycloneDX Gradle Plugin 3.6.1](https://plugins.gradle.org/plugin/org.cyclonedx.bom/3.6.1), Apache-2.0.
Это инструмент сборки: он разрешает прямые и транзитивные графы трёх Android-приложений и в APK/AAB не входит.
Версия закреплена в `scripts/ci/android-sbom.gradle`. Издатель проверяет полный JSON и отдельный файл SHA-256 перед публикацией.

## PostgreSQL 19.0

Контейнеры магазина, Support Pro и тестовых профилей используют официальный образ
`postgres:19.0-alpine@sha256:cac45fb483caee3668946088a1c0532db89d5285c28dbfeac889b4068296e06f`. PostgreSQL распространяется по разрешительной
[PostgreSQL License](https://www.postgresql.org/about/licence/). Образ PostgreSQL 18.7
`postgres:18.7-alpine@sha256:ff64c9e3bdf8e2120107d3559de8db314e8305f7e38c5105903c6295876738ff`
остаётся источником для переноса и отката; его том не удаляется.

## Support Pro: критические runtime-зависимости

Support Pro на Python 3.15 использует FastAPI 0.168.0, SQLAlchemy 2.1.10, aiogram 3.34.0,
Pydantic 2.14.4 и pydantic-core 2.50.5 (MIT). Требуемый FastAPI пакет
`opentelemetry-api==1.46.1` распространяется по Apache-2.0. Полный воспроизводимый состав
закреплён в `services/support-pro/requirements.txt`; тесты не позволяют Pydantic и его core
разойтись и удерживают минимальную версию aiogram с исправлениями безопасности 3.33.0.

## Проекты для функционального сравнения

Четыре указанных проекта исследованы как функциональные ориентиры. Их реализация не включена в новую переработку: новые возможности написаны внутри текущего ядра. Проверенные снимки и указанные авторами лицензии перечислены в [матрице покрытия](ru/WORKSPACE_COVERAGE.md). Рекламные ссылки и внешнее брендирование в пользовательский интерфейс не добавляются. Если в будущем добавляется код, изображение или другой материал извне, сначала зафиксируйте происхождение, точную редакцию лицензии и требуемые уведомления; не назначайте ему лицензию магазина автоматически.

## Порядок выпуска

1. Соберите релиз из проверенного тега, без серверных `.env` и ключей подписи.
2. Зафиксируйте dependency graph и тексты лицензий именно включённых пакетов.
3. Поместите LICENSE и notices рядом с архивом/образом или в разделе приложения, доступном получателю.
4. Проверьте права на собственные логотипы, домены и изображения; разрешение на код не передаёт чужие товарные знаки.
5. Для APK/IPA отдельно сохраните сведения о native/VPN библиотеках и подписи. В alpha.4 новые подписанные APK/IPA не опубликованы.

Запуск магазина и лицензия не подтверждают полноту переноса, работоспособность внешней кассы или готовность production. Эти проверки описаны отдельно в руководстве по выпуску.

## Alpha.7

Сервер WebAuthn использует `webauthn==3.0.1` (py_webauthn, BSD-3-Clause); браузерные тесты — `@playwright/test==1.63.0` (Apache-2.0). Сохраните их полные license/copyright notices при распространении зависимостей. Эти библиотеки не перелицензируются лицензией магазина. Нативный WebAuthn API браузера используется без копирования стороннего JS verifier. Новые модули интеграции и мониторинга написаны в этом репозитории.

## Веб-интерфейсы

shadcn-совместимые компоненты используют Radix Tooltip, DropdownMenu, Select и Slot, Tailwind CSS, `class-variance-authority`, `clsx` и `tailwind-merge` (MIT). Иконки `lucide-react` распространяются по лицензии ISC. Lucy Admin использует версию 1.94.0, кабинет и Telegram Mini App — 1.89.0. Браузерные тесты используют `@playwright/test` 1.66.1 (Apache-2.0), а компонентные тесты кабинета — `jsdom` 31.2.0 (MIT). Версии закреплены в lock-файлах Lucy Admin и кабинета; тексты лицензий новых прямых зависимостей сохранены в [apps/lucy-admin/web/THIRD_PARTY_LICENSES.txt](../apps/lucy-admin/web/THIRD_PARTY_LICENSES.txt). Это дополняет требования сохранения уведомлений всех реально включённых транзитивных зависимостей.

## Карта стран (с v28.42.0)

`apps/lucy-admin/web/src/worldMap.json` — контуры стран из Natural Earth 1:110m Admin 0 Countries (https://www.naturalearthdata.com, общественное достояние). Магазин хранит упрощённые пути SVG в равнопромежуточной проекции без Антарктиды. Пути получены скриптом `scripts/geo/natural-earth-to-svg.py`.

## Встроенный VPN-движок Android (с v28.32.0, приложение 3.1.0)

Сборки клиентского приложения Android с встроенным VPN включают `libv2ray.aar`. Библиотеку собирает `scripts/mobile/build-xray-aar.sh` из закреплённой ревизии исходников:

- [Xray-core](https://github.com/XTLS/Xray-core) — MPL-2.0;
- [AndroidLibXrayLite](https://github.com/2dust/AndroidLibXrayLite) — LGPL-3.0, обвязка gomobile, тег `v26.12.11`, ревизия `2588aa7d8eb8879a05ba98f263d13faf4facdaf1`;
- [golang.org/x/mobile](https://pkg.go.dev/golang.org/x/mobile) — BSD-3-Clause, toolchain `gomobile`/`gobind` закреплён на `v0.0.0-20261011034528-197770444867`.

Сборка проекта заменяет зависимость Gorilla WebSocket 1.5.3 из AndroidLibXrayLite на ревизию `d67f41855da42d7bccd9ef050c49f7e54e783b95` с исправлением GO-2026-6278. Модуль распространяется по BSD-2-Clause, Copyright © 2013 The Gorilla WebSocket Authors. Сборка проверяет контрольные суммы исходников модуля и его `go.mod`. SBOM фиксирует версию и лицензию, извлечённые по составу нативных библиотек. [Исправление Gorilla WebSocket](https://github.com/gorilla/websocket/commit/d67f41855da42d7bccd9ef050c49f7e54e783b95) · [Лицензия](https://github.com/gorilla/websocket/blob/d67f41855da42d7bccd9ef050c49f7e54e783b95/LICENSE)

Библиотека лежит в APK отдельным файлом (`libgojni.so`) и подключается к приложению без статической линковки, поэтому её можно заменить, как требует LGPL. При распространении APK приложите тексты MPL-2.0 и LGPL-3.0 и ссылку на исходники закреплённой ревизии. Код sing-box (GPL-3.0) в приложение не включается: GPL несовместима с коммерческой лицензией приложения. Сборка без `libv2ray.aar` подключается через Happ, v2rayNG или Hiddify и сторонних VPN-библиотек не содержит.

## Встроенный VPN-движок iOS (v28.34.0)

Сборки клиентского приложения iOS со встроенным VPN (расширение `CorgiTunnel`, включается `scripts/ios/enable-extensions.py`) связывают две библиотеки, собранные `scripts/ios/build-tunnel-frameworks.sh` из закреплённых ревизий:

- libXray `v26.11.9`, MIT, связывает Swift с Xray-core `v26.11.9`, MPL-2.0. Исходные ревизии — `5a0f7d8d1c28b34afb5727b04b26a10f6dbac7e3` и `676eaf66f8f05d4d558ee7a74b4736623d3feeb9`. [libXray](https://github.com/XTLS/libXray/commit/5a0f7d8d1c28b34afb5727b04b26a10f6dbac7e3) · [Xray-core](https://github.com/XTLS/Xray-core/commit/676eaf66f8f05d4d558ee7a74b4736623d3feeb9)
- hev-socks5-tunnel `2.20.0`, MIT, ревизия `75dbc1e9ace6c70d3d1b94df7c283efe1de7effc`. Включает hev-socks5-core, hev-task-system и libyaml под MIT и lwIP под BSD-3-Clause. Сборка записывает фактические ревизии подмодулей в `Frameworks/SOURCES.txt`. [Исходники и лицензия](https://github.com/heiher/hev-socks5-tunnel/tree/75dbc1e9ace6c70d3d1b94df7c283efe1de7effc)
- Обвязка gomobile и gobind использует `golang.org/x/mobile v0.0.0-20261011034528-197770444867`, BSD-3-Clause. [Исходники и лицензия](https://github.com/golang/mobile/tree/197770444867)

Файлы MPL-2.0 Xray-core остаются под MPL-2.0: при распространении приложения приложите текст MPL-2.0 и ссылку на исходники ревизии. Сборка без расширения передаёт подписку в Happ или v2RayTun и этих библиотек не содержит.


## Remnawave: идеи модулей и шаблон страницы подписки (с v28.69.0)

- [eGamesAPI/remnawave-reverse-proxy](https://github.com/eGamesAPI/remnawave-reverse-proxy) — MIT, Copyright (c) 2025 eGames. Использованы идеи модулей: расширения ноды, правила подписки, WARP, IPv6, NetBird, Xray Checker, DNS-записи (Cloudflare, Bunny, Gcore), управление панелью, защита панели cookie. Код написан заново в мастере установки магазина.
- [legiz-ru/Orion](https://github.com/legiz-ru/Orion) — MIT, Copyright (c) 2025 legiz-ru. Шаблон страницы подписки Remnawave (v28.77.0). Не входит в дистрибутив: мастер скачивает `index.html` закреплённого коммита `d232def6a6c11e37aeeb76ebfb1ee8eb5eb8b5bd`, сверяет SHA-256 и записывает на сервер страницы подписки только по выбору администратора.
- [tinyauthapp/tinyauth](https://github.com/tinyauthapp/tinyauth) — GPL-3.0. Портал входа перед страницами панели Remnawave (v28.86.0). Не входит в дистрибутив и не связывается с кодом магазина: мастер установки запускает отдельный контейнер `ghcr.io/tinyauthapp/tinyauth:v5.2.0`, закреплённый по SHA-256, только по выбору администратора («Доступ к панели → Вход через TinyAuth»). Идея — модуль `tinyauth.sh` из eGamesAPI/remnawave-reverse-proxy (MIT, Copyright (c) 2025 eGames); конфигурация Caddy (`forward_auth`) написана для магазина.
- [zxing/zxing](https://github.com/zxing/zxing) core 3.5.4 — Apache-2.0. Приложение «Корги Люси: клиент» использует `com.google.zxing:core:3.5.4` для рисования QR-кода подписки.
- Google code scanner (`play-services-code-scanner`) сканирует QR без разрешения камеры в приложении «Корги Люси: клиент». Gradle получает библиотеку из Google Maven. Классы клиентского API входят в собранный Android-пакет. Декларации и ссылки на условия приведены в [составе Android](SBOM_AND_LICENSES.md).

## Сводная таблица: что взято извне и на каких условиях (редакция лицензии 2.9, 2026-11-07)

`tests/test_license_notices.py` проверяет, что каждый проект, на который ссылается код магазина как на источник («after …», «MIT, (c) …»), есть в этой таблице, а `LICENSE` и `mobile/LICENSE` совпадают.

| Проект | Лицензия | Что взято | Как входит |
| --- | --- | --- | --- |
| [booarkz-cpu/remnawave-manager](https://github.com/booarkz-cpu/remnawave-manager) | MIT, © Корги Люси | Транспорты ноды, защита сервера, самовосстановление, сертификат Hysteria2, правила фаервола (v28.81–v28.84) | Код переписан шагами мастера установки (`services/backend/app/rw_steps.py`) |
| [eGamesAPI/remnawave-reverse-proxy](https://github.com/eGamesAPI/remnawave-reverse-proxy) | MIT, © 2025 eGames | Идеи модулей ноды, SelfSteal, защита панели, TinyAuth | Код написан заново |
| [legiz-ru/Orion](https://github.com/legiz-ru/Orion) | MIT, © 2025 legiz-ru | Шаблон страницы подписки | Скачивается мастером по выбору администратора, SHA-256 закреплён |
| [kutovoys/xray-checker](https://github.com/kutovoys/xray-checker) | MIT | Проверка серверов подписки | Отдельный контейнер, образ закреплён по digest |
| [9seconds/mtg](https://github.com/9seconds/mtg) | MIT | MTProto-прокси для Telegram на ноде (v28.94.0) | Отдельный контейнер, образ `nineseconds/mtg` v2.3.0 закреплён по digest |
| [Psiphon-Labs/psiphon-tunnel-core](https://github.com/Psiphon-Labs/psiphon-tunnel-core) | GPL-3.0 | Свой сервер Psiphon (psiphond) на ноде (v28.99.0) | Собирается на сервере владельца из закреплённого коммита в закреплённом образе Go; исходники и бинарник в репозитории магазина не хранятся |
| [runetfreedom/russia-v2ray-rules-dat](https://github.com/runetfreedom/russia-v2ray-rules-dat) | GPL-3.0 (данные) | Российские списки блокировок на нодах (v28.95.0) | Файлы скачиваются на сервер владельца из выпуска GitHub с проверкой SHA-256; в репозитории магазина их нет |
| [ViRb3/wgcf](https://github.com/ViRb3/wgcf) | MIT | Регистрация WARP на сервере | Бинарный файл выпуска скачивается на сервер, SHA-256 сверяется |
| [XTLS/Xray-core](https://github.com/XTLS/Xray-core) | MPL-2.0 | VPN-ядро приложений и нод | Библиотека в APK/IPA; на нодах — в образе Remnawave или выбранный выпуск |
| [XTLS/libXray](https://github.com/XTLS/libXray), [hev-socks5-tunnel](https://github.com/heiher/hev-socks5-tunnel) | MIT | VPN-расширение iOS | Связываются при сборке (см. выше) |
| [2dust/AndroidLibXrayLite](https://github.com/2dust/AndroidLibXrayLite) | LGPL-3.0 | Обвязка Xray для Android | Отдельная заменяемая библиотека (см. выше) |
| [remnawave/panel, node, subscription-page](https://github.com/remnawave) | AGPL-3.0 | Панель и ноды VPN | Не входят в дистрибутив: мастер запускает их официальные образы, закреплённые по digest, отдельными контейнерами на серверах владельца |
| [tinyauthapp/tinyauth](https://github.com/tinyauthapp/tinyauth) | GPL-3.0 | Вход перед панелью | Отдельный контейнер по выбору администратора |
| [runetfreedom/russia-v2ray-rules-dat](https://github.com/runetfreedom/russia-v2ray-rules-dat) | GPL-3.0 (данные) | geoip.dat / geosite.dat, в том числе список рекламы для «Блокировки рекламы» клиента | Не входят в приложение: скачиваются пользователем по кнопке |
| [pinterest/ktlint](https://github.com/pinterest/ktlint) | MIT | Проверка стиля кода клиента в CI | Только инструмент CI, в приложения не входит |
| remnawave-admin, bedolaga-cabinet | AGPL-3.0 | Только идеи интерфейса и функций | Кода нет |
| bedolaga-bot | Commons Clause | Только идеи функций | Кода нет |
