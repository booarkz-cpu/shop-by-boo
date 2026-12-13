# Аудит внешних репозиториев

Исследование проведено через GitHub API 2026-11-01. Для каждого репозитория зафиксированы язык,
актуальность, лицензия и **фактическая** возможность использования в проекте. Там, где репозиторий
недоступен или назван иначе, это указано прямо.

Лицензия проекта — **Corgi Lusi VPN Shop Source License 2.9** (`LicenseRef-CorgiLusi-Commercial-Use`),
не MIT и не AGPL. Это определяет, какой сторонний код можно переносить, а какой нельзя.

## Сводная таблица

| # | Репозиторий | Язык | ★ | Лицензия | Актуален | Доступ |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | `booarkz-cpu/remnawave-manager` | Shell | 2 | **MIT** | 2026-09-24 | 200 |
| 2 | `eGamesAPI/remnawave-reverse-proxy` | Shell | 1046 | **MIT** | 2026-10-16 | 200 |
| 3 | `Case211/remnawave-admin` | Python | 312 | NOASSERTION (в README — AGPL v3) | 2026-10-26 | 200 |
| 4 | `BEDOLAGA-DEV/remnawave-bedolaga-telegram-bot` | Python | 1184 | **Commons Clause** поверх MIT | 2026-10-28 | 200 |
| 5 | `BEDOLAGA-DEV/bedolaga-cabinet` | TypeScript | 313 | **AGPL-3.0** | 2026-10-29 | 200 |
| 6 | `STEP-CORP/StepBot` | Python | 29 | **MIT** | 2026-09-28 | 200 |
| 7 | `Mrvibecodic/remnawave-subscription-middleware` | PHP | — | **лицензии НЕТ** | 2026-10-28 | 200 |

### Расхождение с заданием

В задании указан `https://github.com/BEDOLAGA-DEV/bedolaga-telegram-bot` — **этот адрес отдаёт 404**.
Фактический репозиторий называется `BEDOLAGA-DEV/remnawave-bedolaga-telegram-bot`; проверены также
варианты `remna-shop` и `remnawave-shop` — оба 404. У пользователя всего три репозитория:
`remnawave-bedolaga-telegram-bot`, `bedolaga-cabinet`, `RemnaCore` (Go, 11 ★).

## 1. `booarkz-cpu/remnawave-manager`

**Назначение:** production-установщик Remnawave на Debian/Ubuntu — интерактивное меню с описанием
каждой функции, интерфейс на английском и русском.

**Стек:** shell. Версия 1.5.6.

**Лицензия:** MIT — позволяет использовать, копировать, изменять и распространять при сохранении
уведомления об авторстве. Загружаемые меню файлы остаются под условиями своих авторов
(`CREDITS.md`).

**Отношение к проекту:** тот же владелец (`booarkz-cpu`). Это установщик **панели Remnawave**, а не
магазина; магазин работает поверх уже установленной панели.

**Что можно взять:** ничего переносить не требуется — установка Remnawave не входит в задачу
магазина. Полезно как ссылка в инструкции «сначала поставьте панель».

**Риск:** нет.

## 2. `eGamesAPI/remnawave-reverse-proxy`

**Назначение:** скрипт установки nginx как reverse proxy для панели Remnawave. 1046 звёзд — самый
популярный из списка.

**Стек:** shell + nginx-конфигурации; есть `src/`, `docs/`, `install_remnawave.sh`.

**Лицензия:** MIT.

**Важно:** в README стоит явное предупреждение автора:

> THIS REPOSITORY IS AN EDUCATIONAL EXAMPLE … NOT FOR PRODUCTION AND NOT FOR PRODUCTION USE!
> USE AT YOUR OWN RISK!

То есть автор сам не позиционирует это как production-решение.

**Отношение к проекту:** магазин **не использует** его. У проекта собственный reverse proxy — Caddy
(`infrastructure/reverse-proxy/Caddyfile`, сервис `caddy` в compose), который сам выпускает TLS и маршрутизирует домены на
`admin`, `cabinet`, `miniapp`, `backend`, `support_pro`.

**Что можно взять:** идеи маршрутизации и подсказки по заголовкам — как справку, не как код.
Замена Caddy на nginx не оправдана: пришлось бы заново решать автоматический TLS, HTTP/3 и
маршрутизацию, которые Caddy даёт из коробки.

**Риск:** прямой перенос противоречит предупреждению автора и концепции проекта.

## 3. `Case211/remnawave-admin`

**Назначение:** «панель управления и Telegram-бот поверх вашей панели Remnawave» — пользователи,
ноды, анти-абьюз, почта, мониторинг.

**Стек:** Python, веб-панель, бот.

**Лицензия:** GitHub определяет как NOASSERTION, в README заявлена **AGPL v3**. Для целей переноса
надо считать AGPL: копирование кода в проект под собственной лицензией потребовало бы открыть весь
проект по AGPL. Это несовместимо с Corgi Lusi Source License 2.9.

**Важно:** в README прямо сказано, что проект **стал платным** — в репозитории осталась последняя
бесплатная версия 5.2.0, она больше не обновляется.

**Отношение к проекту:** это конкурирующий продукт с пересекающейся функциональностью (админка,
бот, анти-абьюз). Своего в проекте уже больше: 458 административных маршрутов, анти-абьюз
(`abuse_suspension.py`, `anti_sharing.py`), мониторинг, почтовый домен.

**Что можно взять:** ничего — только идеи и сравнение сценариев.

**Риск:** AGPL. Перенос кода недопустим.

## 4. `BEDOLAGA-DEV/remnawave-bedolaga-telegram-bot`

**Назначение:** Telegram-бот-магазин подписок под Remnawave. 1184 ★ — самый заметный проект в списке.

**Стек:** Python.

**Лицензия:** «Commons Clause» License Condition v1.0 поверх **MIT** (Licensor: Fr1ngg). Это уточнено
после фактического чтения `LICENSE` в клоне — GitHub показывает «Other», но файл содержит полный текст.

Commons Clause **отзывает право продажи**: нельзя предоставлять третьим лицам за плату продукт или услугу,
ценность которой целиком или в существенной части происходит от функциональности софта. Магазин —
коммерческий продукт, поэтому перенос кода запрещён. Это строже, чем «лицензия не определена».

**Отношение к проекту:** прямое пересечение — продажа подписок через Telegram. В проекте это уже
реализовано (`bot.py`, 860 строк, плюс `bot_api_rules.py`, `bot_banners.py`).

**Что можно взять:** ничего. Ни одна строка не переносилась.

**Риск:** неопределённая лицензия — перенос запрещён.

## 5. `BEDOLAGA-DEV/bedolaga-cabinet`

**Назначение:** веб-кабинет для того же бота.

**Стек:** TypeScript.

**Лицензия:** **AGPL-3.0** — явно указана GitHub. Любое распространение производной работы требует
открыть исходники под AGPL, включая сетевой доступ (пункт про network use).

**Отношение к проекту:** пересекается с `apps/user-cabinet/` (52 компонента) и Mini App.

**Что можно взять:** ничего.

**Риск:** AGPL несовместима с закрытым коммерческим распространением магазина.

## 6. `STEP-CORP/StepBot`

**Назначение:** «конструктор Telegram-ботов для продажи VPN на базе Remnawave» — бот собирается и
настраивается через веб-кабинет, без правки кода и перезапусков.

**Стек:** Python 3.12+, PostgreSQL 15+, React 18.

**Лицензия:** MIT.

**Отношение к проекту:** та же ниша. Ключевая идея — **конструктор**: меню и кнопки собираются в
кабинете. В проекте это уже есть в другой форме: `apps/lucy-admin/web/src/menu-tree.tsx`,
`services/backend/app/mobile_layout.py` (590 строк), `apps/lucy-admin/web/src/botBanners.tsx`, `app_config.py`.

**Что можно взять:** ничего переносить не требуется. MIT разрешает перенос, но дублировать уже
работающий конструктор смысла нет.

**Риск:** нет.

## Итог по интеграциям

| Репозиторий | Перенос кода | Причина |
| --- | --- | --- |
| remnawave-manager | не требуется | установщик панели, не магазина |
| remnawave-reverse-proxy | не требуется | у проекта свой Caddy; автор против production |
| remnawave-admin | **запрещён** | AGPL v3 |
| remnawave-bedolaga-telegram-bot | **запрещён** | лицензия не определена |
| bedolaga-cabinet | **запрещён** | AGPL-3.0 |
| remnawave-subscription-middleware | **запрещён** | файла лицензии нет → полное авторское право |
| StepBot | не требуется | функциональность уже реализована |

**Ни одна строка стороннего кода в проект не переносилась.** Все совпадающие функции — продажа
подписок, выдача конфигурации, админ-панель, конструктор меню, уведомления — реализованы в проекте
самостоятельно и покрыты тестами.

## Что проверено, а что нет

| Проверено | Как |
| --- | --- |
| доступность всех 6 адресов | GitHub API, HTTP-код 200/404 |
| язык, звёзды, дата последнего пуша | `GET /repos/{owner}/{repo}` |
| лицензия каждого | поле `license.spdx_id` + README |
| назначение | README каждого репозитория |
| отсутствие переноса кода | `THIRD_PARTY_NOTICES.md`, поиск по дереву |

| Не проверено | Почему |
| --- | --- |
| содержимое кода всех файлов | для решения «переносить нельзя/не нужно» достаточно лицензии и README; глубокое чтение AGPL-проекта не даёт права на перенос |
| сборка сторонних проектов | в этом не было задачи и нет смысла: код не переносится |
| лицензия `RemnaCore` (Go) | не входит в задание |

## Ссылки

Подробное исследование этих же проектов с клонированием, структурой, стеком и реестром
переиспользования — в [REFERENCE_REPOSITORIES.md](REFERENCE_REPOSITORIES.md) и
[CODE_REUSE_REGISTER.md](CODE_REUSE_REGISTER.md).

* Лицензия проекта: [../LICENSE](../LICENSE)
* Сторонние компоненты: [../THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)
* Архитектура и границы: [PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md)

## Повторная сверка инвентаризации · 13 декабря 2026 года

В чистой копии [`main b3839222`](https://github.com/booarkz-cpu/shop-by-boo/commit/b3839222c3ff1b6699141ef3da6d7d7f45b61f90) найдено 2 903 отслеживаемых файла и 171 ветка на GitHub. Проверены три README, карта файлов, карта архитектуры и матрицы проекта. Сверены 29 подзадач фазы инвентаризации и исходники, перечисленные в мастер-промпте. [Протокол фазы 1](https://github.com/booarkz-cpu/shop-by-boo/issues/576#issuecomment-7659511526) · [Текущая сверка](https://github.com/booarkz-cpu/shop-by-boo/issues/576#issuecomment-7662183808).

| Исходный адрес владельца | Результат |
| --- | --- |
| `booarkz-cpu/VPN-Shop-by-CorgiLusi` | GitHub возвращает `booarkz-cpu/shop-by-boo` с тем же ID `1384077622`. Это прежнее имя текущего репозитория. [Репозиторий](https://github.com/booarkz-cpu/shop-by-boo) |
| `booarkz-cpu/remnawave-manager` | Текущая ветка `main` указывает на `5b83423d`. Состав сверки с монорепозиторием приведён в карте миграции. [Исходный коммит](https://github.com/booarkz-cpu/remnawave-manager/commit/5b83423d5be35b67340a94c97eab0e627944777b) |
| `booarkz-cpu/lucy-vpn-android` | GitHub возвращает HTTP 404 при текущем доступе. Решение владельца № 16 фиксирует замену прежнего клиента собственным модулем `apps/vpn-client/android` и закрывает сверку прежнего кода. [Решения владельца](OWNER_DECISIONS.md) · [Карта миграции](MIGRATION_MAPPING.md) |

В исходных источниках и дополнительном middleware разрешились все шесть записанных ревизий.

| Референсный репозиторий | Проверенный снимок |
| --- | --- |
| `Case211/remnawave-admin` | [`72bf2249`](https://github.com/Case211/remnawave-admin/commit/72bf224987cf275ced01b478b2fabf7c2600debc) |
| `eGamesAPI/remnawave-reverse-proxy` | [`93e6631a`](https://github.com/eGamesAPI/remnawave-reverse-proxy/commit/93e6631aae5f7bff28eadfc45faab43150cc22c6) |
| `BEDOLAGA-DEV/remnawave-bedolaga-telegram-bot` | [`1a2d3102`](https://github.com/BEDOLAGA-DEV/remnawave-bedolaga-telegram-bot/commit/1a2d3102bbbf4d8a16c84978d6f5940e0c17e19e) |
| `BEDOLAGA-DEV/bedolaga-cabinet` | [`c9d3e41a`](https://github.com/BEDOLAGA-DEV/bedolaga-cabinet/commit/c9d3e41a91bcae947cdd66079b5bec8fbcf6d459) |
| `Mrvibecodic/remnawave-subscription-middleware` | [`9a8072e5`](https://github.com/Mrvibecodic/remnawave-subscription-middleware/commit/9a8072e5d0a86e7d9177b6c5fb7ea8df8a829764) |
| `STEP-CORP/StepBot` | [`7a1fe52a`](https://github.com/STEP-CORP/StepBot/commit/7a1fe52a2f6cb37aabadbf48f140f7447d483127) |

Решения о переносе и находки первой инвентаризации зафиксированы в [реестре переиспользования](CODE_REUSE_REGISTER.md), [карте файлов](PROJECT_FILE_MAP.md) и [архитектурных материалах](architecture/README.md).
