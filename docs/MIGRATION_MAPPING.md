# Сверка старых репозиториев с shop-by-boo (REQ-MIG-0020…0022, 0027)

Решение владельца № 12 (2026-11-14): «сверить и перенести недостающее»; № 13: из чужих источников — только идеи, свой код.
Целевой репозиторий один — `booarkz-cpu/shop-by-boo` (REQ-MIG-0019). Исходные репозитории не удаляются и не меняются (REQ-MIG-0012).

## 1. Источники (REQ-MIG-0020)

| Источник | Состояние на 2026-11-14 | Итог |
|---|---|---|
| `booarkz-cpu/shop-by-boo` | целевой; ветка `main`, перед этой сверкой — `fbe430c` (v28.147.0) | — |
| `booarkz-cpu/VPN-Shop-by-CorgiLusi` | при подключении указывает на тот же репозиторий, что и shop-by-boo (тот же `HEAD fbe430c`) — это прежнее имя | переносить нечего |
| `booarkz-cpu/remnawave-manager` | публичный, MIT, © Корги Люси (автор — владелец); ветка `main`, `5b83423d5be35b67340a94c97eab0e627944777b` от 2026-09-24; версия скрипта `1.5.6`; тегов 0, других веток нет; 6466 строк `remnawave-manager.sh`, меню 1–33 в `docs/MENU.en.md` | сверено по пунктам ниже |
| `booarkz-cpu/lucy-vpn-android` | из среды разработки недоступен (клонирование и API отказали) | закрыт решением владельца № 16 (2026-11-14): не нужен — прежний клиент заменён своим `apps/vpn-client/android`; сам репозиторий не трогается |
| Чужие источники (REQ-MIG-0004…0008) | AGPL / Commons Clause / без лицензии | только идеи (решение № 13); учёт — `docs/REFERENCE_REPOSITORIES.md`, `docs/CODE_REUSE_REGISTER.md` |

## 2. remnawave-manager → shop-by-boo (REQ-MIG-0021, 0022, 0027)

Каноническая реализация — в магазине: установка и обслуживание идут из админки по SSH с планом, подтверждением,
журналом и откатом, а не из меню на сервере. Колонка «Статус»: **есть** — функция в магазине уже есть (своя реализация);
**перенесено** — добавлено этой сверкой; **не переносим** — сознательно, с причиной.

| № | Пункт меню (источник `docs/MENU.en.md`, `5b83423`) | Магазин: модуль | Тесты | Статус |
|---|---|---|---|---|
| 1–3 | Полная установка / только панель / только нода | `services/backend/app/rw_plan.py`, `rw_steps.py`, `rw_api.py` (`/installations/plan`, `approve`) | `tests/test_rw_*` | есть |
| 4 | Автопривязка протоколов (профиль, хосты, сквад) | `rw_plan.py`, `rw_protocol_switch.py`, `node_autoscale.py` | `tests/test_rw_protocol_switch.py` | есть |
| 5–6 | Статус, Doctor | `rw_api.py` действие `diagnose`, `ops_alerts.py`, `block_monitor.py` | `tests/test_ops_alerts.py` | есть |
| 7 | Repair (502) | `rw_api.py` действие `reinstall`/`restore_files`, `rw_domains.py` | `tests/test_rw_*` | есть |
| 8 | Журналы | `rw_api.py`, действие `logs` | `tests/test_rw_*` | есть |
| 9–11 | Запуск, остановка, перезапуск | `rw_api.py`, действия `start`, `stop`, `restart` | `tests/test_rw_*` | есть |
| 12–13 | Резервная копия (age) и восстановление | `rw_snapshots.py`, `rw_autoupdate.py` (`panel-copies`), `backups_api.py` (шифрование `BACKUP_PASSWORD`, ежечасно — решение № 15) | `tests/test_backup_retention_verified.py` | есть |
| 14 | Обновление образов Remnawave с копией и откатом | `rw_autoupdate.py` (выкл. по умолчанию), `masque_panel.py` | `tests/test_rw_autoupdate.py` | есть |
| 15 | Удаление | `rw_api.py`, действия `remove`, `remove_component` | `tests/test_rw_*` | есть |
| 16 | Ядро Xray | `rw_plan.py`, модуль `xray_core`, и `rw_releases.py` | `tests/test_rw_*` | есть |
| 17 | Дополнения (WARP, NetBird, xray-checker) | `rw_plan.py`, модули `warp`, `netbird`, `xray_checker` | `tests/test_rw_*` | есть |
| 18 | Скрытый вход в панель | `panel_gate.py` | `tests/test_panel_gate.py` | есть |
| 19 | Установка CLI на сервер | — | — | не переносим: управление идёт из админки |
| 20 | Конвертер подписок | `sub_proxy.py`, форматы под клиента по User-Agent | `tests/test_subscription_middleware.py` | есть как часть прокси подписок |
| 21 | Благодарности и помощь | `docs/REFERENCE_REPOSITORIES.md` и руководства | — | сохранена атрибуция кода, отдельное меню CLI не переносим |
| 22 | Выбор языка | Словари и выбор языка в продуктовом интерфейсе | `apps/user-cabinet/src/workspace.test.tsx` для локализованных сценариев кабинета | язык задаётся в приложениях, отдельное меню CLI не переносим |
| 23 | Адреса и вход в панель | `rw_api.py` (`/credentials`), `rw_netmods.py` | `tests/test_rw_*` | есть |
| 24 | Загрузка сторонних модулей, проверка и обновление исходного скрипта | Сторонние модули учтены в `docs/CODE_REUSE_REGISTER.md`. Проверка и обновление собственного дистрибутива учтены в пункте 26. | `tests/test_distribution_update.py` для собственного обновления | загрузку чужих скриптов не переносим по решению № 13, собственное обновление уже есть |
| 25 | Транспорты ноды (gRPC, xHTTP, Hysteria2) | `rw_protocol_switch.py`, `rw_plan.py` модуль `transports` | `tests/test_rw_protocol_switch.py` | есть |
| 26 | Проверка версии и обновление собственного приложения | `scripts/update.sh`, `scripts/github_release_fetch.py` (проверка `min_upgrade_from`) | `tests/test_distribution_update.py` | есть |
| 27 | Добавить ноду в работающую панель | `rw_api.py` (`/servers`, план «только нода»), `node_autoscale.py` | `tests/test_rw_*` | есть |
| 28 | Пользователи: срок, трафик, лимит устройств, ссылка | `remnawave.py` (`hwidDeviceLimit`, `trafficLimitBytes`), магазин и админка | `tests/test_remnawave_architecture.py` | есть |
| 29 | Управление нодой: перезапуск, вкл/выкл, смена адреса | `remnawave.py` (`/api/nodes/{uuid}/actions/disable`, `restart-all`), `rw_selfsteal.py` | `tests/test_remnawave_architecture.py` | есть |
| 30 | Оповещения в Telegram и копия вне сервера | `ops_alerts.py`, `telegram_backup.py`, `backups_api.py` (S3) | `tests/test_promo_generator_and_tg_backup.py` | есть (S3 вместо rclone) |
| 31 | Сертификаты: срок, продление | `ops_alerts.py` `certificate_check` (14/3 дня; Caddy продлевает сам) | `tests/test_ops_alerts.py` | есть |
| 32 | Firewall и SSH только с адреса владельца | `infrastructure/deployment/install-vps.sh` (`ADMIN_SSH_IP`), `scripts/open-ports.sh` (`SSH_ONLY_FROM`), `services/backend/app/rw_ports.py` | `tests/test_admin_ssh_ip.py`, `tests/test_rw_ports.py` | **перенесено** в v28.148.0 |
| 33 | Заглушка на домене подписки | `sub_proxy.py` `mask_page` | `tests/test_subscription_middleware.py` | есть |

Нумерация сверена 13 декабря 2026 года по закреплённому [исходному меню 1.5.6](https://github.com/booarkz-cpu/remnawave-manager/blob/5b83423d5be35b67340a94c97eab0e627944777b/docs/MENU.en.md). В таблице учтены пункты 1–33. Пункт 0 закрывает меню. Границы проверки соответствуют [срезу фазы 2](ru/new/FEATURE_COMPARISON_MATRIX.md#сверка-действующих-модулей--13-декабря-2026-года).

### Отличия, которые остаются (REQ-MIG-0022)

* Порог предупреждения о сертификате: в старом скрипте 21 день, в магазине 14 и 3 дня — Caddy продлевает за 30 дней,
  поэтому 14 дней уже означают сбой продления.
* Копия вне сервера: старый скрипт — rclone в 02:00, магазин — S3 и Telegram по расписанию (по умолчанию каждый час).
* `ADMIN_SSH_IP` применяется, только если текущая SSH-сессия идёт с этого адреса (или сессии нет): установщик не может
  отрезать оператору доступ. Иначе — предупреждение, SSH остаётся открытым.

## 3. Что дальше

* REQ-MIG-0023, 0028 — проверка «ничего не потеряно» после переноса папок по `docs/MONOREPO_LAYOUT.md` (решение № 14),
  по одному этапу на выпуск.
