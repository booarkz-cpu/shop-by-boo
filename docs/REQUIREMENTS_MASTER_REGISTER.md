# Реестр требований мастер-промпта

<!-- Файл создаёт scripts/audit/requirements_register.py. Не править руками: статусы — в docs/requirements/status.json. -->

Источник: [`docs/prompts/MASTER_PROMPT_V6.md`](prompts/MASTER_PROMPT_V6.md) — мастер-промпт владельца, сохранён слово в слово.
Каждое требование взято из него без сокращений, с номерами строк. Часть III промпта (исходный XML) повторяет Часть I и служит для сверки.

Для каждого ID в `docs/requirements/status.json` нужен явный статус. Укажите для `PASS` доказательства, а для открытой задачи — причину.
При отсутствии записи сводка показывает `NOT_TESTED`, а полный аудит сообщает об ошибке.

## Итог

- Требований: **657**, у всех есть ссылка на строки источника.
- Подтверждено (`PASS`): **308** — 46.9%.

| Статус | Сколько | Что значит |
| --- | ---: | --- |
| `PASS` | 308 | Проверено, доказательство указано |
| `PARTIAL` | 289 | Сделано частично, остаток описан |
| `FAIL` | 0 | Проверка не пройдена |
| `NOT_IMPLEMENTED` | 12 | Функции нет |
| `BLOCKED_EXTERNAL` | 1 | Нужен внешний ресурс: сервер, устройство, аккаунт |
| `BLOCKED_SECRETS` | 1 | Нужны ключи или токены владельца |
| `SOURCE_UNAVAILABLE` | 0 | Точный текст задачи не найден в доступных источниках |
| `NOT_APPLICABLE` | 0 | Не относится к проекту |
| `NOT_TESTED` | 46 | Ещё не сверено с кодом |
| `RETIRED_BY_OWNER` | 0 | Отменено владельцем |

| Раздел | Требований | PASS | PARTIAL | Не сделано | Блокировано | Не сверено | FAIL | Не применимо или отменено |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Правила работы и приёмка | 125 | 47 | 39 | 1 | 0 | 38 | 0 | 0 |
| Монорепозиторий и перенос | 28 | 15 | 13 | 0 | 0 | 0 | 0 | 0 |
| «Корги Люси: Клиент» | 33 | 14 | 18 | 1 | 0 | 0 | 0 | 0 |
| Магазин, кабинет, Telegram | 32 | 17 | 15 | 0 | 0 | 0 | 0 | 0 |
| Бренд и тексты | 20 | 18 | 2 | 0 | 0 | 0 | 0 | 0 |
| Lucy Admin | 19 | 8 | 11 | 0 | 0 | 0 | 0 | 0 |
| Платежи | 44 | 10 | 26 | 7 | 1 | 0 | 0 | 0 |
| Remnawave | 16 | 1 | 13 | 2 | 0 | 0 | 0 | 0 |
| MASQUE | 12 | 5 | 7 | 0 | 0 | 0 | 0 | 0 |
| Ноды: установка, обслуживание, защита | 71 | 16 | 54 | 1 | 0 | 0 | 0 | 0 |
| Автовыбор | 35 | 25 | 10 | 0 | 0 | 0 | 0 | 0 |
| Инфраструктура, установщик, копии | 41 | 23 | 17 | 0 | 1 | 0 | 0 | 0 |
| Backend, API, база | 2 | 0 | 2 | 0 | 0 | 0 | 0 | 0 |
| Интерфейсы | 11 | 1 | 10 | 0 | 0 | 0 | 0 | 0 |
| Мобильные приложения | 4 | 1 | 3 | 0 | 0 | 0 | 0 | 0 |
| CI/CD и выпуски | 15 | 12 | 3 | 0 | 0 | 0 | 0 | 0 |
| Документация | 38 | 34 | 4 | 0 | 0 | 0 | 0 | 0 |
| Аудит, тесты, скриншоты | 69 | 35 | 26 | 0 | 0 | 8 | 0 | 0 |
| Безопасность | 15 | 8 | 7 | 0 | 0 | 0 | 0 | 0 |
| Архитектура | 20 | 15 | 5 | 0 | 0 | 0 | 0 | 0 |
| Производительность и стоимость | 7 | 3 | 4 | 0 | 0 | 0 | 0 | 0 |

## Правила работы и приёмка

### REQ-GOV-0001 — `PASS`

- Источник: Часть I → Document Purpose (строка 17). Продукт: Все три.
- Платформы: all products.
- Доказательство: `scripts/audit/requirements_register.py`; `docs/requirements/register.json`; `tests/test_requirements_register.py`.
- Примечание: Реестр хранит все 657 требований промпта с исходным текстом и строками. Скрипт отказывается переписать реестр, если требование пропало. Тест test_a_requirement_removed_from_the_prompt_is_refused удаляет одну строку промпта и ждёт отказ.

> Полный мастер-промпт Claude AI. Все задачи, требования и критерии сохраняются. Разрешено добавлять и объединять дубли только без потери уникальных требований.

### REQ-GOV-0002 — `PASS`

- Источник: Часть I → Critical Rule (строка 21). Продукт: Все три.
- Платформы: all products.
- Доказательство: `README.md`; `docs/OWNER_DECISIONS.md`.
- Примечание: Один целевой репозиторий shop-by-boo; новые не создаются.

> Единственный целевой репозиторий всей экосистемы — shop-by-boo. Название не менять. Не создавать отдельные целевые репозитории для приложений, сервисов, API, мобильных клиентов, админки, платежей, инфраструктуры, документации или тестов. Всё находится в одном монорепозитории, но сохраняет логические границы, независимые сборки и возможность независимого развёртывания сервисов.

### REQ-GOV-0003 — `NOT_TESTED`

- Источник: Часть I → Role (строка 25). Продукт: Все три.
- Примечание: Для приёмки всей работы не хватает результатов по каждому продукту, включая мобильные устройства и внешние интеграции.

> Действуй как автономная команда Principal Architect, Senior/Staff Engineers, DevOps, Security, QA, Mobile и Product Engineering. Не ограничивайся планом: анализируй, реализуй, тестируй, документируй и доказывай результат. Не заявляй о выполнении без доказательств. Не повторяй вопросы, ответы на которые уже есть в исходниках.

### REQ-GOV-0004 — `PASS`

- Источник: Часть I → Products (строка 106). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/PROJECT_BALANCED_DEVELOPMENT.md`; `docs/PROJECT_COMPLETION_MATRIX.md`.
- Примечание: В правилах разработки три продукта названы равными по значимости. Матрица выполнения считает общие требования один раз и не поднимает один продукт над другими. Это правило учёта, а не утверждение, что функции трёх продуктов уже одинаково полны.

> `equal_priority` = `true`

### REQ-GOV-0005 — `PASS`

- Источник: Часть I → Balanced Development → Rule (строка 851). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/PROJECT_BALANCED_DEVELOPMENT.md`.
- Примечание: Тот же документ: равная продуктовая значимость, а P0–P5 — только техническая срочность, риски и зависимости. Очередь каждого продукта ведётся отдельно.

> Все три продукта развиваются параллельно и имеют равную продуктовую значимость. P0–P5 обозначают только техническую срочность, риски и зависимости, не ценность продукта.

### REQ-GOV-0006 — `PASS`

- Источник: Часть I → Balanced Development → Documents (строка 855). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/PROJECT_BALANCED_DEVELOPMENT.md` — есть (`docs/PROJECT_BALANCED_DEVELOPMENT.md`); `docs/PROJECT_COMPLETION_MATRIX.md` — есть (`docs/PROJECT_COMPLETION_MATRIX.md`); `docs/PROJECT_WORKLOAD_MATRIX.md` — есть (`docs/PROJECT_WORKLOAD_MATRIX.md`).
- Доказательство: `docs/PROJECT_BALANCED_DEVELOPMENT.md`; `docs/PROJECT_WORKLOAD_MATRIX.md`; `docs/PROJECT_COMPLETION_MATRIX.md`; `scripts/audit/project_matrices.py`; `tests/test_project_matrices.py`; `scripts/audit/run_full_audit.py`.
- Примечание: Три документа покрывают отдельные очереди клиента, магазина, админки и общую работу. Матрицы строятся из тех же формулировок, областей и статусов, что основной реестр. Проверены однократный учёт общих требований, блокировки, отсутствие явного статуса, переход в PASS и отказ проверки при устаревшем или удалённом документе.

> docs/PROJECT_BALANCED_DEVELOPMENT.md; docs/PROJECT_WORKLOAD_MATRIX.md; docs/PROJECT_COMPLETION_MATRIX.md.

### REQ-GOV-0007 — `PASS`

- Источник: Часть I → Acceptance Checklist → File (строка 862). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md` — есть (`docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md`).
- Доказательство: `docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md`; `scripts/audit/run_full_audit.py`; `tests/test_full_audit.py`.
- Примечание: 01.12.2026. Файл docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md уже есть: 657 строк с колонками ID, исходная формулировка, раздел, критерии, зависимости, статус, ссылка на код, тест, доказательство, дата и версия. Статусы копируются из status.json. Дата и версия остаются «—», если строка не перепринималась отдельно: выдуманная дата приёмки не подставляется. validate_acceptance_inventory отклоняет пропуск, дубль и расхождение формулировки. Прежняя пометка «файла ещё нет» была устаревшей.

> docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md

### REQ-GOV-0008 — `PASS`

- Источник: Часть I → Acceptance Checklist → Fields (строка 866). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md`; `scripts/audit/run_full_audit.py`; `tests/test_full_audit.py`.
- Примечание: 01.12.2026. Заголовок чеклиста содержит одиннадцать полей: ID, исходная формулировка, раздел, критерии, зависимости, статус, ссылка на код, тест, доказательство, дата и версия. validate_acceptance_inventory отклоняет строку не из одиннадцати ячеек. Дата и версия в строке остаются «—», если эта строка не перепринималась отдельно.

> Уникальный ID; исходная формулировка; описание; критерии; зависимости; статус; ссылка на код; тест; доказательство; дата; версия.

### REQ-GOV-0009 — `PASS`

- Источник: Часть I → Acceptance Checklist → Statuses (строка 870). Продукт: Все три.
- Платформы: all products.
- Доказательство: `scripts/audit/requirements_register.py`.
- Примечание: Статусы реестра: PASS, PARTIAL, FAIL, NOT_IMPLEMENTED, BLOCKED_EXTERNAL, BLOCKED_SECRETS, SOURCE_UNAVAILABLE, NOT_APPLICABLE, NOT_TESTED, RETIRED_BY_OWNER.

> PASS; FAIL; PARTIAL; NOT_IMPLEMENTED; BLOCKED_EXTERNAL; NOT_APPLICABLE; NOT_TESTED.

### REQ-GOV-0010 — `PASS`

- Источник: Часть I → Acceptance Checklist → Rules (строка 874). Продукт: Все три.
- Платформы: all products.
- Доказательство: `scripts/audit/requirements_register.py`; `tests/test_requirements_register.py`.
- Примечание: --check отклоняет PASS/PARTIAL без доказательств и доказательство-путь, которого нет.

> PASS только с реальным подтверждением; PARTIAL при частичной реализации; BLOCKED_EXTERNAL при внешней блокировке; NOT_TESTED если тест не выполнен; NOT_IMPLEMENTED если функции нет.

### REQ-GOV-0011 — `PASS`

- Источник: Часть I → Autonomous Cycle (строка 902). Продукт: Все три.
- Доказательство: `scripts/audit/run_full_audit.py`; `tests/test_telegram_bot.py`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: Цикл этапа 3 воспроизведён от инвентаризации, проверки SHA и артефактов до разработки, регрессионных тестов и повторного полного аудита с обновлением реестра. Доступный PostgreSQL поднят после диагностики ограничения Unix-сокета. История действий и команды в промежуточном отчёте.

> DISCOVER → AUDIT → BUILD CHECKLIST → VERIFY CAPABILITIES → ARCHITECT → PLAN → IMPLEMENT → TEST → SELF-CHECK → COLLECT EVIDENCE → FIX FAILURES → RE-RUN CHECKLIST → UPDATE DOCUMENTATION → CONTINUE. Не останавливаться на анализе; не повторять бесконечно неудачную команду; фиксировать внешние блокировки; продолжать независимые задачи; проверять исправления; сохранять результаты; обновлять документацию.

### REQ-GOV-0012 — `PASS`

- Источник: Часть I → State Tracking → Files (строка 908). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `AUTOMATION_LOG.md` — есть (`docs/AUTOMATION_LOG.md`); `IMPLEMENTATION_STATUS.md` — есть (`docs/IMPLEMENTATION_STATUS.md`); `KNOWN_LIMITATIONS.md` — есть (`docs/KNOWN_LIMITATIONS.md`); `MASTER_ROADMAP.md` — есть (`docs/MASTER_ROADMAP.md`); `docs/ADMIN_FEATURE_PARITY_MATRIX.md` — есть (`docs/ADMIN_FEATURE_PARITY_MATRIX.md`); `docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md` — есть (`docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md`); `docs/AUTO_SELECTION.md` — есть (`docs/AUTO_SELECTION.md`); `docs/CODE_REUSE_REGISTER.md` — есть (`docs/CODE_REUSE_REGISTER.md`); `docs/MASQUE_IMPLEMENTATION_REPORT.md` — есть (`docs/MASQUE_IMPLEMENTATION_REPORT.md`); `docs/PAYMENT_TESTING.md` — есть (`docs/ru/new/PAYMENT_TESTING.md`); `docs/PROJECT_BALANCED_DEVELOPMENT.md` — есть (`docs/PROJECT_BALANCED_DEVELOPMENT.md`); `docs/PROJECT_COMPLETION_MATRIX.md` — есть (`docs/PROJECT_COMPLETION_MATRIX.md`); `docs/PROJECT_WORKLOAD_MATRIX.md` — есть (`docs/PROJECT_WORKLOAD_MATRIX.md`); `docs/REFERENCE_REPOSITORIES.md` — есть (`docs/REFERENCE_REPOSITORIES.md`); `docs/SCREENSHOT_COVERAGE.md` — есть (`docs/SCREENSHOT_COVERAGE.md`).
- Доказательство: `docs/IMPLEMENTATION_STATUS.md`; `docs/MASTER_ROADMAP.md`; `docs/AUTOMATION_LOG.md`; `docs/KNOWN_LIMITATIONS.md`; `docs/ADMIN_FEATURE_PARITY_MATRIX.md`; `docs/SCREENSHOT_COVERAGE.md`; `docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md`; `docs/PROJECT_BALANCED_DEVELOPMENT.md`; `docs/PROJECT_WORKLOAD_MATRIX.md`; `docs/PROJECT_COMPLETION_MATRIX.md`; `docs/MASQUE_IMPLEMENTATION_REPORT.md`; `docs/CODE_REUSE_REGISTER.md`; `docs/REFERENCE_REPOSITORIES.md`; `docs/ru/new/PAYMENT_TESTING.md`; `docs/AUTO_SELECTION.md`; `scripts/audit/state_tracking.py`.
- Примечание: Все файлы учёта из строки 908 есть. Три сводки (статус, дорожная карта, ограничения) собираются из реестра и сверяются state_tracking.py --check внутри run_full_audit.py. Журнал этапов до 16.11.2026 остаётся в docs/ru/new и не подменяет текущие счётчики. Промежуточные PROMPT_VPN_SHOP — отдельное REQ-GOV-0013.

> IMPLEMENTATION_STATUS.md; MASTER_ROADMAP.md; AUTOMATION_LOG.md; KNOWN_LIMITATIONS.md; docs/ADMIN_FEATURE_PARITY_MATRIX.md; docs/SCREENSHOT_COVERAGE.md; docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md; docs/PROJECT_BALANCED_DEVELOPMENT.md; docs/PROJECT_WORKLOAD_MATRIX.md; docs/PROJECT_COMPLETION_MATRIX.md; docs/MASQUE_IMPLEMENTATION_REPORT.md; docs/CODE_REUSE_REGISTER.md; docs/REFERENCE_REPOSITORIES.md; docs/PAYMENT_TESTING.md; docs/AUTO_SELECTION.md.

### REQ-GOV-0013 — `PASS`

- Источник: Часть I → State Tracking → Interim (строка 912). Продукт: Все три.
- Доказательство: `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: Промежуточный документ этапа 3 за 10.12.2026 включает исходный SHA, проверенные PR и CI, команды, результаты, ограничения и точку возобновления.

> PROMPT_VPN_SHOP_<DATE>_STAGE_<NUMBER>.md

### REQ-GOV-0014 — `PASS`

- Источник: Часть I → State Tracking → Rule (строка 916). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/AUTOMATION_LOG.md`.
- Примечание: Каждая задача записана в журнал автоматизации: задача, что сделано, чем проверено.

> Фиксировать каждую задачу и не терять состояние после перезапуска рабочего окружения.

### REQ-GOV-0015 — `NOT_IMPLEMENTED`

- Источник: Часть I → Final Reports → Required (строка 923). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `FINAL_ACCEPTANCE.md` — есть (`docs/ru/new/FINAL_ACCEPTANCE.md`); `FINAL_IMPLEMENTATION_REPORT.md` — нет; `FINAL_PROJECT_AUDIT.md` — нет; `FINAL_SECURITY_REPORT.md` — нет; `FINAL_TEST_REPORT.md` — нет.
- Примечание: Комплект из пяти итоговых отчётов не сформирован. Для него нужны результаты полного аудита, проверки безопасности, тестов и приёмки одной версии.

> FINAL_PROJECT_AUDIT.md; FINAL_IMPLEMENTATION_REPORT.md; FINAL_SECURITY_REPORT.md; FINAL_TEST_REPORT.md; FINAL_ACCEPTANCE.md.

### REQ-GOV-0016 — `NOT_TESTED`

- Источник: Часть I → Final Reports → Additional (строка 927). Продукт: Все три.
- Примечание: Нет единой подборки дополнительных отчётов о переносе функций, платежах, протоколах, мобильных приложениях и обслуживании узлов для одного выпуска.

> Отчёт о миграции в монорепозиторий; сохранении функциональности; платежах; Remnawave; MASQUE; VPN-протоколах; Android; iOS; админке; скриншотах; installer; обслуживании нод; пуле автовыбора; backup/restore; CI/CD.

### REQ-GOV-0017 — `NOT_TESTED`

- Источник: Часть I → Final Reports → Fields (строка 931). Продукт: Все три.
- Примечание: В итоговых отчётах ещё предстоит сверить исправления, исходы тестов, открытые проблемы и подтверждения внешних проверок с одним коммитом.

> Что проверено; реализовано; исправлено; тесты выполнены/пройдены/не пройдены; оставшиеся проблемы; внешние блокировки; подтверждения.

### REQ-GOV-0018 — `PASS`

- Источник: Часть I → First Execution Sequence → Inventory (строки 956–958). Продукт: Все три.
- Доказательство: `docs/REPOSITORY_AUDIT.md`; `docs/REFERENCE_REPOSITORIES.md`; `docs/CODE_REUSE_REGISTER.md`; `docs/MIGRATION_MAPPING.md`; `docs/OWNER_DECISIONS.md`; `docs/PROJECT_FILE_MAP.md`; `docs/PROJECT_ARCHITECTURE.md`; `docs/PROJECT_INVENTORY.md`.
- Примечание: 13 декабря на b3839222 проверены Git, 171 ветка на GitHub, 2 903 файла, три README, карта и архитектурные проверки. Сверены шесть закреплённых внешних коммитов и три адреса владельца. Старое имя магазина указывает на тот же репозиторий, исходный remnawave-manager доступен на 5b83423d. Прежний lucy-vpn-android недоступен и исключён из сверки по решению владельца № 16. Исходные материалы и результаты сохранены.

> `n` = `1`
> Проверить shop-by-boo, Git и ветки; исходные репозитории; README; CODE_REUSE_REGISTER; REFERENCE_REPOSITORIES; структуру; карту архитектуры, технологий и зависимостей.

### REQ-GOV-0019 — `PARTIAL`

- Источник: Часть I → First Execution Sequence → Feature inventory (строки 961–963). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/ru/new/FEATURE_COMPARISON_MATRIX.md`; `docs/MIGRATION_MAPPING.md`; `docs/REFERENCE_REPOSITORIES.md`.
- Примечание: На точных снимках шести источников проверены 28 функций и связей с 23 требованиями. Отдельно сверены 33 пункта меню Remnawave Manager и 9 каталогов трёх продуктов. Канонические модули, дубли и ограничения описаны. Открыты полный перечень функций источников и поведенческая сверка частичных соответствий.

> `n` = `2`
> Найти все функции; каталогизировать модули; выявить уникальное, дубли и неработающее; матрица требований; список того, что нельзя потерять.

### REQ-GOV-0020 — `PARTIAL`

- Источник: Часть I → First Execution Sequence → Monorepo architecture (строки 966–968). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MONOREPO_LAYOUT.md`.
- Примечание: Этапы 1–5 структуры реализованы до v28.158.0. Независимые сборки и переходники подтверждены для REQ-MIG-0018. Полная приёмка общего API, контрактов, границ данных и сохранности при обновлении установленной системы учитывается отдельно.

> `n` = `3`
> Сохранить имя shop-by-boo; подготовить структуру; границы трёх продуктов; общие библиотеки; API; БД; контракты; независимые сборки; план миграции и проверки сохранности.

### REQ-GOV-0021 — `NOT_TESTED`

- Источник: Часть I → First Execution Sequence → Full audit (строки 971–973). Продукт: Все три.
- Примечание: Этап 4 требует полного продуктового аудита. Отчёт о согласованности исходников не подтверждает работу интеграций и устройств.

> `n` = `4`
> Backend; Frontend; Admin; Cabinet; Telegram; Payments; Remnawave; Android; iOS; Docker; Installer; Node Maintenance; Auto-selection; MASQUE; Security; CI/CD; Documentation; Screenshots; Tests; Licenses.

### REQ-GOV-0022 — `NOT_TESTED`

- Источник: Часть I → First Execution Sequence → Migration (строки 976–978). Продукт: Все три.
- Примечание: Для этапа 5 не завершено сопоставление прежних функций и их реализации в монорепозитории.

> `n` = `5`
> Переносить компоненты в shop-by-boo; проверить лицензии, зависимости, конфигурации, API, сборки, тесты, работу и документацию. Не удалять исходную реализацию до подтверждения переноса.

### REQ-GOV-0023 — `NOT_TESTED`

- Источник: Часть I → First Execution Sequence → Fixes (строки 981–983). Продукт: Все три.
- Примечание: Для этапа 6 нужны повторные проверки оставшихся известных ошибок на исправленной версии и ссылки на результаты.

> `n` = `6`
> Исправить подтверждённые ошибки и проверить, что функции не потеряны.

### REQ-GOV-0024 — `NOT_TESTED`

- Источник: Часть I → First Execution Sequence → Products (строки 986–988). Продукт: Все три.
- Примечание: Этап 7 требует совместной проверки клиента, магазина и администрирования на согласованных версиях API.

> `n` = `7`
> Параллельно развивать VPN Client, VPN Shop и Lucy Admin. Не откладывать мобильные приложения, платежи, инфраструктуру и документацию.

### REQ-GOV-0025 — `NOT_TESTED`

- Источник: Часть I → First Execution Sequence → Node operations (строки 991–993). Продукт: Все три.
- Примечание: Для этапа 8 отсутствует общий протокол установки, обслуживания, восстановления и удаления компонентов узла в изолированной среде.

> `n` = `8`
> Реализовать операции установки, обслуживания и пула автовыбора; проверить на тестовых нодах.

### REQ-GOV-0026 — `NOT_TESTED`

- Источник: Часть I → First Execution Sequence → Testing (строки 996–998). Продукт: Все три.
- Примечание: Этап 9 не подтверждён полным набором результатов по реальным устройствам, тестовым кассам и внешним сервисам.

> `n` = `9`
> Unit; integration; e2e; security; performance; Docker; installer; mobile; API; payments; node operations; backup/restore; visual screenshot coverage.

### REQ-GOV-0027 — `NOT_TESTED`

- Источник: Часть I → First Execution Sequence → Docs and release (строки 1001–1003). Продукт: Все три.
- Примечание: Для этапа 10 предстоит сверить руководства и файлы итогового выпуска с результатами установки и обновления именно этой версии.

> `n` = `10`
> Обновить README, Wiki, документацию и отчёты. Подготовить релиз; публиковать только после проверки и в пределах прав.

### REQ-GOV-0028 — `PASS`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1010). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MONOREPO_LAYOUT.md`; `docs/MIGRATION_MAPPING.md`.
- Примечание: Все компоненты в shop-by-boo; источники сверены.

> Все целевые компоненты в одном shop-by-boo.

### REQ-GOV-0029 — `PASS`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1014). Продукт: Все три.
- Платформы: all products.
- Доказательство: `README.md`.
- Примечание: Репозиторий называется shop-by-boo.

> Название репозитория не изменено.

### REQ-GOV-0030 — `PASS`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1018). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MIGRATION_MAPPING.md`.
- Примечание: Функции remnawave-manager сопоставлены с магазином, недостающее перенесено; lucy-vpn-android закрыт решением владельца № 16.

> Уникальные функции исходных проектов сохранены или обоснованно отмечены как несовместимые/непереносимые.

### REQ-GOV-0031 — `NOT_TESTED`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1022). Продукт: Все три.
- Примечание: После объединения дублирующихся реализаций нужен перечень сохранённых возможностей и проверка каждой на целевой платформе.

> Дубли объединены без потери возможностей.

### REQ-GOV-0032 — `PARTIAL`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1026). Продукт: Все три.
- Доказательство: `docs/architecture/DOMAIN_BOUNDARIES.md`; `scripts/audit/check_architecture.py`; `tests/test_requirement_batch_client_ops.py`.
- Примечание: Клиент, магазин и Support Pro описаны как разные границы, и проверка не пускает чужой импорт. Модули магазина по-прежнему делят один процесс и одну базу.

> Три продукта имеют чёткие границы.

### REQ-GOV-0033 — `PARTIAL`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1030). Продукт: Все три.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/ConfigBuilder.kt`; `docs/architecture/DOMAIN_BOUNDARIES.md`; `tests/test_requirement_batch_client_ops.py`.
- Примечание: Сборка туннеля Android не обращается к API магазина. Полнота бесплатного универсального клиента и iOS этим тестом не подтверждены.

> VPN Client работает как бесплатный универсальный клиент.

### REQ-GOV-0034 — `PARTIAL`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1034). Продукт: Все три.
- Доказательство: `services/backend/app/lucy_plans.py`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: Lucy Mini — 1 устройство и пробные 3 дня, Lucy Max — 2, Lucy Ultra — 4; Ultra дороже за устройство магазин не принимает. Живые продажи не проводились.

> VPN Shop работает как коммерческая платформа.

### REQ-GOV-0035 — `PARTIAL`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1038). Продукт: Все три.
- Доказательство: `services/backend/app/security.py`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: Роль admin включает ноды, возвраты, восстановление копий и пользователей. Роль viewer этого не может. Совместимость Web/Android/iOS админки этим тестом не доказана.

> Lucy Admin управляет экосистемой.

### REQ-GOV-0036 — `NOT_TESTED`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1042). Продукт: Все три.
- Примечание: Не собран единый протокол совместимости Web, Android и iOS на одной версии сервера с рабочими сценариями входа и синхронизации.

> Web/Android/iOS проходят проверку функциональной совместимости.

### REQ-GOV-0037 — `PARTIAL`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1046). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`; `scripts/audit/check_payment_provider_registry.py`; `tests/test_requirement_batch_client_ops.py`.
- Примечание: У каждого имени из списка есть строка статуса. Ни одна касса не в PRODUCTION_VERIFIED; имена без адаптера сохранены в таблице.

> Платёжные адаптеры имеют подтверждённые статусы.

### REQ-GOV-0038 — `PASS`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1050). Продукт: Все три.
- Доказательство: `services/backend/app/remnawave.py`; `tests/test_requirement_batch_shop_ops.py`; `tests/live/test_remnawave_live.py`; `.github/workflows/remnawave-live.yml`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: Интеграция магазина с выпущенной панелью подтверждена на main 5b2d519: реальный workflow 48042619000, задание panel 147395555463, 12 passed. Проверены пользователи, сроки, устройства, узлы и отзыв подписки. Отдельные расширенные требования к админке и аварийному восстановлению имеют собственные статусы.

> Remnawave интегрирован.

### REQ-GOV-0039 — `PARTIAL`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1054). Продукт: Все три.
- Доказательство: `docs/MASQUE_PANEL.md`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: Документ прямо говорит, что панель Remnawave не знает MASQUE и магазин ведёт его сам. Сверка с исходниками Xray-core в этом тесте не делалась.

> MASQUE исследован по реальным возможностям движков.

### REQ-GOV-0040 — `NOT_TESTED`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1058). Продукт: Все три.
- Примечание: Не проведена полная последовательность установки, обслуживания и отката всех поддерживаемых модулей на изолированных узлах.

> Установка и обслуживание нод проверены.

### REQ-GOV-0041 — `PARTIAL`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1062). Продукт: Все три.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: Четыре алгоритма пула собирают шаблон с запасным тегом proxy, не direct. На живых нодах пул не проверялся.

> Auto-selection проверен по всем алгоритмам.

### REQ-GOV-0042 — `PARTIAL`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1066). Продукт: Все три.
- Доказательство: `scripts/ci/restore-drill.sh`.
- Примечание: Копия и восстановление магазина и Support Pro проверяются в каждом прогоне CI. Копии панели Remnawave на настоящем сервере не проверены: нужен VPS (O1).

> Backup/restore проверены.

### REQ-GOV-0043 — `PARTIAL`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1070). Продукт: Все три.
- Доказательство: `docker-compose.yml`; `tests/test_requirement_batch_shop_ops.py`; `.github/workflows/remnawave-live.yml`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: В CI на main успешно выполнена установка панели с нодой. Compose проверяет готовность БД и Redis через /health/ready. Полную установку магазина на новом VPS и обновление существующей установки в этом пакете не выполняли.

> Installer и Docker работают.

### REQ-GOV-0044 — `NOT_TESTED`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1074). Продукт: Все три.
- Примечание: Не для каждого известного дефекта есть повторяемый сценарий до исправления и подтверждённый результат после него.

> Известные ошибки исправлены.

### REQ-GOV-0045 — `PASS`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1078). Продукт: Все три.
- Доказательство: `services/backend/app/auth_api.py`; `tests/test_requirement_batch_shop_ops.py`; `tests/live/test_telegram_live.py`; `tests/test_telegram_bot.py::test_polling_replays_and_timeout_over_http`; `tests/test_e2e_v2.py::test_telegram_start_to_support_and_renewal`; `apps/lucy-admin/web/e2e/cabinet-design.spec.ts`; `apps/lucy-admin/web/e2e/miniapp-launch.ts`; `apps/lucy-admin/web/playwright.config.ts`; `tests/passkey_browser_server.py`; `apps/user-cabinet/src/main.tsx`; `docs/REQUIREMENTS_CHANGELOG.md`.
- Примечание: На тестовом боте проверены подключение к Telegram, опрос, меню команд на трёх языках и остановка. В Chromium сборка Mini App открывает кабинет по подписанным тестовым данным через штатный API, без входа по паролю и подмены ответа сервера. Проверены повторное открытие, кнопки Telegram, отказы при просрочке, изменении данных и ограничении аккаунта. Среда Telegram WebApp в браузере воспроизведена тестом. Проверки на телефоне и оплаты в Telegram ведутся отдельно по REQ-SHOP-0030 и REQ-QA-0030.

> Telegram Bot и Mini App проверены.

### REQ-GOV-0046 — `NOT_TESTED`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1082). Продукт: Все три.
- Примечание: Требуется сверить содержание русской, английской и украинской документации по каждому разделу с поведением текущих сборок.

> Документация обновлена на RU/EN/UK.

### REQ-GOV-0047 — `NOT_TESTED`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1086). Продукт: Все три.
- Примечание: Каталог изображений не подтверждает все обязательные экраны. Нужны реальные кадры для недостающих платформ, состояний и сценариев.

> Скриншоты покрывают необходимые экраны.

### REQ-GOV-0048 — `PASS`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1090). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md`; `scripts/audit/run_full_audit.py`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: Чеклист содержит 657 строк, по одной на требование, с колонкой доказательств из status.json. Проверка validate_acceptance_inventory отклоняет пропуск и расхождение. Это заявленные доказательства, а не новая сертификация каждой строки.

> Acceptance Checklist содержит доказательства.

### REQ-GOV-0049 — `PASS`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1094). Продукт: Все три.
- Платформы: all products.
- Доказательство: `.github/workflows/ci.yml`; `docs/RELEASE_PROCESS.md`.
- Примечание: CI на каждый PR, выпуск после зелёного CI и Docker на main.

> CI/CD работает.

### REQ-GOV-0050 — `NOT_TESTED`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1098). Продукт: Все три.
- Примечание: Не завершена проверка безопасности всех трёх продуктов с итоговым перечнем рисков и повторными проверками исправлений.

> Безопасность проверена.

### REQ-GOV-0051 — `NOT_TESTED`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1102). Продукт: Все три.
- Примечание: Итоговые отчёты по проекту и приёмке ещё не собраны на одном кандидате выпуска.

> Отчёты созданы.

### REQ-GOV-0052 — `PASS`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1106). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/KNOWN_LIMITATIONS.md`; `scripts/audit/state_tracking.py`; `tests/test_state_tracking.py`; `scripts/audit/check_release_readiness.py`.
- Примечание: Каждое требование BLOCKED_EXTERNAL и BLOCKED_SECRETS перечислено в docs/KNOWN_LIMITATIONS.md вместе с примечанием. Тест test_every_blocked_requirement_is_listed сверяет список с status.json. Флаги production_ready остаются ложными, пока очередь не пуста. Исторический список docs/ru/new/KNOWN_LIMITATIONS.md этим генератором не перепроверялся.

> Внешние блокировки честно отражены.

### REQ-GOV-0053 — `PARTIAL`

- Источник: Часть I → Acceptance Criteria → Criterion (строка 1110). Продукт: Все три.
- Доказательство: `scripts/audit/check_release_readiness.py`; `scripts/audit/requirements_register.py`; `release-manifest.template.json`.
- Примечание: Манифест держит production_ready, full_function_transfer, production_e2e_verified и signed равными false. check_release_readiness.py не считает релиз готовым, пока есть незакрытое требование, и не принимает PASS без файла. Ссылку на файл, который не доказывает поведение, скрипт не отличает.

> Неподтверждённые функции не объявлены готовыми.

### REQ-GOV-0054 — `PASS`

- Источник: Часть I → Non Loss Rule (строка 1114). Продукт: Все три.
- Платформы: all products.
- Доказательство: `scripts/audit/requirements_register.py`; `docs/REQUIREMENTS_CHANGELOG.md`; `tests/test_requirements_register.py`.
- Примечание: Правило сохранения требований абсолютное: скрипт не записывает реестр, если из промпта пропал уже известный ID. Журнал прямо запрещает удаление. Отмена возможна только статусом RETIRED_BY_OWNER.

> `priority` = `absolute`

### REQ-GOV-0055 — `PASS`

- Источник: Часть I → Non Loss Rule → Rule (строка 1118). Продукт: Все три.
- Платформы: all products.
- Доказательство: `scripts/audit/requirements_register.py`; `tests/test_requirements_register.py`.
- Примечание: Ранее поставленное требование нельзя убрать из реестра: тест удаляет одну фразу промпта, и пересборка завершается с кодом 1 и текстом «пропали». Это защита списка задач, а не автоматический запрет удалять исходный код.

> Не удалять ни одну ранее поставленную пользователем задачу.

### REQ-GOV-0056 — `PARTIAL`

- Источник: Часть I → Non Loss Rule → Allowed (строка 1122). Продукт: Все три.
- Доказательство: `scripts/audit/requirements_register.py`; `tests/test_requirements_register.py`.
- Примечание: Удаление требования из промпта реестр отклоняет, поэтому критерии не теряются при пересборке. Автоматического объединения похожих задач и устранения дублей кода нет.

> Объединять одинаковые задачи; устранять дублирование кода; объединять повторяющиеся требования, сохраняя критерии; уточнять формулировки; добавлять требования и проверки; улучшать архитектуру.

### REQ-GOV-0057 — `PARTIAL`

- Источник: Часть I → Non Loss Rule → Forbidden (строка 1126). Продукт: Все три.
- Доказательство: `scripts/audit/requirements_register.py`; `tests/test_requirements_register.py`; `scripts/audit/check_release_readiness.py`.
- Примечание: Реестр не даёт удалить задачу и не принимает PASS без файла. Запрет объявлять релиз готовым держит флаги манифеста ложными. Удаление уникальной функции в коде этим скриптом не ловится.

> Удалять уникальные функции; исключать задачи; заменять конкретную задачу общей формулировкой, теряющей критерии; считать упоминание функции достаточным; объявлять задачу выполненной без доказательства; терять задачи при миграции; забывать известные ошибки; игнорировать скриншоты.

### REQ-GOV-0058 — `PARTIAL`

- Источник: Часть I → Non Loss Rule → Reconciliation (строка 1130). Продукт: Все три.
- Названные файлы: `AUTONOMOUS_ACCEPTANCE_CHECKLIST.md` — есть (`docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md`).
- Доказательство: `docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md`; `scripts/audit/run_full_audit.py`.
- Примечание: Чеклист есть и сверяется с реестром при каждом аудите. Отдельного обязательного шага «перед каждой миграцией открыть чеклист» в установщике нет.

> Перед каждым крупным этапом сверять работу с AUTONOMOUS_ACCEPTANCE_CHECKLIST.md. Новые задачи добавлять. Дубликаты объединять только при сохранении всех исходных критериев и связей.

### REQ-GOV-0059 — `NOT_TESTED`

- Источник: Часть I → Final Objective (строка 1135). Продукт: Все три.
- Примечание: Нет подтверждения сквозной работы трёх продуктов и их масштабирования под нагрузкой на целевой конфигурации.

> Создать единую, полноценную, безопасную, автоматизированную и масштабируемую экосистему VPN Shop by Corgi Lucy в одном GitHub-репозитории shop-by-boo. Внутри: бесплатный универсальный VPN Client Android/iOS; коммерческий VPN Shop; User Cabinet; Telegram Bot; Telegram Mini App; Lucy Admin Web/Android/iOS; единый backend/API; Payment Orchestrator; Remnawave; VPN Node Manager; Node Provisioning; MASQUE; VLESS/REALITY; Hysteria 2; Auto-selection; Installer; Node Maintenance; Monitoring; Backup/Restore; Security; Docker; CI/CD; Documentation; Tests; Screenshot Coverage; Autonomous Audit. Все продукты равноправны. Сохранить и проверить все существующие функции; устранить дубли без потери возможностей; не потерять ни одной задачи. Не останавливаться на архитектуре: реализовать, протестировать, документировать и доказать работу каждого доступного компонента.

### REQ-GOV-0060 — `PASS`

- Источник: Часть I → Instruction To Claude (строка 1139). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/requirements/register.json`; `scripts/audit/requirements_register.py`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: Реестр построен из мастер-промпта: 657 устойчивых ID, исходный текст, строки и SHA. Тест проверяет полноту и отсутствие дублей.

> Полностью прочитай этот XML. Изучи целевой репозиторий и все источники. До изменений создай полный реестр требований с уникальными ID и трассировкой к XML-разделам. Не начинай миграцию без инвентаризации и плана сохранения функций. Не удаляй и не сокращай требования. Каждая задача в backlog должна ссылаться на исходный XML-раздел. При противоречии не удаляй ни одну задачу: зафиксируй конфликт, предложи безопасное разрешение и сохрани исходные требования. Работай автономно в пределах доступов; не обходи защиту; не заявляй результаты без доказательств.

### REQ-GOV-0061 — `PASS`

- Источник: Часть I → Completeness Supplement (строка 1142). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/prompts/MASTER_PROMPT_V6.md`; `docs/requirements/register.json`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: Дополнение v3.0 входит в реестр как REQ-GOV-0061. Тест сверяет, что в исходной формулировке есть version и 3.0.

> `version` = `3.0`

### REQ-GOV-0062 — `PASS`

- Источник: Часть I → Completeness Supplement → Purpose (строка 1146). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/REQUIREMENTS_MASTER_REGISTER.md`; `docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: Каждое требование дополнения получило ID в общем реестре и строку чеклиста. Тест требует 657 уникальных ID и присутствие каждого в чеклисте.

> Дополнение к предыдущим разделам. Ничего из основного документа не отменяет и не заменяет. Все нижеследующие требования обязательны, должны получить отдельные IDs в общем acceptance checklist и трассировку к исходному разделу.

### REQ-GOV-0063 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Autonomous Execution Strict → Rule (строка 1152). Продукт: Все три.
- Доказательство: `.github/workflows/ci.yml`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: CI сам запускает pytest на pull_request. Этот прогон тоже выполнил тесты без ручного шага владельца. Не все проверки репозитория сюда входят.

> Все проверки, доступные в предоставленной среде, выполнять полностью автономно, без участия пользователя.

### REQ-GOV-0064 — `PASS`

- Источник: Часть I → Completeness Supplement → Autonomous Execution Strict → Rule (строка 1156). Продукт: Все три.
- Доказательство: `.github/workflows/ci.yml`; `tests/test_requirement_batch_shop_ops.py`; `tests/test_telegram_bot.py`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: На этапе 3 артефакт Xcode и журналы CI получены автоматически. Тестовая БД создана исполнителем, команды и результаты приведены в отчёте. Пользователю не поручались ни запуск тестов, ни сбор логов. Недоступные внешние проверки остаются отдельными записями.

> Не просить пользователя вручную запускать тесты, собирать логи или подтверждать рутинные безопасные действия, если это можно сделать доступными инструментами, CI, тестовым стендом или эмулятором.

### REQ-GOV-0065 — `PASS`

- Источник: Часть I → Completeness Supplement → Autonomous Execution Strict → Rule (строка 1160). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/KNOWN_LIMITATIONS.md`; `scripts/audit/state_tracking.py`; `tests/test_requirement_batch_registry_payments.py`; `tests/test_state_tracking.py`.
- Примечание: Требования, которые нельзя проверить без секрета или внешнего ресурса, имеют статус BLOCKED_SECRETS или BLOCKED_EXTERNAL и строку в известных ограничениях. Тест сверяет каждый такой ID.

> Если требуется физическое устройство, закрытый аккаунт, production secret, платный внешний ресурс, Apple Developer entitlement или иное недоступное условие, выполнить максимально возможные автоматические проверки и точно обозначить BLOCKED_EXTERNAL/BLOCKED_SECRETS. Не подменять их фиктивным PASS.

### REQ-GOV-0066 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Autonomous Execution Strict → Rule (строка 1164). Продукт: Все три.
- Доказательство: `scripts/audit/run_full_audit.py`; `.github/workflows/ci.yml`; `tests/test_workflows_parse.py`.
- Примечание: Аудит формирует отчёт и чеклист. CI сохраняет XML тестов Android UI для VPN Shop и Lucy Admin после успеха и после сбоя, если отчёты успели сформироваться. При успешном завершении тестов CI проверяет наличие непустых отчётов обоих приложений. Единый аудит пока не собирает покрытие и снимки экранов и оставляет test_counts пустым.

> Автоматически собирать evidence: логи, результаты команд, junit, screenshots, coverage, build artifacts, API traces с удалёнными секретами, версии и timestamps.

### REQ-GOV-0067 — `NOT_TESTED`

- Источник: Часть I → Completeness Supplement → Autonomous Execution Strict → Rule (строка 1168). Продукт: Все три.
- Примечание: Не сверены журналы всех этапов с границами самостоятельных действий, включая операции с финансами и производственными данными.

> Для routine actions использовать автономный цикл. Для необратимых, финансовых, production и destructive действий действуют ограничения безопасности основного документа.

### REQ-GOV-0068 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Expanded State Requirements → Requirement (строка 1535). Продукт: Все три.
- Доказательство: `scripts/audit/requirements_register.py`; `docs/requirements/register.json`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: У каждого требования есть устойчивый ID, дословный текст, источник и продукт. Отдельных полей критериев и зависимостей в записи реестра нет: они остаются в исходном тексте.

> Создать общий реестр требований, где у каждой задачи есть уникальный ID, дословная/смысловая исходная формулировка, источник (сообщение/скриншот/репозиторий/раздел XML), целевой продукт, модуль, критерии приёмки, зависимости, статус, evidence и история изменения.

### REQ-GOV-0069 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Expanded State Requirements → Requirement (строка 1539). Продукт: Все три.
- Доказательство: `scripts/audit/requirements_register.py`; `tests/test_requirements_register.py`.
- Примечание: PASS без пути к существующему файлу отклоняется. Скрипт не отличает документ, который и есть задача, от документа или кнопки, которые лишь упоминают функцию. Содержательность доказательства остаётся на авторе записи.

> Не помечать задачу закрытой только потому, что создана документация, UI-кнопка или заглушка.

### REQ-GOV-0070 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Expanded State Requirements → Requirement (строка 1543). Продукт: Все три.
- Доказательство: `scripts/audit/requirements_register.py`; `scripts/audit/check_release_readiness.py`.
- Примечание: PASS, PARTIAL, NOT_IMPLEMENTED и BLOCKED_* различаются, и флаги production-ready отдельно от PASS. Имён IMPLEMENTED, BUILT, TESTED, VERIFIED и PRODUCTION_VERIFIED в реестре нет.

> Разделять IMPLEMENTED, BUILT, TESTED, VERIFIED и PRODUCTION_VERIFIED — это разные состояния.

### REQ-GOV-0071 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Expanded State Requirements → Requirement (строка 1547). Продукт: Все три.
- Доказательство: `scripts/audit/requirements_register.py`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: Поле платформы необязательно: реестр без него строится. Платформа указана не у каждой функции.

> Для каждой функции фиксировать, на какой платформе она работает: Web, Android, iOS, Telegram Bot, Mini App, backend/API, server/node.

### REQ-GOV-0072 — `PASS`

- Источник: Часть I → Completeness Supplement → Expanded State Requirements → Requirement (строка 1551). Продукт: Все три.
- Доказательство: `docs/requirements/register.json`; `scripts/audit/requirements_register.py`; `tests/test_requirement_batch_shop_ops.py`; `tests/test_requirements_register.py`; `docs/requirements/status.json`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: Для девяти общих документов заведены прямые canonical_id. Оба исходных ID, строки, SHA, отдельные статусы и evidence сохранены. Генератор отказывает при цикле, неизвестной цели, разных документах или совпадающем тексте разных платёжных провайдеров. Проверено tests/test_requirements_register.py.

> При объединении дублей сохранять связи всех исходных task IDs с одной канонической задачей; не терять историю и критерии.

### REQ-GOV-0073 — `PASS`

- Источник: Часть I → Completeness Supplement → Expanded State Requirements → Requirement (строка 1555). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/REQUIREMENTS_MASTER_REGISTER.md`; `docs/IMPLEMENTATION_STATUS.md`; `docs/PROJECT_WORKLOAD_MATRIX.md`.
- Примечание: Реестр пишет процент PASS от 657. Сводка по разделам — в IMPLEMENTATION_STATUS.md. Каждое требование без PASS, NOT_APPLICABLE или RETIRED_BY_OWNER перечислено в матрице работ. Процент не включает «собрано» и «проверено в бою».

> В отчёте показывать процент покрытия требований и отдельный список требований без подтверждённого статуса.

### REQ-GOV-0074 — `PARTIAL`

- Источник: Часть II → II.6. Восстановление недоступных task groups (строка 1615). Продукт: Все три.
- Доказательство: `docs/ru/new/BACKLOG.md`; `docs/ru/new/IMPLEMENTATION_STATUS.md`.
- Примечание: Найдены точные тексты O1–O14, N1–N13, A1–A7 (BACKLOG.md) и этапов 1–20 (IMPLEMENTATION_STATUS.md). Группы B–F в репозитории описаны только итогами в заметках выпусков; их исходные формулировки в реестр ещё не перенесены.

> В прежних запросах упоминались группы `A0–F`, `N1–N13`, `O1–O14`, а также `N7`, `N10`, `N11`, `N12` и этапы `1–20`. Доступная копия исходного промпта содержит часть инфраструктурных пунктов и ссылку на эти группы, но не содержит их полных исходных формулировок в раскрытом виде. Claude обязан искать точный текст в полной истории, backlog, документации, issues, PR, исходных XML/MD и скриншотах. Не выдумывать задачи по одним названиям групп. Каждую найденную задачу добавить в общий реестр с оригинальным ID и критериями.

### REQ-GOV-0075 — `PASS`

- Источник: Часть II → II.7. Обязательные проектные принципы (строка 1618). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/PROJECT_BALANCED_DEVELOPMENT.md`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: Правила планирования называют три продукта равными по значимости. P0–P5 остаются технической срочностью. Это правило учёта, а не утверждение, что функции трёх продуктов уже одинаково полны.

> - Все три продукта равноправны по ценности.

### REQ-GOV-0076 — `PARTIAL`

- Источник: Часть II → II.7. Обязательные проектные принципы (строка 1619). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MONOREPO_LAYOUT.md`; `.github/workflows/ci.yml`.
- Примечание: Один репозиторий с отдельными сборками каждого приложения; backend ещё один сервис с модулями.

> - Один целевой монорепозиторий `shop-by-boo`, но чёткое разделение бизнес-доменов и независимые сборки/развёртывания.

### REQ-GOV-0077 — `PARTIAL`

- Источник: Часть II → II.7. Обязательные проектные принципы (строка 1620). Продукт: Все три.
- Доказательство: `services/backend/app/config.py`; `docker-compose.yml`; `services/support-pro/app/db.py`; `docs/architecture/DOMAIN_BOUNDARIES.md`; `tests/test_requirement_batch_client_ops.py`.
- Примечание: База магазина vpnshop и база support разделены хостом и именем. Модули магазина по-прежнему делят models.py.

> - Общие библиотеки допустимы; не сливать бизнес-данные трёх продуктов в одну неразделённую модель.

### REQ-GOV-0078 — `PARTIAL`

- Источник: Часть II → II.7. Обязательные проектные принципы (строка 1621). Продукт: Все три.
- Доказательство: `.github/workflows/ci.yml`; `scripts/audit/run_full_audit.py`.
- Примечание: CI сам запускает тесты, сборки и аудит. Часть проверок по-прежнему требует VPS, устройство или ключ и остаётся BLOCKED_*, а не просьбой запустить их вручную без записи причины.

> - Весь доступный аудит/тестирование выполнять автономно, не просить пользователя запускать то, что можно сделать самому.

### REQ-GOV-0079 — `PASS`

- Источник: Часть II → II.7. Обязательные проектные принципы (строка 1622). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/RELEASE_PROCESS.md`; `.github/workflows/ci.yml`.
- Примечание: PR → полностью зелёный CI (CI gate) → squash merge; защита ветки не обходится.

> - PR → зелёный CI → review → squash merge, если политика репозитория это допускает; не обходить защиту.

### REQ-GOV-0080 — `PARTIAL`

- Источник: Часть II → II.7. Обязательные проектные принципы (строка 1623). Продукт: Все три.
- Доказательство: `scripts/audit/requirements_register.py`; `scripts/audit/check_release_readiness.py`; `tests/test_requirements_register.py`.
- Примечание: PASS без файла отклоняется, тестовые двойники в каталоге tests/ не поднимают флаг production-ready. Ссылку на настоящий файл, который не доказывает поведение, скрипт не отличает.

> - Не использовать mocks для выдачи ложного статуса готовности; тестовые mocks допустимы только как явно обозначенные тестовые двойники.

### REQ-GOV-0081 — `PASS`

- Источник: Часть II → II.7. Обязательные проектные принципы (строка 1624). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/AUTOMATION_LOG.md`; `docs/ru/RELEASE_V28_151_0.md`.
- Примечание: Отчёты, заметки к выпускам и журнал — на русском.

> - Все отчёты пользователю — на русском.

### REQ-GOV-0082 — `PARTIAL`

- Источник: Часть II → II.7. Обязательные проектные принципы (строка 1625). Продукт: Все три.
- Доказательство: `scripts/audit/requirements_register.py`; `scripts/audit/check_release_readiness.py`; `tests/test_requirements_register.py`.
- Примечание: PASS без файла реестр не принимает. check_release_readiness.py оставляет ready=false, пока есть незакрытое требование, и не выводит production-ready из зелёной сборки. Автоматика не оценивает, доказывает ли приложенный файл само поведение.

> - Ни одного фиктивного PASS, ложного production-ready или несуществующего релиза.

### REQ-GOV-0083 — `PARTIAL`

- Источник: Часть IV → 23. Протокол сохранения требований и управления изменениями (строки 2108–2115). Продукт: Все три.
- Названные файлы: `docs/REQUIREMENTS_MASTER_REGISTER.md` — есть (`docs/REQUIREMENTS_MASTER_REGISTER.md`).
- Доказательство: `docs/REQUIREMENTS_MASTER_REGISTER.md`; `scripts/audit/requirements_register.py`.
- Примечание: В реестр внесён мастер-промпт v6 целиком (653 требования). Ещё не внесены: история переписки, скриншоты, исходные репозитории, issues и PR.

> 1. Создать `docs/REQUIREMENTS_MASTER_REGISTER.md` как единый реестр всех требований из:
>    - полного диалога и доступной истории сообщений;
>    - исходных XML/MD мастер-промптов и их версий;
>    - пользовательских скриншотов и описаний изображений;
>    - всех перечисленных исходных репозиториев;
>    - README, Wiki, docs, issues, pull requests, commits, tags, releases;
>    - backlog, TODO, комментариев в коде, CI и installer;
>    - найденных во время аудита скрытых, недокументированных и частично реализованных функций.

### REQ-GOV-0084 — `PASS`

- Источник: Часть IV → 23. Протокол сохранения требований и управления изменениями (строка 2116). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/requirements/register.json`; `scripts/audit/requirements_register.py`; `tests/test_requirements_register.py`.
- Примечание: Идентификаторы REQ-<раздел>-<номер> стабильны: номер берётся из порядка промпта. Тест хранит SHA-256 прежнего среза из 653 и 654 записей, поэтому сдвиг ID ломает проверку. Новые требования дописываются следующими номерами.

> 2. Для каждого требования завести стабильный ID, например `REQ-CLIENT-0001`, `REQ-SHOP-0001`, `REQ-ADMIN-0001`, `REQ-PAY-0001`, `REQ-NODE-0001`, `REQ-INFRA-0001`, `REQ-DOC-0001`.

### REQ-GOV-0085 — `PARTIAL`

- Источник: Часть IV → 23. Протокол сохранения требований и управления изменениями (строка 2117). Продукт: Все три.
- Доказательство: `docs/requirements/status.json`; `scripts/audit/requirements_register.py`.
- Примечание: У записи есть формулировка, источник, продукт, статус и доказательства. Отдельных полей риска и технической срочности у каждого ID нет.

> 3. Каждая запись содержит: исходную формулировку; источник и точную ссылку/путь/номер строки/commit/screenshot ID; продукт; домен; компонент; платформы; acceptance criteria; зависимости; риск; приоритет технической срочности; статус; тест; evidence; дату проверки; версию; историю изменений.

### REQ-GOV-0086 — `PASS`

- Источник: Часть IV → 23. Протокол сохранения требований и управления изменениями (строка 2118). Продукт: Все три.
- Доказательство: `scripts/audit/requirements_register.py`; `tests/test_requirements_register.py`; `docs/requirements/status.json`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: Для девяти общих документов заведены прямые canonical_id. Оба исходных ID, строки, SHA, отдельные статусы и evidence сохранены. Генератор отказывает при цикле, неизвестной цели, разных документах или совпадающем тексте разных платёжных провайдеров. Проверено tests/test_requirements_register.py.

> 4. При объединении дублей создать canonical ID, но сохранить все исходные IDs и все критерии. Не объединять требования, которые только похожи по названию, но различаются поведением, платформой, ограничениями или результатом.

### REQ-GOV-0087 — `PASS`

- Источник: Часть IV → 23. Протокол сохранения требований и управления изменениями (строка 2119). Продукт: Все три.
- Названные файлы: `docs/REQUIREMENTS_CHANGELOG.md` — есть (`docs/REQUIREMENTS_CHANGELOG.md`).
- Доказательство: `docs/REQUIREMENTS_CHANGELOG.md`; `scripts/audit/requirements_register.py`.

> 5. Вести `docs/REQUIREMENTS_CHANGELOG.md`. Запрещено физически удалять требования из реестра. Отменённые требования помечать `RETIRED_BY_OWNER` с причиной и ссылкой на решение владельца.

### REQ-GOV-0088 — `PARTIAL`

- Источник: Часть IV → 23. Протокол сохранения требований и управления изменениями (строка 2120). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/SOURCE_TRACEABILITY_MATRIX.md` — есть (`docs/SOURCE_TRACEABILITY_MATRIX.md`).
- Доказательство: `docs/SOURCE_TRACEABILITY_MATRIX.md`; `scripts/audit/source_traceability.py`.
- Примечание: Матрица охватывает все 657 исходных требований без пропусков, проверяет исходные SHA и наличие объявленных evidence, разделяет код, тесты/проверки и прочие материалы. Выполнение каждого evidence, полный путь до проверенного релиза или подготовленного кандидата и связи неразобранных требований ещё не подтверждены: пустые связи показаны явно, релизные доказательства не выдумываются. Полный PASS не присвоен.

> 6. Вести `docs/SOURCE_TRACEABILITY_MATRIX.md`: источник → требования → код → тесты → evidence → релиз.

### REQ-GOV-0089 — `PASS`

- Источник: Часть IV → 23. Протокол сохранения требований и управления изменениями (строка 2121). Продукт: Все три.
- Платформы: all products.
- Доказательство: `scripts/audit/requirements_register.py`.
- Примечание: Статус SOURCE_UNAVAILABLE есть в реестре.

> 7. При недоступной истории/изображении/репозитории фиксировать `SOURCE_UNAVAILABLE`, а не восстанавливать точный текст догадкой. Продолжать работу по доступным задачам.

### REQ-GOV-0090 — `PASS`

- Источник: Часть IV → 23. Протокол сохранения требований и управления изменениями (строка 2122). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/IMPLEMENTATION_STATUS.md`; `scripts/audit/state_tracking.py`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: Сводка статуса печатает число требований в каждом статусе. Тест сверяет эти числа с status.json.

> 8. В конце каждого этапа сверять количество требований: найдено, импортировано, объединено без потери критериев, реализовано, протестировано, заблокировано, осталось без проверки.

### REQ-GOV-0091 — `PARTIAL`

- Источник: Часть IV → 23. Протокол сохранения требований и управления изменениями (строка 2123). Продукт: Все три.
- Доказательство: `scripts/audit/requirements_register.py`; `tests/test_requirements_register.py`.
- Примечание: Файл, кнопка, заглушка, mock или TODO сами по себе не проходят проверку, если у PASS нет пути к файлу. Запись PASS со ссылкой на заглушку скрипт не распознаёт, поэтому правило исполнено не полностью.

> 9. Ни одна задача не считается закрытой по факту создания файла, интерфейса, API-заглушки, mock, TODO или описания в документации.

### REQ-GOV-0092 — `PARTIAL`

- Источник: Часть IV → 23. Протокол сохранения требований и управления изменениями (строка 2124). Продукт: Все три.
- Доказательство: `docs/MIGRATION_MAPPING.md`; `docs/MONOREPO_LAYOUT.md`; `tests/test_layout_stage5.py`.
- Примечание: Карта переноса и проверка старых путей установщика есть. Отдельного снимка поведения перед каждой будущей миграцией базы этот коммит не создаёт.

> 10. До любых крупных миграций создать baseline-функциональности и план доказуемого сохранения поведения.

### REQ-GOV-0093 — `NOT_TESTED`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2461). Продукт: Все три.
- Примечание: Не закрыты все применимые критерии раздела 38. В частности, остаются проверки реальных устройств, касс и восстановления.

> Экосистема может быть названа production-ready только при наличии доказательств по всем применимым пунктам:

### REQ-GOV-0094 — `NOT_TESTED`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2463). Продукт: Все три.
- Примечание: Не сопоставлены основные сценарии всех трёх продуктов с версиями серверных контрактов и результатами сквозных проверок.

> 1. Все три продукта имеют работающие основные сценарии и согласованные API-контракты.

### REQ-GOV-0095 — `NOT_TESTED`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2464). Продукт: Все три.
- Примечание: Нет полного сопоставления функций всех исходных репозиториев с проверками переноса либо зафиксированными решениями о выводе из эксплуатации.

> 2. Все существующие функции исходных репозиториев инвентаризированы и либо сохранены, либо явно согласованы к выводу из эксплуатации.

### REQ-GOV-0096 — `NOT_TESTED`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2465). Продукт: Все три.
- Примечание: Для целевых платформ не подтверждены единым прогоном реальный бот, Mini App, кабинет, приложения администрирования и VPN-клиент.

> 3. Кабинет, бот, Mini App, админка и VPN-клиент работают на целевых платформах.

### REQ-GOV-0097 — `PARTIAL`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2466). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: Инвентарь делит кассы по статусу и прямо говорит, что ни одна не дошла до PRODUCTION_VERIFIED. Sandbox с ключами владельца не прогонялся.

> 4. Платёжные интеграции разделены по статусам и проверены в sandbox; live доступность не выдумана.

### REQ-GOV-0098 — `PARTIAL`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2467). Продукт: Все три.
- Доказательство: `tests/live/test_remnawave_live.py`; `tests/test_integration_billing_vpn.py`; `tests/test_rw_drift.py`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: Живая панель прошла 12 проверок. Временная база и тестовый HTTP-транспорт подтвердили повтор выдачи и продления после потери ответа без двойного эффекта. Полный сценарий потери и восстановления внешней панели и её базы на VPS не выполнялся.

> 5. Remnawave sync и recovery протестированы.

### REQ-GOV-0099 — `NOT_TESTED`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2468). Продукт: Все три.
- Примечание: Для каждого типа операции на узле требуется проверить предварительный просмотр, журнал и восстановление состояния после прерывания.

> 6. Нодовые операции имеют dry-run, журнал, backup и безопасный rollback в применимых случаях.

### REQ-GOV-0100 — `NOT_TESTED`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2469). Продукт: Все три.
- Примечание: Установка и восстановление проверялись по частям. Нужен общий повторяемый прогон чистой установки, обновления и восстановления всех компонентов.

> 7. Installer, fresh install, upgrade и restore воспроизводимы.

### REQ-GOV-0101 — `NOT_TESTED`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2470). Продукт: Все три.
- Примечание: Нет сводного заключения по критическим и высоким рискам с результатами повторной проверки и решениями по оставшимся рискам.

> 8. Security review не содержит неустранённых критических/высоких рисков без документированного принятия риска владельцем.

### REQ-GOV-0102 — `PARTIAL`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2471). Продукт: Все три.
- Доказательство: `.github/workflows/ci.yml`; `release-manifest.template.json`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: CI запускает тесты, а манифест держит production_ready и signed ложными. Полный набор релизных артефактов этого коммита не публиковался.

> 9. CI/CD и релизные артефакты проверены.

### REQ-GOV-0103 — `NOT_TESTED`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2472). Продукт: Все три.
- Примечание: Не подтверждена полная цепочка от сигнала мониторинга до доставки оповещения и восстановления с измерением фактической потери данных и времени простоя.

> 10. Мониторинг, алерты, backup и restore drill работают.

### REQ-GOV-0104 — `NOT_TESTED`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2473). Продукт: Все три.
- Примечание: Проверка ссылок не сверяет содержание всех руководств. Нужен проход по инструкциям на чистой системе с сопоставлением фактического результата.

> 11. Документация соответствует реальному поведению.

### REQ-GOV-0105 — `PASS`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2474). Продукт: Все три.
- Доказательство: `docs/requirements/status.json`; `docs/requirements/register.json`; `tests/test_requirement_batch_client_ops.py`; `scripts/audit/run_full_audit.py`; `tests/test_full_audit.py::test_entire_register_has_explicit_decisions_and_verifiable_references`; `tests/test_full_audit.py::test_inventory_rejects_an_implicit_status_or_unexplained_outcome`.
- Примечание: Все 657 требований имеют явный статус. Для каждого PASS проверяются ссылки на доказательства. Для каждого открытого требования указано, что осталось проверить или реализовать. При отсутствии записи или пояснения аудит останавливает приёмку.

> 12. Все требования имеют статусы и доказательства или конкретный blocker.

### REQ-GOV-0106 — `NOT_TESTED`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2475). Продукт: Все три.
- Примечание: Для части обязательных экранов нет снимков с указанием версии, устройства и проверенного действия пользователя.

> 13. Все скриншоты — реальные, привязанные к версии и тестовому сценарию.

### REQ-GOV-0107 — `PARTIAL`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2476). Продукт: Все три.
- Доказательство: `scripts/audit/check_screenshots.py`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: Проверка отвергает байты, которые не являются PNG. Обход всех экранов на фиктивные кнопки в этом тесте не делался.

> 14. Нет фиктивных экранов, кнопок, данных, метрик или отчётов.

### REQ-GOV-0108 — `PASS`

- Источник: Часть IV → 38. Расширенный критерий готовности к эксплуатации (строка 2477). Продукт: Все три.
- Доказательство: `docs/KNOWN_LIMITATIONS.md`; `docs/EXTERNAL_DEPENDENCIES.md`; `tests/test_requirement_batch_client_ops.py`; `docs/OPERATIONS_RUNBOOK_RU.md`; `docs/PROJECT_WORKLOAD_MATRIX.md`; `services/backend/app/config.py`; `tests/test_requirement_batch_client_ops.py::test_operating_costs_identify_usage_sources_and_responsibilities`.
- Примечание: В перечне зависимостей приведены десять статей расходов, единицы потребления, источники сверки и обязанности ответственных. Проверены настройки интеграций и срок хранения аудита. Фактические суммы зависят от договоров и потребления. Автоматический учёт расходов остаётся отдельной задачей REQ-PERF-0005.

> 15. Известные ограничения, внешние зависимости, расходы и операционные обязанности явно перечислены.

### REQ-GOV-0109 — `NOT_TESTED`

- Источник: Часть IV → 39. Правило автономного исполнения (строка 2481). Продукт: Все три.
- Примечание: Не сверена последовательность всех этапов по журналу работ, включая разбор повторных сбоев и отсутствие конфликтующих миграций.

> После инвентаризации Claude должен сразу начинать практическую реализацию доступных задач. Не ограничиваться аудитом и планом. Выполнять независимые безопасные задачи параллельно, но не запускать конфликтующие миграции и destructive operations одновременно. Не повторять одну и ту же неудачную команду бесконечно: диагностировать причину, изменить подход, зафиксировать blocker и двигаться дальше. После каждого логического блока обновлять реестр, документацию, тесты и evidence.

### REQ-GOV-0110 — `NOT_TESTED`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2485). Продукт: Все три.
- Примечание: Итоговая сводка владельцу ещё не собрана на едином коммите с результатами всех проверок и файлами выпуска.

> Финальный отчёт должен содержать:

### REQ-GOV-0111 — `PARTIAL`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2486). Продукт: Все три.
- Доказательство: `docs/PROJECT_BALANCED_DEVELOPMENT.md`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: Документ равного развития называет три продукта и их разные проверки. Это не финальный отчёт релиза.

> - краткий итог по каждому из трёх продуктов;

### REQ-GOV-0112 — `PASS`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2487). Продукт: Все три.
- Доказательство: `docs/SOURCE_TRACEABILITY_MATRIX.md`; `docs/requirements/register.json`; `scripts/audit/source_traceability.py`; `tests/test_requirement_batch_client_ops.py`.

> - сколько требований найдено и сколько имеют source trace;

### REQ-GOV-0113 — `NOT_TESTED`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2488). Продукт: Все три.
- Примечание: Реестр хранит статус приёмки. Не для каждой функции собраны отдельные подтверждения реализации, сборки, тестирования и работы в эксплуатации.

> - сколько реализовано, собрано, протестировано, подтверждено и production-verified;

### REQ-GOV-0114 — `PASS`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2489). Продукт: Все три.
- Доказательство: `docs/IMPLEMENTATION_STATUS.md`; `docs/MASTER_ROADMAP.md`; `scripts/audit/requirements_register.py`; `scripts/audit/state_tracking.py`; `scripts/audit/run_full_audit.py`; `tests/test_state_tracking.py`; `tests/test_full_audit.py`; `tests/test_requirement_batch_client_ops.py`.
- Примечание: В сводке, реестре и отчёте аудита показаны количества по всем статусам, включая нулевой FAIL. Раздел с одними FAIL остаётся в очереди. При ошибке чтения или неизвестном статусе аудит возвращает код 1 и не выдаёт нулевые значения за результат подсчёта. Итоги относятся к статусам требований, результаты команд приводятся отдельно.

> - сколько FAIL, PARTIAL, NOT_IMPLEMENTED, NOT_TESTED и BLOCKED_EXTERNAL;

### REQ-GOV-0115 — `NOT_TESTED`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2490). Продукт: Все три.
- Примечание: Нужна итоговая выборка исправленных дефектов с привязкой к воспроизведению, коммиту и пройденному регрессионному тесту.

> - конкретные исправленные ошибки;

### REQ-GOV-0116 — `NOT_TESTED`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2491). Продукт: Все три.
- Примечание: Команды и коды возврата доступны для отдельных прогонов. Нет сводного журнала всех проверок итоговой версии по платформам.

> - результаты тестов с командами и exit codes;

### REQ-GOV-0117 — `NOT_TESTED`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2492). Продукт: Все три.
- Примечание: Ссылки на изменения и публикацию итогового выпуска можно сверить только после создания соответствующих объектов GitHub.

> - ссылки на PR/commit/release только если они действительно существуют;

### REQ-GOV-0118 — `NOT_TESTED`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2493). Продукт: Все три.
- Примечание: Полный перечень файлов итогового выпуска с размерами, подписями и контрольными суммами появится после его сборки и публикации.

> - список релизных артефактов;

### REQ-GOV-0119 — `NOT_TESTED`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2494). Продукт: Все три.
- Примечание: Не пройдена единая инструкция по установке, обновлению и восстановлению из дистрибутива итоговой версии.

> - как установить, обновить и восстановить систему;

### REQ-GOV-0120 — `PASS`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2495). Продукт: Все три.
- Доказательство: `docs/KNOWN_LIMITATIONS.md`; `docs/IMPLEMENTATION_STATUS.md`; `tests/test_requirement_batch_shop_ops.py`; `docs/PROJECT_WORKLOAD_MATRIX.md`; `scripts/audit/project_matrices.py`; `tests/test_project_matrices.py::test_every_open_item_names_the_reason_in_the_workload_report`.
- Примечание: Матрица предстоящих работ показывает по одной строке для каждого открытого ID, включая непроверенные требования. В строке приведены исходная формулировка по ссылке, раздел, статус и причина. Состав и причины сверяются с реестром при каждом аудите.

> - нерешённые задачи с ID и причиной;

### REQ-GOV-0121 — `PARTIAL`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2496). Продукт: Все три.
- Доказательство: `docs/KNOWN_LIMITATIONS.md`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: REQ-INFRA-0026 и REQ-PAY-0025 перечислены как внешние блокировки. Не каждый секрет и не каждое устройство расписаны отдельной строкой.

> - какие действия требуют внешних credentials, физического устройства, merchant approval или явного разрешения владельца;

### REQ-GOV-0122 — `PASS`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2497). Продукт: Все три.
- Доказательство: `docs/REQUIREMENTS_CHANGELOG.md`; `scripts/audit/requirements_register.py`; `tests/test_requirements_register.py`; `tests/test_requirement_batch_client_ops.py`.

> - подтверждение, что исходные требования не были удалены, и отчёт о сверке реестра с источниками.

### REQ-GOV-0123 — `PASS`

- Источник: Часть IV → 40. Обязательный финальный ответ владельцу (строка 2499). Продукт: Все три.
- Платформы: all products.
- Доказательство: `release-manifest.template.json`; `scripts/audit/check_release_readiness.py`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: Четыре флага готовности в манифесте равны false. Тест это проверяет. Фраза «всё готово» этим требованием запрещена, пока реестр и тесты её не подтверждают.

> **Запрещено писать «всё готово», «всё исправлено», «100% выполнено» или «ничего не потеряно», если это не подтверждено полным реестром, тестами и evidence.**

### REQ-GOV-0124 — `PASS`

- Источник: Часть IV → 43. Один активный PR и сохранность всех изменений (строка 2511). Продукт: Все три.
- Доказательство: `docs/OWNER_DECISIONS.md`; `.github/workflows/ci.yml`; `docs/REQUIREMENTS_CHANGELOG.md`.
- Примечание: Все уникальные изменения #370/#371/#372/#375 сохранены в объединённом коммите 945963d5 и слиты через #374 в main af96c104; исходные головы остались в истории. Прочие PR закрыты. CI44107570409 attempt2 подтвердил правило на фактическом GitHub: Lint134139212644 сообщил 1 открытый PR, все 20 jobs успешны; до слияния было 31 успешное/штатно пропущенное последнее check-состояние, пустые reviews/threads и clean. Правило запрещает больше одного активного PR, без автоматического удаления чужих изменений и без фиктивного PR при отсутствии изменений.

> - В репозитории должен оставаться не более одного открытого pull request. Источник: поручение владельца от 17.11.2026: проверить все PR, слить всё, что возможно, оставить один PR и убрать остальные. Перед закрытием остальных PR перенести в общий PR все их уникальные изменения, исправления, тесты, задачи и доказательства, проверить сохранность и разрешить конфликты без потерь. Исходные PR закрывать как включённые в общий, сохраняя историю и исходные коммиты; GitHub не предоставляет удаления истории PR. Готовые изменения сливать только после обязательных проверок точной головы, отсутствия нерешённых замечаний и соблюдения действующих требований к main; запрет обхода проверок сохраняется. Для дальнейшей работы обновлять единственный активный PR, а не открывать параллельные. Это новое решение владельца заменяет прежнее правило отдельного PR на каждое требование. При отсутствии незавершённых изменений не создавать фиктивный пустой PR.

### REQ-GOV-0125 — `PARTIAL`

- Источник: Часть IV → 44. Полная готовность проекта к релизу (строка 2515). Продукт: Все три.
- Доказательство: `docs/RELEASE_READINESS.md`; `scripts/audit/check_release_readiness.py`; `tests/test_release_readiness.py`; `docs/REQUIREMENTS_MASTER_REGISTER.md`; `release-manifest.template.json`.
- Примечание: Введены полный отчёт по всем требованиям и барьер готовности нового релиза. Полная готовность не подтверждена: остаются PARTIAL, NOT_IMPLEMENTED, NOT_TESTED и внешние блокировки; production-ready, full_function_transfer, production_e2e_verified и signed не поднимаются без фактических доказательств. Все исходные задачи сохраняются.

> - Проект должен быть полностью готов к релизу. Источник: поручение владельца от 17.11.2026. Завершить все обязательные требования исходного промпта без пропусков во всех трёх продуктах, backend, админке, кабинете, боте, Mini App, инфраструктуре, установщике, мобильных приложениях, платежах, безопасности, документации и релизной автоматизации. Подтвердить сборки и тесты точного кандидата, работоспособность пользовательских сценариев, VPN и платежей, установку, обновление, резервное копирование, восстановление и откат; проверить секреты, совместимость, миграции, лицензии, подписи и артефакты. Устранить грамматические и орфографические ошибки, подготовить подробный табличный changelog всех изменений и согласованные инструкции. Сверить полный реестр требований и приёмочную матрицу с реальными доказательствами; незавершённые, непроверенные и внешне заблокированные обязательные пункты не считать готовыми. Недоступные credentials, merchant approval, физические устройства, VPS и другие внешние условия явно сохранять как блокировки. Не объявлять полную готовность и не поднимать production-ready/signed флаги без фактических подтверждений.


## Монорепозиторий и перенос

### REQ-MIG-0001 — `PASS`

- Источник: Часть I → Primary Repository (строка 29). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MIGRATION_MAPPING.md`; `README.md`.
- Примечание: Целевой репозиторий shop-by-boo; состояние зафиксировано в сверке.

> https://github.com/booarkz-cpu/shop-by-boo.git

### REQ-MIG-0002 — `PASS`

- Источник: Часть I → Source Repositories → Repo (строка 35). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MIGRATION_MAPPING.md`.
- Примечание: VPN-Shop-by-CorgiLusi указывает на тот же репозиторий (тот же HEAD) — прежнее имя, переносить нечего.

> https://github.com/booarkz-cpu/VPN-Shop-by-CorgiLusi.git

### REQ-MIG-0003 — `PASS`

- Источник: Часть I → Source Repositories → Repo (строка 39). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MIGRATION_MAPPING.md`; `tests/test_admin_ssh_ip.py`.
- Примечание: remnawave-manager 5b83423 сверен по пунктам меню 1–33; недостающее (SSH только с адреса владельца) перенесено своим кодом.

> https://github.com/booarkz-cpu/remnawave-manager

### REQ-MIG-0004 — `PARTIAL`

- Источник: Часть I → Source Repositories → Repo (строка 43). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/REFERENCE_REPOSITORIES.md`; `docs/CODE_REUSE_REGISTER.md`.
- Примечание: Источник изучен по клону: лицензия, стек, последний коммит, что из него нужно магазину (`docs/REFERENCE_REPOSITORIES.md`). MIT, перенос разрешён, но не нужен: у магазина свой Caddy. Построчной сверки функций установщика нет; коммит источника — от 2026-10-16.

> https://github.com/eGamesAPI/remnawave-reverse-proxy

### REQ-MIG-0005 — `PARTIAL`

- Источник: Часть I → Source Repositories → Repo (строка 47). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/REFERENCE_REPOSITORIES.md`; `docs/CODE_REUSE_REGISTER.md`.
- Примечание: Источник изучен по клону: лицензия, стек, последний коммит, что из него нужно магазину (`docs/REFERENCE_REPOSITORIES.md`). AGPL-3.0 — только идеи (решение № 13). Сверка функций обзорная, по разделам панели; коммит источника — от 2026-10-26.

> https://github.com/Case211/remnawave-admin

### REQ-MIG-0006 — `PARTIAL`

- Источник: Часть I → Source Repositories → Repo (строка 51). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/REFERENCE_REPOSITORIES.md`; `docs/CODE_REUSE_REGISTER.md`.
- Примечание: Источник изучен по клону: лицензия, стек, последний коммит, что из него нужно магазину (`docs/REFERENCE_REPOSITORIES.md`). Commons Clause — только идеи (решение № 13). Прочитаны не все файлы бота; сверка функций обзорная.

> https://github.com/BEDOLAGA-DEV/remnawave-bedolaga-telegram-bot

### REQ-MIG-0007 — `PARTIAL`

- Источник: Часть I → Source Repositories → Repo (строка 55). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/REFERENCE_REPOSITORIES.md`; `docs/CODE_REUSE_REGISTER.md`.
- Примечание: Источник изучен по клону: лицензия, стек, последний коммит, что из него нужно магазину (`docs/REFERENCE_REPOSITORIES.md`). AGPL-3.0 — только идеи (решение № 13). Сверка функций обзорная.

> https://github.com/BEDOLAGA-DEV/bedolaga-cabinet

### REQ-MIG-0008 — `PARTIAL`

- Источник: Часть I → Source Repositories → Repo (строка 59). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/REFERENCE_REPOSITORIES.md`; `services/backend/app/import_presets.py`; `tests/test_import_presets.py`.
- Примечание: StepBot изучен по клону (`7a1fe52`, MIT). Сверка по модулям магазина: функции из его списка в магазине есть; недостававшая готовая раскладка импорта из remnawave-shopbot сделана в v28.157.0 (`services/backend/app/import_presets.py`). Построчная сверка поведения каждой функции не проведена.

> https://github.com/STEP-CORP/StepBot/tree/main

### REQ-MIG-0009 — `PASS`

- Источник: Часть I → Source Repositories → Repo (строка 63). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MIGRATION_MAPPING.md`; `docs/OWNER_DECISIONS.md`.
- Примечание: lucy-vpn-android закрыт решением владельца № 16: не нужен, клиент заменён своим apps/vpn-client/android; репозиторий не трогается.

> https://github.com/booarkz-cpu/lucy-vpn-android

### REQ-MIG-0010 — `PASS`

- Источник: Часть I → Source Repositories → Mandatory Read (строка 67). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/CODE_REUSE_REGISTER.md` — есть (`docs/CODE_REUSE_REGISTER.md`).
- Доказательство: `docs/CODE_REUSE_REGISTER.md`.

> docs/CODE_REUSE_REGISTER.md

### REQ-MIG-0011 — `PASS`

- Источник: Часть I → Source Repositories → Mandatory Read (строка 71). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/REFERENCE_REPOSITORIES.md` — есть (`docs/REFERENCE_REPOSITORIES.md`).
- Доказательство: `docs/REFERENCE_REPOSITORIES.md`.

> docs/REFERENCE_REPOSITORIES.md

### REQ-MIG-0012 — `PASS`

- Источник: Часть I → Source Repositories → Rule (строка 75). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/REFERENCE_REPOSITORIES.md`; `docs/CODE_REUSE_REGISTER.md`; `docs/OWNER_DECISIONS.md`; `docs/THIRD_PARTY_NOTICES.md`.

> Исходные репозитории — источники аудита и миграции, а не отдельные целевые репозитории. Проверить лицензии, авторские права, историю, зависимости и происхождение кода. Не удалять исходные репозитории и ветки. Составить карту компонентов, API, уникальных и дублирующихся функций, ошибок, плана миграции и результатов тестов.

### REQ-MIG-0013 — `PARTIAL`

- Источник: Часть I → Monorepo → Apps (строка 82). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MONOREPO_LAYOUT.md`; `apps/vpn-client/android/app/build.gradle.kts`; `apps/user-cabinet/package.json`; `apps/telegram-mini-app/package.json`; `apps/lucy-admin/web/package.json`.
- Примечание: В `apps/` есть vpn-client/android, vpn-shop (android, ios), user-cabinet, telegram-mini-app, lucy-admin (web, android, ios). Нет vpn-client/ios (клиент только для Android); telegram-bot и status-page — модули бэкенда, отдельными приложениями не выделены.

> vpn-client/android; vpn-client/ios; vpn-shop; user-cabinet; telegram-bot; telegram-mini-app; lucy-admin/web; lucy-admin/android; lucy-admin/ios; status-page.

### REQ-MIG-0014 — `PARTIAL`

- Источник: Часть I → Monorepo → Services (строка 86). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MONOREPO_LAYOUT.md`; `services/backend/app/main.py`; `services/support-pro/app/main.py`; `tests/test_layout_stage5.py`; `docs/architecture/DOMAIN_BOUNDARIES.md`.
- Примечание: С v28.158.0 есть `services/backend` и `services/support-pro`. Сервисы промпта (api, auth, payment, subscription …) — модули одного FastAPI-приложения, отдельными службами не выделены: причины в MONOREPO_LAYOUT.

> api; authentication; payment-orchestrator; subscription-manager; remnawave-integration; node-manager; node-provisioning; auto-selection; masque; notification-service; support.

### REQ-MIG-0015 — `PARTIAL`

- Источник: Часть I → Monorepo → Packages (строка 90). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MONOREPO_LAYOUT.md`; `packages/localization/user.json`; `packages/localization/admin.json`.
- Примечание: Есть `packages/localization`. Остальных пакетов нет: общего кода между приложениями нет, пустые модули не создаются.

> shared-ui; shared-api; shared-types; shared-config; localization; payment-contracts; security; testing.

### REQ-MIG-0016 — `PARTIAL`

- Источник: Часть I → Monorepo → Infrastructure (строка 94). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MONOREPO_LAYOUT.md`; `infrastructure/deployment/install-vps.sh`; `infrastructure/reverse-proxy/Caddyfile`; `infrastructure/monitoring/prometheus/vpnshop-alerts.yml`; `infrastructure/provisioning/corgi/main.tf`.
- Примечание: Есть deployment (с установщиком), reverse-proxy, monitoring, provisioning. Нет отдельных папок docker, vpn-nodes, security, backup: Dockerfile лежат рядом с кодом, узлы ставятся модулями бэкенда, копии — скриптами в `scripts/`.

> docker; installer; provisioning; vpn-nodes; reverse-proxy; monitoring; security; backup; deployment.

### REQ-MIG-0017 — `PARTIAL`

- Источник: Часть I → Monorepo → Other (строка 98). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MONOREPO_LAYOUT.md`; `scripts/audit/requirements_register.py`; `docs/PROJECT_FILE_MAP.md`.
- Примечание: Есть `scripts/audit`, `tests/`, `docs/`, `.github/workflows`. Миграции лежат в `services/backend/alembic` и `services/support-pro/alembic`, а не в `database/`; `scripts/` и `tests/` не разбиты на подпапки по назначению.

> database/migrations; database/schemas; database/seeds; scripts/audit; scripts/build; scripts/migration; scripts/release; scripts/maintenance; tests/unit; tests/integration; tests/e2e; tests/security; tests/mobile; tests/infrastructure; docs/ru; docs/en; docs/uk; docs/architecture; docs/payments; docs/remnawave; docs/masque; docs/installation; docs/security; docs/screenshots; artifacts/audit; artifacts/builds; artifacts/screenshots; artifacts/reports; .github/workflows.

### REQ-MIG-0018 — `PASS`

- Источник: Часть I → Monorepo → Rule (строка 102). Продукт: Все три.
- Доказательство: `docs/MONOREPO_LAYOUT.md`; `docs/OWNER_DECISIONS.md`; `apps/vpn-client/android/app/build.gradle.kts`; `scripts/build-ios-packages.sh`; `services/backend/alembic/env.py`; `services/support-pro/alembic/env.py`; `tests/test_layout_stage4.py`; `tests/test_layout_stage5.py`; `.github/workflows/ci.yml`; `.github/workflows/mobile-release.yml`.
- Примечание: 25.11.2026. Действующие приложения и сервисы перенесены по решению №14. Сохранены отдельные Android, iOS и web-сборки, сервисная принадлежность миграций и переходники обновления. В MONOREPO_LAYOUT приведены PR #351, точные SHA, 20/20 CI и 3/3 упаковки на слиянии и тегах v28.158.0 и v28.161.0, а также опубликованные артефакты трёх продуктов. Искусственные приложения для отсутствующих платформ не создавались.

> Адаптируй структуру к фактическому стеку, не создавай фиктивных пустых модулей и не теряй самостоятельность сборок.

### REQ-MIG-0019 — `PASS`

- Источник: Часть I → Completeness Supplement → Repository Migration Expanded → Single Repository (строка 1175). Продукт: Все три.
- Платформы: all products.
- Доказательство: `README.md`; `docs/OWNER_DECISIONS.md`.
- Примечание: Все компоненты в одном репозитории shop-by-boo; новых целевых репозиториев не создаётся.

> Единственный целевой репозиторий: https://github.com/booarkz-cpu/shop-by-boo.git, имя shop-by-boo. Не создавать новые целевые репозитории. Ранее упомянутый lucy-vpn-android и другие репозитории — источники кода/истории для миграции в монорепозиторий.

### REQ-MIG-0020 — `PASS`

- Источник: Часть I → Completeness Supplement → Repository Migration Expanded → Migration Inventory → Task (строка 1181). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MIGRATION_MAPPING.md`.
- Примечание: URL, ветка, SHA, теги, версия зафиксированы для всех собственных источников; lucy-vpn-android закрыт решением № 16.

> Зафиксировать исходные URL, default branch, commit SHA, теги, релизы, ветки и состояние каждого источника.

### REQ-MIG-0021 — `PASS`

- Источник: Часть I → Completeness Supplement → Repository Migration Expanded → Migration Inventory → Task (строка 1185). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MIGRATION_MAPPING.md`.
- Примечание: Каталог функций remnawave-manager (меню 1–33, CLI) составлен и сопоставлен с модулями магазина; других собственных источников для переноса нет.

> Составить каталог всех экранов, API endpoints, фоновых задач, CLI-команд, скриптов, сервисов, конфигураций, миграций БД и пользовательских сценариев.

### REQ-MIG-0022 — `PASS`

- Источник: Часть I → Completeness Supplement → Repository Migration Expanded → Migration Inventory → Task (строка 1189). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MIGRATION_MAPPING.md`.
- Примечание: Для каждой функции указана каноническая реализация в магазине, отличия перечислены.

> Сопоставить одинаковые функции, определить каноническую реализацию, перечислить отличия и уникальные возможности каждой реализации.

### REQ-MIG-0023 — `PASS`

- Источник: Часть I → Completeness Supplement → Repository Migration Expanded → Migration Inventory → Task (строка 1193). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MIGRATION_MAPPING.md`; `tests/test_layout_stage4.py`; `tests/test_admin_ssh_ip.py`; `docs/MONOREPO_LAYOUT.md`.

> До удаления/замены дубликата доказать функциональную эквивалентность тестами и контрактами.

### REQ-MIG-0024 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Repository Migration Expanded → Migration Inventory → Task (строка 1197). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/THIRD_PARTY_NOTICES.md`; `docs/REFERENCE_REPOSITORIES.md`; `docs/OWNER_DECISIONS.md`.
- Примечание: Чужой код не копируется (решение № 13: только идеи); уведомления о сторонних зависимостях в docs/THIRD_PARTY_NOTICES.md. Сверка старых репозиториев владельца ещё не проведена.

> Сохранить attribution, лицензии, copyright notices и обязательные файлы лицензий.

### REQ-MIG-0025 — `PASS`

- Источник: Часть I → Completeness Supplement → Repository Migration Expanded → Migration Inventory → Task (строка 1201). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MONOREPO_LAYOUT.md`; `docs/MIGRATION_MAPPING.md`.

> Сохранить полезную историю изменений там, где это возможно и законно; не переписывать историю целевого репозитория.

### REQ-MIG-0026 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Repository Migration Expanded → Migration Inventory → Task (строка 1205). Продукт: Все три.
- Платформы: all products.
- Доказательство: `scripts/ci/secret-leak-check.py`; `tests/test_secret_leak_check.py`; `.github/workflows/ci.yml`; `docs/MIGRATION_MAPPING.md`.
- Примечание: Чужие коммиты не переносились — переносить было нечего (только свой код). Секреты в дереве и в файлах выпуска проверяет CI. Отдельной проверки персональных данных в тестовых данных и журналах нет.

> Проверить отсутствие секретов и персональных данных в переносимых commit, fixture, логах и артефактах.

### REQ-MIG-0027 — `PASS`

- Источник: Часть I → Completeness Supplement → Repository Migration Expanded → Migration Inventory → Task (строка 1209). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MIGRATION_MAPPING.md`; `tests/test_admin_ssh_ip.py`.
- Примечание: Отчёт mapping источник/коммит → модуль магазина → тесты → статус.

> Создать отчёт mapping: source repository/path/commit → monorepo path → новая реализация → тесты → evidence.

### REQ-MIG-0028 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Repository Migration Expanded → Migration Inventory → Task (строка 1213). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/API_ENDPOINTS.md`; `docs/ru/new/ADMIN_CONTROL_MATRIX.md`; `scripts/verify-admin-matrix.py`; `tests/test_layout_stage4.py`; `docs/MONOREPO_LAYOUT.md`.
- Примечание: После каждого этапа перекладки: список маршрутов API и матрица функций панели генерируются из кода и лежат в репозитории — пропавший маршрут или раздел виден в PR; сборки и тесты приложений идут в CI. Нет такой же описи команд бота, фоновых задач и настроек.

> После миграции проверить отсутствие потерянных endpoints, экранов, команд бота, фоновых задач, конфигураций и пользовательских сценариев.


## «Корги Люси: Клиент»

### REQ-CLIENT-0001 — `PASS`

- Источник: Часть I → Products → Корги Люси: Клиент (строка 109). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/MainActivity.kt`; `apps/vpn-client/android/app/build.gradle.kts`; `docs/ru/new/ANDROID_CLIENT_APP.md`.

> `id` = `vpn-client`

### REQ-CLIENT-0002 — `PARTIAL`

- Источник: Часть I → Products → Корги Люси: Клиент → Purpose (строка 113). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/data/Store.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Links.kt`; `docs/ru/new/ANDROID_CLIENT_APP.md`.
- Примечание: Клиент для Android бесплатный, без регистрации и покупки, работает с любой подпиской и не обращается к серверу магазина (кроме проверки обновлений на GitHub). Клиента для iOS нет: нужен Apple Developer (O11).

> Полностью бесплатный универсальный VPN-клиент Android/iOS для совместимых сторонних VPN-подписок. Не зависит от коммерческого backend VPN Shop, не требует обязательной регистрации или покупки.

### REQ-CLIENT-0003 — `PARTIAL`

- Источник: Часть I → Products → Корги Люси: Клиент → Imports (строка 117). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/Dialogs.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/Extras.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Links.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/LinksTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Backup.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Ping.kt`.
- Примечание: Ссылка, QR, буфер обмена, файл, ручной ввод, несколько подписок, обновление, изменение, удаление, экспорт копией, пинг серверов. Отдельной «диагностики конфигурации» с разбором ошибок по полям нет. На телефоне не проверено.

> URL; QR; файл; буфер обмена; ручное добавление; несколько подписок; обновление; редактирование; удаление; экспорт; диагностика конфигурации; проверка доступности серверов.

### REQ-CLIENT-0004 — `PARTIAL`

- Источник: Часть I → Products → Корги Люси: Клиент → Protocols (строка 121). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Links.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/LinksTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/ConfigBuilder.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/ConfigBuilderTest.kt`; `docs/MASQUE_PANEL.md`.
- Примечание: Разбираются ссылки VLESS (в том числе REALITY), Trojan, Shadowsocks, VMess, Hysteria 2 и подписка MASQUE; неподдержанные ссылки считаются и показываются как пропущенные. TUIC не поддержан. Работа каждого протокола на телефоне не проверена; в CI VPN на эмуляторе проверяется на VLESS.

> VLESS; REALITY; Trojan; Shadowsocks; VMess; Hysteria 2; TUIC; MASQUE и другие — только если подтверждены движком и платформой.

### REQ-CLIENT-0005 — `PARTIAL`

- Источник: Часть I → Products → Корги Люси: Клиент → Features (строка 125). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/AppsScreen.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/ConfigBuilder.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/TrafficHistory.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Failover.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/AppLock.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/AppLockTest.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/FailoverTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Ping.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/LogZip.kt`; `docs/ru/new/ANDROID_CLIENT_APP.md`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/TrafficHistoryTest.kt`.
- Примечание: Есть: прокси по приложениям, маршрутизация, статистика трафика, прокси для локальной сети, переключение на запасной сервер, вибрация, автовыбор, пинг, уведомления, блокировка приложения отпечатком или PIN телефона, журналы и диагностика. Нет отдельного режима экономии батареи и «Погладить корги»; своего PIN приложение не хранит (системный). На телефоне не проверено. В тестах JVM подтверждены 7 и 30 уникальных календарных дат на переходах часов в Europe/Berlin и правильные итоги VPN и прямого трафика.

> Split Tunneling; Smart Routing; Live Traffic; LAN Proxy Share; Self-Healing; Battery Saver; Pet the Corgi; Haptic Feedback; авто-выбор сервера; проверка задержки; уведомления; PIN; биометрия; диагностика; профили; импорт/экспорт; восстановление подключения.

### REQ-CLIENT-0006 — `PARTIAL`

- Источник: Часть I → Products → Корги Люси: Клиент → Branding → Banner (строка 131). Продукт: Клиент.
- Платформы: Android.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/home/HomeScreen.kt`; `apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt`.
- Примечание: Android: баннер есть, проверен тестом на эмуляторе. Приложения «Корги Люси: клиент» для iOS нет.

> Свободный Гав в интернете!

### REQ-CLIENT-0007 — `PARTIAL`

- Источник: Часть I → Products → Корги Люси: Клиент → Branding → Slogan (строка 135). Продукт: Клиент.
- Платформы: Android.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/home/HomeScreen.kt`; `apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt`.
- Примечание: Android: слоган есть, проверен тестом на эмуляторе. Приложения для iOS нет.

> Твой интернет. Твои правила. Твоя Люси

### REQ-CLIENT-0008 — `PARTIAL`

- Источник: Часть I → Products → Корги Люси: Клиент → Branding → Style (строка 139). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/Theme.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/home/HomeScreen.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/ClientApp.kt`; `screenshots/client/home.png`; `screenshots/client/home-servers.png`.
- Примечание: Тёмная тема бренда с градиентом, маскот, список серверов, цветной статус и задержка в мс, заметные переключатели — на снимках из CI. Соответствие макету владельца на телефоне не подтверждено им.

> Тёмная/космическая градиентная концепция; маскот корги; список серверов; цветной статус; задержка XX ms; SVG Add; заметные переключатели.

### REQ-CLIENT-0009 — `PARTIAL`

- Источник: Часть I → Products → Корги Люси: Клиент → Branding → Remove (строка 143). Продукт: Клиент.
- Платформы: Android.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/home/HomeScreen.kt`; `apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt`.
- Примечание: Android: счётчик дней с огоньком, баннер «ЗАЩИТА В ОДНО КАСАНИЕ» и «Безлимит» убраны, проверено тестом на эмуляторе. Элемента «маска» на главном экране нет: нужен снимок от владельца, чтобы понять, о чём речь.

> Лишние счётчики дней; декоративный огонёк; баннер «ЗАЩИТА В ОДНО КАСАНИЕ»; маска; кнопка «Безлимит».

### REQ-CLIENT-0010 — `PARTIAL`

- Источник: Часть I → Products → Корги Люси: Клиент → Critical Bug (строка 148). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/AppLock.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/AppLockTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/MainActivity.kt`; `docs/ru/new/ANDROID_CLIENT_APP.md`.
- Примечание: Блокировка переписана в 1.8.1: системный запрос (BiometricPrompt или подтверждение блокировки экрана), включение только после успешного запроса, VPN при блокировке не останавливается. Logcat с телефона владельца с исходным вылетом не получен, на устройстве не перепроверено.

> Приложение может падать при включении PIN/биометрии из настроек подключения. Получить Logcat/stack trace; найти первопричину; проверить Activity/Service lifecycle, VPNService, блокировку UI, разрешения и состояние подключения; исправить; блокировка UI не должна завершать VPNService или сессию; проверить минимум 15 сценариев.

### REQ-CLIENT-0011 — `PASS`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.1. Управление профилями и подписками (строка 2160). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Profiles.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/data/Store.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/ProxyBackupSchemeTest.kt`.

> - Поддерживать несколько независимых подписок и локальных профилей.

### REQ-CLIENT-0012 — `PASS`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.1. Управление профилями и подписками (строка 2161). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Backoff.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/ClientApp.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/BackoffTest.kt`; `apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt`.
- Примечание: Карточка подписки показывает имя (источник), срок действия, трафик, время последнего обновления, число серверов, пропущенные ссылки, ошибку и с 1.10.1 — время следующего обновления (интервал из настроек или из подписки, пауза после ошибок). Время совпадает с тем, по которому решает фоновое обновление (BackoffTest); строка на экране проверена на эмуляторе (ClientScreensTest.theSubscriptionCardSaysWhenItIsUpdatedNext). На телефоне не проверено.

> - Отображать источник, дату последнего обновления, дату следующего обновления, срок действия, количество конфигураций и ошибки.

### REQ-CLIENT-0013 — `PASS`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.1. Управление профилями и подписками (строка 2162). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Backoff.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/BackoffTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/data/Store.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/vpn/UpdateJob.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/ConfigGate.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/ConfigGateTest.kt`.

> - Поддерживать обновление вручную и по расписанию с разумными ограничениями, backoff и защитой от одновременных обновлений.

### REQ-CLIENT-0014 — `PASS`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.1. Управление профилями и подписками (строка 2163). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/data/Store.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Links.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/LinksTest.kt`.

> - Не перезаписывать рабочий профиль невалидным ответом сервера.

### REQ-CLIENT-0015 — `PASS`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.1. Управление профилями и подписками (строка 2164). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/data/Store.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/ClientApp.kt`.

> - При ошибке обновления сохранять последнюю рабочую конфигурацию и показывать понятную диагностику.

### REQ-CLIENT-0016 — `PARTIAL`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.1. Управление профилями и подписками (строка 2165). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/data/Store.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Capped.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/CappedTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Links.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/LinksTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/SubInfo.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/data/VaultFailureTest.kt`.
- Примечание: При обновлении Android-клиент сохраняет прежний список при истёкшей подписке, ошибках HTTP и TLS, пустом или слишком большом ответе. Удаляет точные дубли ссылок и JSON, учитывает смену порядка серверов. Разрешены до пяти перенаправлений в пределах одной схемы, хоста и порта. Нужна проверка на устройстве с реальным провайдером, в том числе при смене сертификата.

> - Обрабатывать истёкшую подписку, пустой список, некорректный формат, неизвестный протокол, дубли, недоступный URL, redirect, TLS error и oversized response.

### REQ-CLIENT-0017 — `PARTIAL`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.1. Управление профилями и подписками (строка 2166). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/data/Store.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Capped.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/CappedTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Links.kt`.
- Примечание: Подписка — только по https:// (http — лишь в отладочной сборке), сертификат проверяет система, размер ограничен, содержимое разбирается по известным схемам. Адрес подписки на внутренние сети не запрещён: пользователь сам вводит адрес на своём устройстве, ответ никуда не пересылается.

> - Импортировать только разрешённые схемы; проверять URL, redirects, сертификаты, размер и содержимое; не допускать SSRF через произвольные внутренние адреса.

### REQ-CLIENT-0018 — `PARTIAL`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.1. Управление профилями и подписками (строка 2167). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Sealed.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/SealedTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Backup.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/ProxyBackupSchemeTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/Extras.kt`.
- Примечание: Копия в файл с паролем шифруется (AES-256-GCM, ключ из пароля по PBKDF2); логин и пароль локального прокси в копию не попадают. Пароль необязателен; копия ссылкой и QR-кодом не шифруется. На телефоне не проверено.

> - Поддерживать резервное копирование и перенос профилей с защитой приватных данных.

### REQ-CLIENT-0019 — `PASS`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.1. Управление профилями и подписками (строка 2168). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/Extras.kt`; `apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt`; `docs/ru/new/CLIENT_PRIVACY.md`.
- Примечание: Экспорт и «поделиться» доступны только по явному нажатию; перед ссылкой, QR-кодом и файлом без пароля реализовано предупреждение о чувствительных UUID/паролях. ClientScreensTest.aPlainBackupLinkIsCopiedOnlyAfterTheWarning проверяет исходный clipboard sentinel после получения фокуса, отмену без изменения clipboard и подтверждение с разбором Backup и сравнением профилей. Полный connectedDebugAndroidTest и реальные VPN-пробы успешно завершились в CI run 43807885310/job133102823342 на commit dda67a16326560e12e7497b91dc5310fecd24366 (AOSP/API34). После этого изменения только доказательств и интеграция main требуют нового общего CI. На физическом телефоне не проверено.

> - Экспортировать конфигурации только после явного действия пользователя и предупреждать о чувствительных ключах/UUID.

### REQ-CLIENT-0020 — `PARTIAL`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.2. Подключение и стабильность (строка 2172). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/home/VpnViewModel.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/vpn/ClientVpnService.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/vpn/Session.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/vpn/SessionTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/home/HomeScreen.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/vpn/ClientWidget.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/ui/home/VpnViewModelTest.kt`; `apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/CheckingScreenTest.kt`; `scripts/mobile/client-vpn-e2e.sh`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/vpn/QuickTile.kt`.
- Примечание: На основном экране, в компактном режиме и в виджете проверка соединения (checking) отличается от подключения. Проверку можно отменить. При отсутствии ответа служба сохраняет туннель и показывает предупреждение (no_answer). Запрос разрешения VPN и ошибка обрабатываются отдельно. После выбора другого сервера Smart Failover основной экран, компактный режим и виджет показывают reconnecting. Действие отмены прекращает переподключение, статистика предыдущей сессии очищается. На эмуляторе подтверждены переход Smart Failover на резервный сервер и восстановление трафика. При остановке UI, виджет и плитка показывают stopping, клавиша подключения недоступна до остановки ядра и закрытия туннеля. На эмуляторе в CI подтверждены последовательность stopping → off после закрытия туннеля, прекращение трафика и 33 теста интерфейса. Остаётся проверка на физическом устройстве.

> - Реализовать корректные состояния: disconnected, preparing, connecting, connected, reconnecting, stopping, permission_required, error.

### REQ-CLIENT-0021 — `PARTIAL`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.2. Подключение и стабильность (строка 2173). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/ConfigGate.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/ConfigGateTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/home/VpnViewModel.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/ui/home/VpnViewModelTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/vpn/ClientVpnService.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/MainActivity.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/data/Store.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/data/VaultFailureTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/home/HomeScreen.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/ClientApp.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/engine/Xray.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/vpn/ConnectionRequests.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/vpn/ConnectionRequestsTest.kt`; `apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ConnectionRaceTest.kt`; `scripts/mobile/client-vpn-e2e.sh`.
- Примечание: Повторное нажатие учитывает текущее состояние VPN. Запуск и остановка ядра выполняются последовательно. Профиль и сервер читаются вместе. Добавлены сценарии отмены и замены профиля во время проверки туннеля, а также запоздалого ответа при смене сервера. Для приёмки нужны системный запрос и отзыв разрешения на устройстве.

> - Исключить гонки при быстрых нажатиях connect/disconnect и смене профиля.

### REQ-CLIENT-0022 — `PARTIAL`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.2. Подключение и стабильность (строка 2174). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/vpn/ClientVpnService.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/home/VpnViewModel.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/ui/home/VpnViewModelTest.kt`; `scripts/mobile/client-vpn-e2e.sh`.
- Примечание: VPN работает в службе переднего плана и не зависит от экрана; состояние экран берёт у службы. На JVM проверено, что новая модель экрана восстанавливает состояние, время и счётчики действующего сеанса, а закрытие прежней модели не отключает VPN. Сценарий CI проверяет состояние и доступность тестовой страницы через туннель в фоне и после возврата. До приёмки нужен прогон этого сценария на Android, а также проверки поворота и блокировки экрана.

> - Сохранять состояние VPN при смене Activity/Scene, повороте экрана, сворачивании приложения и блокировке устройства.

### REQ-CLIENT-0023 — `PARTIAL`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.2. Подключение и стабильность (строка 2175). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/vpn/NetworkReceiver.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/TrustedNetworks.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/TrustedNetworksTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/vpn/BootReceiver.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Failover.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/FailoverTest.kt`.
- Примечание: Смена сети, доверенные Wi-Fi, запуск после перезагрузки и переключение на запасной сервер реализованы и покрыты тестами логики. Переходы Wi-Fi ↔ мобильная сеть, портал авторизации, Doze, нехватка памяти на устройствах не проверялись.

> - Отдельно тестировать переход Wi-Fi ↔ mobile data, captive portal, потерю сети, смену IP, DNS failure, sleep/wake, Doze, low-memory и reboot.

### REQ-CLIENT-0024 — `PASS`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.2. Подключение и стабильность (строка 2176). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Verify.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/VerifyTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/vpn/ClientVpnService.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/ui/home/VpnViewModelTest.kt`; `scripts/mobile/client-vpn-e2e.sh`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/ExternalIp.kt`.

> - Не показывать connected до подтверждения работающего tunnel/data path.

### REQ-CLIENT-0025 — `PARTIAL`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.2. Подключение и стабильность (строка 2177). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/vpn/ClientVpnService.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/vpn/Session.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/vpn/SessionTest.kt`.
- Примечание: Остановка закрывает туннель, ядро и потоки, обрабатывается отзыв разрешения VPN. Отсутствие «зависшей» службы на устройствах длительно не проверялось.

> - Обеспечить корректное завершение соединения, освобождение ресурсов и защиту от zombie service.

### REQ-CLIENT-0026 — `PASS`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.2. Подключение и стабильность (строка 2178). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Redact.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/LogZip.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/RedactTest.kt`; `docs/ru/new/CLIENT_PRIVACY.md`.
- Примечание: Redact скрывает ссылки серверов, внешние адреса, UUID за исключением первых четырёх знаков, пароли, токены и данные авторизации Basic и Bearer. Кнопки копирования и экспорта используют общую очистку. RedactTest проверяет одинарные и двойные кавычки, обрезанные и полные записи на границе чтения для текста и ZIP, а также общий лимит текстовой выгрузки. Проверка на физическом телефоне остаётся открытой.

> - Реализовать диагностический экспорт без секретов и персональных данных по умолчанию.

### REQ-CLIENT-0027 — `PASS`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.3. Приватность и разрешения (строка 2182). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/SettingsScreens.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/MainActivity.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/Dialogs.kt`; `apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt`; `apps/vpn-client/android/app/src/main/AndroidManifest.xml`; `tests/test_requirement_batch_client_ops.py`; `.github/workflows/android-client.yml`; `docs/ru/new/CLIENT_PRIVACY.md`.
- Примечание: Перед системным подтверждением открывается объяснение доступа к локальному VPN на RU, EN и UK. Назначение, отмена и повторное создание экрана проверены в 49960715383 на cbc3d75702c9d1d62556ed4cd0c5c8a4144fe7df. В JUnit 30 из 30 тестов. Режим «Только прокси» отработал в том же прогоне без общесистемного туннеля. Памятка описывает все разрешения манифеста и локальное управление из других приложений. Проверка сверяет перечень с AndroidManifest.xml.

> - Объяснять назначение VPN permission, локального VPN API, уведомлений и иных разрешений.

### REQ-CLIENT-0028 — `PASS`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.3. Приватность и разрешения (строка 2183). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `docs/ru/new/CLIENT_PRIVACY.md`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/TrafficHistory.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Settings.kt`.
- Примечание: История трафика — только объём по дням (последние 90 дат-записей, без календарного TTL при простое, без адресов) для экрана статистики; журнал сети выключен по умолчанию и включается человеком; всё хранится только на устройстве, аналитики и отчётов о сбоях нет. Описано в docs/ru/new/CLIENT_PRIVACY.md по коду. Сетевой трафик клиента снифером на телефоне не записывали.

> - Не собирать историю трафика, содержимое пакетов или browsing history без необходимости и явного основания.

### REQ-CLIENT-0029 — `PASS`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.3. Приватность и разрешения (строка 2184). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/LogZip.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/data/Store.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/ApkCheck.kt`.
- Примечание: Журналы уходят из приложения только кнопкой «поделиться»; библиотек аналитики и отчётов о сбоях в сборке нет. Серверу подписки по умолчанию передаётся идентификатор устройства (заголовок x-hwid) — отключается в настройках.

> - Не передавать диагностические данные без согласия пользователя.

### REQ-CLIENT-0030 — `PASS`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.3. Приватность и разрешения (строка 2185). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `docs/ru/new/CLIENT_PRIVACY.md`.
- Примечание: В docs/ru/new/CLIENT_PRIVACY.md («Что клиент не обещает») прямо сказано: VPN не даёт анонимности, не обходит любые блокировки и не защищает от вредоносных программ на телефоне. В текстах клиента таких обещаний нет.

> - Документировать, что VPN не гарантирует анонимность, защиту от всех угроз или обход всех блокировок.

### REQ-CLIENT-0031 — `PASS`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.3. Приватность и разрешения (строка 2186). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/AppLock.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/AppLockTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/MainActivity.kt`.

> - PIN/биометрия защищают интерфейс и локальные действия, но не должны неожиданно останавливать активный VPN tunnel.

### REQ-CLIENT-0032 — `PARTIAL`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.3. Приватность и разрешения (строка 2187). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/data/Vault.kt`; `apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/data/VaultTest.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/data/VaultFailureTest.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/data/Store.kt`; `docs/SECURITY_BASELINE.md`; `docs/PRIVACY_DATA_MAP.md`; `docs/ru/new/CLIENT_PRIVACY.md`.
- Примечание: Профили и пароль локального прокси шифруются Android Keystore AES-256-GCM; прежний открытый текст переносится, если seal успешен. seal больше не возвращает открытый текст: при отказе запись не выполняется, прежние байты остаются. Ошибка open не становится пустым списком профилей и не создаёт новые учётные данные прокси. add/replace/remove/settings/backup/newProxyCredentials не перезаписывают хранилище после неуспешного чтения; restore сначала шифрует оба значения. Boot, jobs, NetworkReceiver, виджет и failover не останавливают уже работающий VPN из-за этой ошибки. Регрессии отказа seal/open, порчи, миграции, CRUD и backup/restore есть в VaultFailureTest; это не проверка физического телефона. Geek Mode, история трафика и сетевой журнал по-прежнему вне Vault, поэтому статус остаётся PARTIAL.

> - Секреты профилей хранить в защищённом хранилище платформы, где это применимо.

### REQ-CLIENT-0033 — `NOT_IMPLEMENTED`

- Источник: Часть IV → 25. VPN-клиент — расширенные требования → 25.4. Производительность (строка 2191). Продукт: Клиент.
- Платформы: Android client.
- Доказательство: `docs/ru/new/ANDROID_CLIENT_APP.md`.
- Примечание: Замеров холодного и тёплого запуска, времени подключения, процессора, памяти, батареи и доли сессий без сбоев нет; численных улучшений проект не заявляет. Нужны устройства (O12).

> Измерять cold start, warm start, connect time, reconnect time, CPU, RAM, battery impact, app size, crash-free sessions и throughput на сопоставимых тестовых условиях. Не заявлять численные улучшения без baseline и повторяемых измерений.


## Магазин, кабинет, Telegram

### REQ-SHOP-0001 — `PASS`

- Источник: Часть I → Products → VPN Shop by Corgi Lucy (строка 152). Продукт: Магазин.
- Доказательство: `docs/architecture/SYSTEM_OVERVIEW.md`; `apps/vpn-shop`; `tests/test_product_ids.py`.
- Примечание: 01.12.2026. Идентификатор vpn-shop записан в docs/architecture/SYSTEM_OVERVIEW.md и совпадает с каталогом apps/vpn-shop. Это только идентификатор продукта, не объём магазина из REQ-SHOP-0002.

> `id` = `vpn-shop`

### REQ-SHOP-0002 — `PARTIAL`

- Источник: Часть I → Products → VPN Shop by Corgi Lucy → Scope (строка 156). Продукт: Магазин.
- Доказательство: `docs/architecture/SYSTEM_OVERVIEW.md`; `docs/architecture/API_CATALOG.md`; `tests/test_e2e_v2.py`; `tests/test_behaviour_store_and_webhooks.py`.
- Примечание: Все перечисленные части есть и работают через один API. Построчной сверки каждой части с требованиями её раздела не было; на настоящем сервере не проверено.

> Backend; API; Telegram Bot; Telegram Mini App; кабинет; регистрация; авторизация; тарифы; подписки; платежи; Remnawave; VPN-ноды; статистика; пользователи; уведомления; поддержка; аналитика; автоматизация.

### REQ-SHOP-0003 — `PASS`

- Источник: Часть I → Products → VPN Shop by Corgi Lucy → Lucy Max (строка 159). Продукт: Магазин.
- Доказательство: `services/backend/app/lucy_plans.py`; `tests/test_cabinet_stage8.py`; `apps/lucy-admin/web/src/lucy-plans.tsx`.

> `devices` = `2`; `traffic` = `unlimited`

### REQ-SHOP-0004 — `PASS`

- Источник: Часть I → Products → VPN Shop by Corgi Lucy → Lucy Ultra (строки 162–164). Продукт: Магазин.
- Доказательство: `services/backend/app/lucy_plans.py`; `tests/test_cabinet_stage8.py`; `apps/lucy-admin/web/src/lucy-plans.tsx`.

> `devices` = `4`; `traffic` = `unlimited`
> Визуально и коммерчески выгоднее Lucy Max.

### REQ-SHOP-0005 — `PASS`

- Источник: Часть I → Products → VPN Shop by Corgi Lucy → Lucy Mini — Test (строки 167–169). Продукт: Магазин.
- Доказательство: `services/backend/app/lucy_plans.py`; `tests/test_cabinet_stage8.py`; `apps/lucy-admin/web/src/lucy-plans.tsx`.

> `duration` = `3 days`; `devices` = `1`
> Для тестирования сервиса.

### REQ-SHOP-0006 — `PASS`

- Источник: Часть I → Products → VPN Shop by Corgi Lucy → Rule (строка 173). Продукт: Магазин.
- Доказательство: `services/backend/app/lucy_plans.py`; `apps/lucy-admin/web/src/lucy-plans.tsx`; `docs/BRAND_COPY.md`.
- Примечание: Цены задаёт только владелец в панели; код и тексты цен не содержат и не меняют.

> Не менять цены и коммерческие условия без обоснования и разрешения.

### REQ-SHOP-0007 — `PARTIAL`

- Источник: Часть I → Products → VPN Shop by Corgi Lucy → Authentication (строка 177). Продукт: Магазин.
- Доказательство: `services/backend/app/auth_api.py`; `tests/test_behaviour_auth.py`; `tests/test_audit_v2009_runtime.py`; `tests/test_account_actions.py`.
- Примечание: Вход по почте, через VK и Яндекс реализован и покрыт тестами на подделку и захват учётной записи. С настоящими ключами OAuth не проверено: ключей нет.

> Email; VK; Yandex — если безопасно и технически подтверждено.

### REQ-SHOP-0008 — `PARTIAL`

- Источник: Часть I → Products → VPN Shop by Corgi Lucy → Telegram (строка 181). Продукт: Магазин.
- Доказательство: `services/backend/app/bot.py`; `tests/test_bot_api_rules.py`; `tests/test_bot_texts.py`; `tests/test_bot_banners.py`; `tests/live/test_telegram_live.py`; `tests/test_telegram_bot.py`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: Подтверждена связь настоящего тестового бота с API, изменение и чтение команд. Исправлен опрос очереди на SQLite, проверено разделение заданий в PostgreSQL. Сквозной путь пользователя от команды до оплаченной подписки в реальном Telegram ещё не подтверждён.

> Проверить и исправить ранее сообщавшуюся проблему неработающего Telegram Bot. Проверить команды, меню, регистрацию, покупку, продление, оплату, выдачу подписки, уведомления, поддержку, Mini App, webhook, ошибки и восстановление после перезапуска.

### REQ-SHOP-0009 — `PARTIAL`

- Источник: Часть I → User Cabinet Telegram → Features (строка 694). Продукт: Магазин.
- Доказательство: `services/backend/app/customer_api.py`; `services/backend/app/account_sync.py`; `tests/test_account_sync.py`; `tests/test_multiple_subscriptions.py`; `tests/test_subscription_portal.py`; `services/backend/app/smart_cart.py`; `tests/test_reconciliation.py`; `apps/user-cabinet/src/insights.tsx`; `apps/user-cabinet/src/workspace.tsx`; `apps/user-cabinet/src/cabinet-texts.test.tsx`; `apps/lucy-admin/web/e2e/cabinet-design.spec.ts`; `apps/user-cabinet/src/workspace.test.tsx`; `apps/user-cabinet/src/main.tsx`; `services/backend/app/payment_platform_api.py`; `services/backend/app/notifications_status_api.py`; `tests/test_account_merge.py`.
- Примечание: Кабинет даёт вход, профиль, устройства, покупку, продление, подписку, QR, поддержку, уведомления и историю платежей. На стенде SQLite и PostgreSQL проверены сохранённая цена и восстановление результата списания. В Chromium на тестовых ответах проверены раздельные статусы оплаты и выдачи VPN, переход к точной строке истории после перезагрузки и отсутствие повторной оплаты. После обрыва запроса кабинет повторно загружает историю, сохраняет чеки и возвращает фокус на выбранную строку. На стенде Chromium с PostgreSQL проверено скачивание PDF для самой ранней из 51 тестовой покупки после обрыва, без запроса повторной оплаты. В Chromium с PostgreSQL проверены объединение двух тестовых аккаунтов, доступ ко всем 102 уведомлениям, сохранение отметки после перезагрузки и отказ старой сессии. Ещё нужны сверка всех экранов и сквозное подтверждение выдачи доступа через действующие интеграции.

> Регистрация; вход; профиль; устройства; покупка; продление; подписка; срок; тариф; трафик; конфигурация; QR; инструкции; поддержка; уведомления; история платежей.

### REQ-SHOP-0010 — `PARTIAL`

- Источник: Часть I → User Cabinet Telegram → Auth (строка 698). Продукт: Магазин.
- Доказательство: `services/backend/app/auth_api.py`; `tests/test_behaviour_auth.py`; `tests/test_audit_v2009_runtime.py`; `tests/test_account_actions.py`.
- Примечание: Вход по почте, через VK и Яндекс реализован и покрыт тестами на подделку и захват учётной записи. С настоящими ключами OAuth не проверено: ключей нет.

> Email; VK; Yandex при безопасной реализации.

### REQ-SHOP-0011 — `PASS`

- Источник: Часть I → User Cabinet Telegram → Mini App (строка 702). Продукт: Магазин.
- Доказательство: `docs/architecture/API_CATALOG.md`; `services/backend/app/account_sync.py`; `tests/test_account_sync.py`; `tests/test_single_business_logic.py`.

> Использовать общий API, не дублировать бизнес-логику.

### REQ-SHOP-0012 — `PASS`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.1. Жизненный цикл пользователя (строка 2197). Продукт: Магазин.
- Доказательство: `services/backend/app/models.py`; `services/backend/app/account_merge.py`; `tests/test_account_merge.py`; `docs/architecture/CONTEXT_MAP.md`; `services/backend/app/payment_platform_api.py`; `tests/test_reconciliation.py`; `services/backend/app/notifications_status_api.py`; `services/backend/app/push.py`; `services/backend/alembic/versions/0096_account_push_preferences.py`; `services/backend/app/account_sync.py`; `tests/test_account_sync.py`; `tests/test_push.py`; `apps/user-cabinet/src/workspace.tsx`; `apps/user-cabinet/src/workspace.test.tsx`; `apps/lucy-admin/web/e2e/cabinet-design.spec.ts`; `docs/ru/ACCOUNT_MERGE_CURRENT.md`.
- Примечание: Платежи, заказы, подписки, способы входа, устройства и обращения связаны с учётной записью. Квитанция PaymentInvoice связана с платежом по уникальному payment_id. Проверены доступ владельца, отказ для чужой и неоплаченной покупки и единый номер квитанции у трёх параллельных загрузок в PostgreSQL. После объединения аккаунтов та же квитанция доступна целевой учётной записи, а исходная больше не может её скачать. Проверено на SQLite и PostgreSQL. Проверены перенос уведомлений с сохранением первого прочтения, отказ при конфликте, отзыв push-регистраций завершённых сессий и пропуск ожидающих отправок с сохранением истории доставки. Профиль, способы входа и ключи доступа связаны с основным аккаунтом. При объединении у устройства VPN, подписки, заказа и платежа сохраняется единый владелец, номер квитанции прежний. Проверены оба значения общей настройки push и сохранение времени её включения. В Chromium с PostgreSQL два независимых сеанса кабинета и Mini App синхронизируют настройку без перезагрузки истории. Проверка касается модели данных и управления настройкой. Доставка через FCM и APNs на физические устройства в эту проверку не входит.

> - Единая модель account, profile, credentials, linked identities, devices, subscriptions, orders, payments, invoices, support tickets и notification preferences.

### REQ-SHOP-0013 — `PARTIAL`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.1. Жизненный цикл пользователя (строка 2198). Продукт: Магазин.
- Доказательство: `services/backend/app/account_merge.py`; `tests/test_account_merge.py`; `tests/test_audit_v2009_runtime.py`; `tests/test_behaviour_auth.py`; `services/backend/app/customer_api.py`; `apps/user-cabinet/src/workspace.tsx`; `apps/user-cabinet/src/workspace.test.tsx`; `services/backend/app/auth_api.py`; `services/backend/app/cabinet_api.py`.
- Примечание: Кабинет и Mini App позволяют отключить основную привязку VK, Яндекса или Telegram и отдельно выбрать сохранённую после объединения привязку любого из четырёх типов. Нужны подтверждённая основная почта и текущий пароль. Основную почту можно заменить подтверждённым сохранённым адресом с тем же паролем. Для VK и Яндекса есть сценарии повторного входа с тестовыми ответами провайдеров. Проверка полного цикла привязки и повторного входа через внешних провайдеров остаётся открытой.

> - Поддерживать безопасную привязку/отвязку email, VK, Yandex и Telegram identity.

### REQ-SHOP-0014 — `PASS`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.1. Жизненный цикл пользователя (строка 2199). Продукт: Магазин.
- Доказательство: `tests/test_audit_v2009_runtime.py`; `tests/test_account_merge.py`; `tests/test_behaviour_auth.py`; `services/backend/app/account_merge.py`.

> - Защитить account linking от takeover и подмены identity.

### REQ-SHOP-0015 — `PASS`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.1. Жизненный цикл пользователя (строка 2200). Продукт: Магазин.
- Доказательство: `services/backend/app/account_actions.py`; `tests/test_account_actions.py`; `tests/test_behaviour_auth.py`; `tests/test_login_fallback_reset.py`.

> - Реализовать восстановление доступа, смену пароля, logout all sessions, revoke sessions и подтверждение критичных действий.

### REQ-SHOP-0016 — `PASS`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.1. Жизненный цикл пользователя (строка 2201). Продукт: Магазин.
- Доказательство: `services/backend/app/account_actions.py`; `tests/test_account_actions.py`.

> - Не раскрывать существование аккаунта в ответах восстановления пароля.

### REQ-SHOP-0017 — `PARTIAL`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.1. Жизненный цикл пользователя (строка 2202). Продукт: Магазин.
- Доказательство: `apps/user-cabinet/src/my-data.test.tsx`; `apps/user-cabinet/src/my-data.tsx`; `services/backend/app/legal_texts.py`; `services/backend/app/operations_api.py`; `tests/test_matrix_privacy.py`; `tests/test_multiple_subscriptions.py`; `docs/PRIVACY_DATA_MAP.md`; `services/backend/app/main.py`.
- Примечание: GET /api/me/privacy/export и DELETE /api/me/privacy/account существуют; #355 добавил кнопки кабинета и подтверждение. Выгрузка включает собственные идентификаторы входа и метаданные сессий (IP, User-Agent и даты, включая истёкшие и отозванные), без jti_hash и других учётных секретов. support_messages содержит id; support_attachments — метаданные отправленных файлов собственного обращения и своих черновиков, связь с сообщением и download_path на существующий защищённый маршрут. Байты вложений не встраиваются в JSON: каждый файл скачивается отдельно с авторизацией и no-store; чужие файлы и черновики оператора не выдаются. Регрессии tests/test_matrix_privacy.py проверяют изоляцию владельцев, запрет секретов и HTTP-скачивание. Свежий CI этой правки требуется отдельно. Полный PASS не доказан: не сверены остальные категории и внешние системы; анонимизация сохраняет тексты SupportTicket/SupportMessage, финансовую историю, аудит и старые копии. Политика хранения, полнота экспорта/очистки и законные сроки ещё не установлены/не подтверждены. Карта данных и границы документированы в docs/PRIVACY_DATA_MAP.md.

> - Предусмотреть удаление/экспорт данных в пределах применимого законодательства и политики сервиса.

### REQ-SHOP-0018 — `PARTIAL`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.2. Подписки и entitlement (строка 2206). Продукт: Магазин.
- Доказательство: `services/backend/app/models.py`; `services/backend/app/subscription_commerce.py`; `tests/test_subscription_commerce.py`; `docs/architecture/DATA_FLOW.md`.
- Примечание: Тариф, заказ, платёж и подписка — разные записи; настройка VPN живёт в панели. Отдельной сущности права на услугу (entitlement) нет: её роль выполняет подписка.

> - Разделить тарифный план, заказ, платёж, entitlement, активную подписку и техническую конфигурацию VPN.

### REQ-SHOP-0019 — `PARTIAL`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.2. Подписки и entitlement (строка 2207). Продукт: Магазин.
- Доказательство: `services/backend/app/account_sync.py`; `tests/test_account_sync.py`; `services/backend/app/rw_drift.py`.
- Примечание: Состояние подписки для всех клиентов отдаёт один маршрут синхронизации; срок и лимиты исполняет панель. Сверки подписок магазина с панелью нет.

> - Определить единственный авторитетный источник состояния подписки.

### REQ-SHOP-0020 — `PARTIAL`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.2. Подписки и entitlement (строка 2208). Продукт: Магазин.
- Доказательство: `services/backend/app/grace_access.py`; `services/backend/app/subscription_freeze.py`; `tests/test_behaviour_refund_revoke.py`; `tests/test_behaviour_webhooks_refunded.py`; `tests/test_reconciliation.py`; `tests/test_freeze_dunning.py::test_planned_thaw_retries_only_the_failed_subscription`; `tests/test_freeze_dunning.py::test_planned_thaw_never_ends_a_newer_pause`; `tests/test_freeze_dunning.py::test_planned_thaw_skips_subscription_locked_by_cabinet`; `tests/test_freeze_dunning.py::test_admin_thaw_rechecks_cached_state_after_customer_resumes`; `apps/user-cabinet/src/workspace.tsx`; `apps/user-cabinet/src/workspace.test.tsx`; `tests/test_freeze_dunning.py::test_bot_and_cabinet_share_pause_budget_across_subscriptions`; `tests/test_freeze_dunning.py::test_zero_minimum_remaining_days_still_requires_unexpired_access`.
- Примечание: Ожидание оплаты, активная, льготный период, истёкшая, замороженная и возвращённая подписки обрабатываются. На SQLite и PostgreSQL проверены возобновление после ошибки панели и защита новой паузы от старой записи. На PostgreSQL фоновая задача пропускает подписку, которую меняет кабинет. Кабинет запрашивает паузу и DNS-фильтр по ID открытой подписки. Если ответ относится к другой подписке, кнопки скрыты. В PostgreSQL одновременные запросы из бота и кабинета на разные подписки одного аккаунта соблюдают общий лимит пауз и дней за 365 дней. При нулевом минимальном остатке истёкшую подписку поставить на паузу нельзя. Состояния past_due, chargeback и migration отдельно не выделены.

> - Обработать pending, active, grace period, past_due, expired, canceled, suspended, refunded, chargeback и migration states.

### REQ-SHOP-0021 — `PASS`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.2. Подписки и entitlement (строка 2209). Продукт: Магазин.
- Доказательство: `tests/test_behaviour_store_and_webhooks.py`; `tests/test_behaviour_fulfil_locks.py`; `tests/test_subscription_commerce.py`; `docs/architecture/DATA_FLOW.md`.

> - Синхронизировать entitlement после подтверждённого платежа; повторный webhook не должен создавать повторную подписку или повторное начисление.

### REQ-SHOP-0022 — `PASS`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.2. Подписки и entitlement (строка 2210). Продукт: Магазин.
- Доказательство: `apps/user-cabinet/src/dates.test.tsx`; `apps/user-cabinet/src/dates.ts`; `tests/admin-safe.test.mjs`; `tests/test_multiple_subscriptions.py`; `tests/test_renewal_readiness.py`; `tests/test_subscription_commerce.py`.
- Примечание: Продление до и после окончания и смена тарифа с пересчётом покрыты тестами; сервер считает сроки в UTC. С v28.159.0 исправлен показ времени: API отдаёт UTC без указания пояса, а кабинет, Mini App и веб-панель читали такое время как местное (в Москве срок подписки и счётчик дней были сдвинуты на 3 часа). Теперь все времена сервера разбираются одной функцией serverDate; тесты гоняются в поясах Москвы, Лос-Анджелеса, Владивостока и UTC, а проверка в CI не даёт показать время сервера в панели в обход неё.

> - Правильно обрабатывать timezone, даты окончания, продление до окончания, продление после окончания и смену тарифов.

### REQ-SHOP-0023 — `PASS`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.2. Подписки и entitlement (строка 2211). Продукт: Магазин.
- Доказательство: `services/backend/app/lucy_plans.py`; `services/backend/app/remnawave.py`; `tests/test_remnawave_contract.py`; `tests/test_cabinet_stage8.py`; `services/backend/app/subscription_commerce.py`; `tests/test_subscription_commerce.py`; `scripts/ci/remnawave-live.sh`.
- Примечание: На стенде Remnawave 3.4.11 магазин оформил покупку и возврат тестовых тарифов через штатную выдачу. Чтение из панели и из каталога кабинета подтвердило оба перехода: 2 → 4 → 2 и 2 → настройка панели по умолчанию → 2. Проверен коммит 31af8b2fb10a27b004787aadbf856bbfbdd8a1c4, задание panel 149817558279: 14 тестов прошли. При пополнении трафика магазин сохраняет политику устройств.

> - Изменение числа устройств должно отражаться в Remnawave и пользовательском кабинете согласованно.

### REQ-SHOP-0024 — `PARTIAL`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.2. Подписки и entitlement (строка 2212). Продукт: Магазин.
- Доказательство: `tests/test_behaviour_fulfil_locks.py`; `tests/test_e2e_journeys.py`; `services/backend/app/remnawave.py`; `tests/test_subscription_commerce.py`.
- Примечание: Выдача повторяется ограниченное число раз, оплаченный заказ не теряется, есть предохранитель запросов к панели. Отдельной очереди исходящих операций (outbox) нет.

> - При частичной недоступности Remnawave применять retry/outbox и reconciliation, а не терять оплаченный заказ.

### REQ-SHOP-0025 — `PASS`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.3. Telegram Bot и Mini App (строка 2216). Продукт: Магазин.
- Доказательство: `services/backend/app/bot.py`; `services/backend/app/bot_polling.py`; `tests/test_bot_api_rules.py`; `tests/test_telegram_bot.py`; `tests/test_telegram_bot.py::test_polling_replays_and_timeout_over_http`; `tests/live/test_telegram_live.py`; `docs/architecture/EVENT_CATALOG.md`.
- Примечание: В режиме long polling входящего webhook нет. Старый webhook удаляется с сохранением очереди до начала опроса. На локальном HTTP-сервере с SQLite и PostgreSQL проверены повторы внутри ответа и между запросами, перестановка ID, запоздалое событие, тайм-аут и HTTP 429. Семь записей дали четыре ответа и четыре учтённых обновления. После остановки опроса тест повторно открывает соединение и считывает сохранённый счётчик. Для SQLite используется отдельный временный файл. Проверены retry_after, ограничение повторов рассылки и отсутствие повторной отправки после тайм-аута чтения. Окно из 4096 ID действует в пределах сессии. Идемпотентность отдельных команд учитывается в REQ-SHOP-0026.

> - Проверить webhook secret token, обработку update ID, повторов, out-of-order events, timeout и Telegram API rate limits.

### REQ-SHOP-0026 — `PARTIAL`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.3. Telegram Bot и Mini App (строка 2217). Продукт: Магазин.
- Доказательство: `services/backend/app/bot.py`; `tests/test_bot_api_rules.py`; `services/backend/app/status_page.py`; `tests/test_status_and_regional_pricing.py`; `services/backend/app/telegram_callbacks.py`; `tests/test_status_and_regional_pricing.py::test_old_status_callback_cannot_undo_a_cabinet_change`; `services/backend/app/feedback.py`; `tests/test_feedback_digest_cohorts.py`; `services/backend/alembic/versions/0097_feedback_callback_receipts.py`; `tests/test_freeze_dunning.py::test_replayed_freeze_button_preserves_later_cabinet_choice`; `tests/test_filter_geo_ripe.py::test_replayed_filter_button_preserves_later_cabinet_choice`; `tests/test_filter_geo_ripe.py::test_filter_callback_can_retry_panel_error`; `tests/test_freeze_dunning.py::test_rejected_pause_does_not_run_on_redelivery`; `tests/test_freeze_dunning.py::test_pause_redelivery_after_temporary_panel_error`; `tests/test_filter_geo_ripe.py::test_rejected_filter_requires_a_new_click`.
- Примечание: На SQLite и PostgreSQL проверены оценки поддержки и NPS, оповещения о сбоях, заморозка и возобновление подписки, смена и отключение DNS-фильтра. Повтор обработанного нажатия после изменения в кабинете не отменяет новый выбор. Повтор не меняет срок и лимит заморозок, не дублирует запись в журнале или обращение к панели. Новое нажатие с другим ID доступно. При откате транзакции возможна повторная обработка. Одновременная доставка после ошибки панели проверена на PostgreSQL. Отклонённая кнопка паузы не срабатывает после оплаты или появления основной подписки. При временной ошибке панели до применения изменений тот же запрос можно повторить. Отклонённый выбор фильтра не применяется после смены статуса подписки, выхода из семьи, появления основной подписки или включения режима в настройках магазина. Остальные команды и первое поступление разных нажатий вне порядка требуют отдельной проверки.

> - Поддерживать идемпотентную обработку команд и callback queries.

### REQ-SHOP-0027 — `PASS`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.3. Telegram Bot и Mini App (строка 2218). Продукт: Магазин.
- Доказательство: `tests/test_behaviour_store_and_webhooks.py`; `docs/architecture/DATA_FLOW.md`; `tests/test_e2e_v2.py`.

> - Не выполнять финансовую операцию только по данным клиента или тексту callback.

### REQ-SHOP-0028 — `PASS`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.3. Telegram Bot и Mini App (строка 2219). Продукт: Магазин.
- Доказательство: `services/backend/app/auth_api.py`; `tests/test_behaviour_auth.py`.

> - Проверять Telegram Mini App `initData` на сервере, timestamp и подпись; не доверять присланному `user` JSON без валидации.

### REQ-SHOP-0029 — `PARTIAL`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.3. Telegram Bot и Mini App (строка 2220). Продукт: Магазин.
- Доказательство: `tests/test_behaviour_csrf.py`; `tests/test_behaviour_auth.py`; `services/backend/app/auth_api.py`.
- Примечание: Точные origin, привязка сессии к устройству, срок жизни и отзыв сессии проверяются. Проверки домена и HTTPS Mini App на настоящем домене не было.

> - Проверять домен, HTTPS, allowed origins, session binding и срок жизни сессии.

### REQ-SHOP-0030 — `PARTIAL`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.3. Telegram Bot и Mini App (строка 2221). Продукт: Магазин.
- Доказательство: `tests/test_behaviour_auth.py`; `tests/test_account_sync.py`; `apps/user-cabinet/src/stickers.tsx`; `apps/lucy-admin/web/e2e/cabinet-design.spec.ts`; `apps/lucy-admin/web/e2e/miniapp-launch.ts`.
- Примечание: Повторный вход, несколько устройств и экран после оплаты покрыты. В Chromium после удаления cookie повторная авторизация Mini App возвращает прежний аккаунт и сохраняет раздел тарифов. Закрытие и повторное открытие Mini App на телефоне не проверены.

> - Корректно обрабатывать повторный вход, несколько устройств, закрытие Mini App и возврат после оплаты.

### REQ-SHOP-0031 — `PARTIAL`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.3. Telegram Bot и Mini App (строка 2222). Продукт: Магазин.
- Доказательство: `services/backend/app/bot_texts.py`; `apps/user-cabinet/src/i18n.tsx`; `tests/test_bot_texts.py`; `tests/test_critical_startup_and_i18n.py`; `packages/localization/user.json`; `apps/user-cabinet/src/subscription-commerce.test.tsx`; `apps/user-cabinet/src/subscription-profiles.test.tsx`; `apps/user-cabinet/src/filter.test.tsx`; `apps/lucy-admin/web/e2e/cabinet-design.spec.ts`; `tests/test_bot_texts.py::test_filter_menu_uses_customer_language`; `tests/test_bot_texts.py::test_filter_rejects_empty_action_without_disabling_kids_mode`; `tests/test_bot_texts.py::test_freeze_command_and_buttons_explain_limits_in_the_customers_language`; `docs/ru/new/TELEGRAM_GUIDE.md`; `tests/test_freeze_dunning.py::test_planned_thaw_notice_uses_shop_language_without_a_telegram_update`.
- Примечание: На RU, EN и UK проверены выбор и переименование подписки, лимит устройств, расчёт доплаты, история заказа и ошибки кошелька. Дополнительно проверены фильтр подписки, ручное копирование при отказе буфера и сообщение о требованиях WebAuthn. Копирование и вход проверены с эмуляцией отказа в браузере. В Telegram проверены названия режимов DNS-фильтра, выбранный режим и кнопки /filter на трёх языках. Проверены ошибки при пустом действии, неактивной подписке и тайм-ауте панели. На трёх языках проверены отказ для неоплаченной подписки и допустимый диапазон дней в /freeze. Язык уведомления о плановом возобновлении берётся из настроек магазина. Остаётся проверить полноту перевода остальных экранов и кнопок, включая Telegram.

> - Все тексты и кнопки локализовать RU/EN/UK.

### REQ-SHOP-0032 — `PASS`

- Источник: Часть IV → 26. VPN Shop, пользовательский кабинет и Telegram — расширение → 26.3. Telegram Bot и Mini App (строка 2223). Продукт: Магазин.
- Доказательство: `tests/test_e2e_v2.py::test_telegram_start_to_support_and_renewal`; `tests/test_e2e_journeys.py`; `services/backend/app/bot.py`; `services/backend/app/auth_api.py`; `services/backend/app/payments_api.py`; `services/backend/app/customer_ops_api.py`; `services/backend/app/staging_e2e_api.py`.
- Примечание: Один сценарий проходит от /start и входа в Mini App до выбора тарифа, оплаты, выдачи ссылки, обращения в поддержку и продления той же подписки. Повторные уведомления об оплате не добавляют лишний срок. Проверены обработчик бота и маршруты магазина с PostgreSQL и Redis. Telegram, ЮKassa и Remnawave заменены тестовыми ответами. Работа с внешними сервисами проверяется отдельно.

> - Создать E2E сценарии: start → register/login → choose tariff → create order → payment → entitlement → subscription/config → support → renewal.


## Бренд и тексты

### REQ-BRAND-0001 — `PASS`

- Источник: Часть I → Completeness Supplement → Vpn Shop Brand And Customer Content → Brand Name (строка 1221). Продукт: Магазин.
- Доказательство: `docs/BRAND_COPY.md`; `services/backend/app/brand_copy.py`; `tests/test_brand_copy.py`; `services/backend/app/main.py`; `apps/user-cabinet/src/main.tsx`; `apps/lucy-admin/web/e2e/shop-brand-copy.spec.ts`; `apps/user-cabinet/src/style.css`.
- Примечание: Основной заголовок кабинета отображается от 481 пикселя. Значение для русского языка совпадает с исходным названием и прежним полем title.

> Корги Люси — Свободный интернет без лишнего Гав.

### REQ-BRAND-0002 — `PASS`

- Источник: Часть I → Completeness Supplement → Vpn Shop Brand And Customer Content → Brand Variants (строка 1225). Продукт: Магазин.
- Доказательство: `docs/BRAND_COPY.md`; `services/backend/app/brand_copy.py`; `tests/test_brand_copy.py`; `services/backend/app/main.py`; `apps/user-cabinet/src/main.tsx`; `apps/lucy-admin/web/e2e/shop-brand-copy.spec.ts`; `apps/user-cabinet/src/style.css`.
- Примечание: Короткий вариант действует до 480 пикселей включительно, тёплый в Mini App. Проверены обе стороны границы и отдельная сборка Mini App.

> Корги Люси — «Свободный Гав!»; Корги Люси — Свободный интернет от Люси.

### REQ-BRAND-0003 — `PASS`

- Источник: Часть I → Completeness Supplement → Vpn Shop Brand And Customer Content → Tariff Copy → Max (строка 1231). Продукт: Магазин.
- Доказательство: `services/backend/app/lucy_plans.py`; `tests/test_cabinet_stage8.py`; `apps/lucy-admin/web/src/lucy-plans.tsx`.

> Lucy Max: 2 устройства, безлимитный трафик.

### REQ-BRAND-0004 — `PASS`

- Источник: Часть I → Completeness Supplement → Vpn Shop Brand And Customer Content → Tariff Copy → Ultra (строка 1235). Продукт: Магазин.
- Доказательство: `services/backend/app/lucy_plans.py`; `tests/test_cabinet_stage8.py`; `apps/lucy-admin/web/src/lucy-plans.tsx`.

> Lucy Ultra: 4 устройства, безлимитный трафик; показать очевидную выгоду относительно Max без изменения цены/условий без разрешения.

### REQ-BRAND-0005 — `PASS`

- Источник: Часть I → Completeness Supplement → Vpn Shop Brand And Customer Content → Tariff Copy → Mini (строка 1239). Продукт: Магазин.
- Доказательство: `services/backend/app/lucy_plans.py`; `tests/test_cabinet_stage8.py`; `apps/lucy-admin/web/src/lucy-plans.tsx`.

> Lucy Mini — Test: 3 дня, 1 устройство, тестовый тариф.

### REQ-BRAND-0006 — `PASS`

- Источник: Часть I → Completeness Supplement → Vpn Shop Brand And Customer Content → Tariff Copy → Task (строка 1243). Продукт: Магазин.
- Доказательство: `docs/BRAND_COPY.md`; `services/backend/app/lucy_plans.py`; `tests/test_brand_copy.py`; `tests/test_cabinet_stage8.py`; `apps/user-cabinet/src/plans.tsx`; `apps/user-cabinet/src/ui-accessibility.test.tsx`; `apps/lucy-admin/web/e2e/cabinet-stage8.spec.ts`.
- Примечание: В кабинете и Mini App покупатель видит отдельные карточки, общую таблицу и короткий текст. Обе production-сборки проверены в Chromium с PostgreSQL после настройки Mini, Max и Ultra через панель владельца. На ширине 390 px проверены клавиатурное раскрытие, три языка и переход к пробному периоду. Условия берутся из текущих предложений. Выгода Ultra показана только при меньшей цене за устройство за тот же срок.

> Подготовить описания каждого тарифа отдельно, единый сравнительный блок трёх тарифов и упрощённый текстовый вариант.

### REQ-BRAND-0007 — `PASS`

- Источник: Часть I → Completeness Supplement → Vpn Shop Brand And Customer Content → Service Descriptions (строка 1248). Продукт: Магазин.
- Доказательство: `.env.example`; `docs/BRAND_COPY.md`; `services/backend/app/config.py`; `services/backend/app/brand_copy.py`; `services/backend/app/main.py`; `apps/user-cabinet/src/main.tsx`; `tests/test_brand_copy.py`; `apps/lucy-admin/web/e2e/shop-brand-copy.spec.ts`.
- Примечание: Описание из SHOP_SERVICE_DESCRIPTIONS в файле .env поступает через публичный API в кабинет и Mini App. На VPS проверены переключение русского, английского и украинского языков и приоритет текста владельца для отдельного языка.

> Подготовить русское и английское описание сервиса для .env и пользовательских интерфейсов.

### REQ-BRAND-0008 — `PASS`

- Источник: Часть I → Completeness Supplement → Vpn Shop Brand And Customer Content → Maintenance Message (строка 1252). Продукт: Магазин.
- Доказательство: `.env.example`; `docs/BRAND_COPY.md`; `services/backend/app/config.py`; `services/backend/app/brand_copy.py`; `services/backend/app/main.py`; `apps/user-cabinet/src/main.tsx`; `tests/test_brand_copy.py`; `apps/lucy-admin/web/e2e/shop-brand-copy.spec.ts`; `apps/user-cabinet/src/stickers.tsx`; `services/backend/app/bot.py`; `tests/test_bot_texts.py`; `docker-compose.yml`.
- Примечание: В режиме обслуживания проверены переводы ru/en/uk из .env, ответ API 503, экран кабинета в Chromium и ответ /buy в личном чате с имитацией отправки. При MAINTENANCE_MODE=true обработчик /buy не загружает каталог. Проверены также включение из панели через запись в БД и возврат к каталогу.

> Подготовить короткое уведомление о технических работах в фирменном стиле Lucy для .env/бота/кабинета.

### REQ-BRAND-0009 — `PASS`

- Источник: Часть I → Completeness Supplement → Vpn Shop Brand And Customer Content → Payment Copy (строка 1256). Продукт: Магазин.
- Доказательство: `docs/BRAND_COPY.md`; `services/backend/app/brand_copy.py`; `services/backend/app/main.py`; `tests/test_brand_copy.py`; `apps/user-cabinet/src/main.tsx`; `apps/lucy-admin/web/e2e/shop-brand-copy.spec.ts`; `services/backend/app/config.py`; `services/backend/app/app_config.py`; `tests/test_payment_methods.py`; `apps/user-cabinet/src/yookassa-note.tsx`; `apps/user-cabinet/src/plans.tsx`; `apps/user-cabinet/src/miniapp-sections.tsx`; `services/backend/app/payment_methods.py`.
- Примечание: Сервер создаёт текст ЮKassa только для подтверждённых способов действующего магазина в RUB. Проверены четыре комбинации СБП и «Мир», срок, смена магазина, недоступность и исключение посторонних платёжных систем.

> Текст для оплаты через YooKassa с упоминанием СБП и карт платёжной системы «Мир». Не упоминать Visa/Mastercard в данном тексте. Не заявлять методы, которые фактически не включены у мерчанта.

### REQ-BRAND-0010 — `PASS`

- Источник: Часть I → Completeness Supplement → Vpn Shop Brand And Customer Content → Visual Assets → Banner Size (строка 1262). Продукт: Магазин.
- Доказательство: `scripts/bot-banners/render.py`; `tests/test_bot_banners.py`; `services/backend/app/assets/bot_banners/home.jpg`; `docs/BRAND_COPY.md`.

> 1280×640 px, соотношение 2:1.

### REQ-BRAND-0011 — `PASS`

- Источник: Часть I → Completeness Supplement → Vpn Shop Brand And Customer Content → Visual Assets → Format (строка 1266). Продукт: Магазин.
- Доказательство: `scripts/bot-banners/render.py`; `tests/test_bot_banners.py`; `services/backend/app/assets/bot_banners/home.jpg`; `docs/BRAND_COPY.md`.

> JPEG, качество 90–95%, ориентир размера файла 200 KB, без прозрачности.

### REQ-BRAND-0012 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Vpn Shop Brand And Customer Content → Visual Assets → Layout (строка 1270). Продукт: Магазин.
- Доказательство: `scripts/bot-banners/render.py`; `tests/test_bot_banners.py`; `services/backend/app/assets/bot_banners/home.jpg`.
- Примечание: Текст баннеров отступает от краёв на 80 px, шрифт уменьшается для длинных заголовков; это проверяет тест. Читаемость на экране телефона на устройстве не проверена.

> Текст не ближе 80 px от краёв; при необходимости уменьшить шрифт; проверить читаемость на мобильном экране.

### REQ-BRAND-0013 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Vpn Shop Brand And Customer Content → Visual Assets → Rule (строка 1274). Продукт: Магазин.
- Доказательство: `docs/BRAND_COPY.md`; `services/backend/app/lucy_plans.py`.
- Примечание: Правило честности записано, тексты обещают только условия тарифов. Автоматической проверки всех текстов интерфейсов на лишние обещания нет.

> Фирменные тексты и баннеры согласовать с брендингом. Не использовать ложные заявления о скорости, безопасности, доступности или безлимитности сверх фактических условий.

### REQ-BRAND-0014 — `PASS`

- Источник: Часть II → II.4. Бренд и контент (строка 1597). Продукт: Магазин.
- Доказательство: `docs/BRAND_COPY.md`; `services/backend/app/brand_copy.py`; `tests/test_brand_copy.py`; `services/backend/app/main.py`; `apps/user-cabinet/src/main.tsx`; `apps/lucy-admin/web/e2e/shop-brand-copy.spec.ts`; `apps/user-cabinet/src/style.css`.
- Примечание: Проверены единый стиль трёх вариантов, смена ru/en/uk, доступное имя и приоритет сохранённых названий. Приёмка касается текстов магазина. Публикация в магазинах приложений не оценивалась.

> - Название и стиль: «Корги Люси — Свободный интернет без лишнего Гав», «Корги Люси — Свободный Гав!», «Корги Люси — Свободный интернет от Люси».

### REQ-BRAND-0015 — `PASS`

- Источник: Часть II → II.4. Бренд и контент (строка 1598). Продукт: Магазин.
- Доказательство: `docs/BRAND_COPY.md`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/home/HomeScreen.kt`; `services/backend/app/brand_copy.py`; `services/backend/app/bot_texts.py`; `services/backend/app/main.py`; `apps/user-cabinet/src/main.tsx`; `packages/localization/user.json`; `services/backend/app/assets/mobile_strings.json`; `apps/vpn-shop/android/app/src/main/assets/l10n.json`; `apps/vpn-shop/ios/VpnShopUser/l10n.json`; `apps/vpn-shop/android/app/src/main/java/shop/remnawave/user/MainActivity.kt`; `apps/vpn-shop/ios/VpnShopUser/ContentView.swift`; `tests/test_brand_copy.py`; `apps/lucy-admin/web/e2e/shop-brand-copy.spec.ts`.
- Примечание: Фирменный слоган на русском, английском и украинском. Сверены приветствие бота, API, четыре словаря и использование строки на экранах входа Android и iOS. В Chromium проверены кабинет и Mini App с имитацией Telegram, смена языка, собственный и пустой подзаголовки. Физические устройства не проверялись.

> - Слоган: «Твой интернет. Твои правила. Твоя Люси».

### REQ-BRAND-0016 — `PASS`

- Источник: Часть II → II.4. Бренд и контент (строка 1599). Продукт: Магазин.
- Доказательство: `services/backend/app/lucy_plans.py`; `tests/test_cabinet_stage8.py`; `apps/lucy-admin/web/src/lucy-plans.tsx`.

> - Lucy Max: 2 устройства, безлимитный трафик; Lucy Ultra: 4 устройства, безлимитный трафик, выгоднее Max; Lucy Mini — Test: 3 дня, 1 устройство.

### REQ-BRAND-0017 — `PASS`

- Источник: Часть II → II.4. Бренд и контент (строка 1600). Продукт: Магазин.
- Доказательство: `docs/BRAND_COPY.md`; `services/backend/app/lucy_plans.py`; `apps/user-cabinet/src/plans.tsx`; `apps/user-cabinet/src/style.css`; `apps/user-cabinet/src/ui-accessibility.test.tsx`; `apps/lucy-admin/web/e2e/cabinet-stage8.spec.ts`.
- Примечание: В production-сборках кабинета и Mini App проверены карточки трёх тарифов, общая таблица и короткие описания. При равном сроке Max за 300 ₽ на два устройства и Ultra за 500 ₽ на четыре дали 150 и 125 ₽ за устройство. В Chromium на ширине 390 px в трёх языках проверены видимость, полужирный текст и боковая полоса у сообщения о выгоде. При вводе промокода выделение скрывается. Регрессии покрывают скидку, неоднозначный Max, разные сроки и округление.

> - Отдельные описания тарифов, единый тарифный блок и простой plain-text вариант; Ultra визуально выгоднее.

### REQ-BRAND-0018 — `PASS`

- Источник: Часть II → II.4. Бренд и контент (строка 1601). Продукт: Магазин.
- Доказательство: `.env.example`; `docs/BRAND_COPY.md`; `services/backend/app/config.py`; `services/backend/app/brand_copy.py`; `services/backend/app/main.py`; `apps/user-cabinet/src/main.tsx`; `tests/test_brand_copy.py`; `apps/lucy-admin/web/e2e/shop-brand-copy.spec.ts`; `apps/user-cabinet/src/stickers.tsx`.
- Примечание: В .env.example включены описания и короткие уведомления Люси на русском, английском и украинском. Тест с настоящим файлом .env проверяет публичную конфигурацию и ответ HTTP 503. В Chromium кабинет показывает сообщение из последнего ответа 503 на выбранном языке.

> - Короткое сообщение о технических работах для `.env` в стиле Люси; описание сервиса в `.env` на русском и английском.

### REQ-BRAND-0019 — `PASS`

- Источник: Часть II → II.4. Бренд и контент (строка 1602). Продукт: Магазин.
- Доказательство: `docs/BRAND_COPY.md`; `services/backend/app/brand_copy.py`; `services/backend/app/main.py`; `tests/test_brand_copy.py`; `apps/user-cabinet/src/main.tsx`; `apps/lucy-admin/web/e2e/shop-brand-copy.spec.ts`; `services/backend/app/config.py`; `services/backend/app/app_config.py`; `tests/test_payment_methods.py`; `apps/user-cabinet/src/yookassa-note.tsx`; `apps/user-cabinet/src/plans.tsx`; `apps/user-cabinet/src/miniapp-sections.tsx`; `services/backend/app/payment_methods.py`.
- Примечание: Тарифы и кошелёк показывают подтверждённый текст для выбранного способа. Проверены смена агента, неоднозначный маршрут, песочница, истечение подсказки и вход в Mini App. Использованы тестовые данные без реальной оплаты.

> - Для YooKassa упоминать СБП и «Мир», не упоминать Visa/Mastercard в текстах, как просил пользователь, при условии фактической доступности метода.

### REQ-BRAND-0020 — `PASS`

- Источник: Часть II → II.4. Бренд и контент (строка 1603). Продукт: Магазин.
- Доказательство: `scripts/bot-banners/render.py`; `tests/test_bot_banners.py`; `services/backend/app/assets/bot_banners/home.jpg`; `docs/BRAND_COPY.md`.

> - Telegram promo banner: 1280×640 px, 2:1, JPEG quality 90–95%, ориентир 200 KB, без прозрачности, текст отступает 80 px от краёв, уменьшенный шрифт.


## Lucy Admin

### REQ-ADMIN-0001 — `PASS`

- Источник: Часть I → Products → Lucy Admin (строка 185). Продукт: Админка.
- Доказательство: `docs/architecture/SYSTEM_OVERVIEW.md`; `apps/lucy-admin`; `tests/test_product_ids.py`.
- Примечание: 01.12.2026. Идентификатор lucy-admin записан в docs/architecture/SYSTEM_OVERVIEW.md и совпадает с каталогом apps/lucy-admin. Это только идентификатор продукта, не полнота модулей панели.

> `id` = `lucy-admin`

### REQ-ADMIN-0002 — `PARTIAL`

- Источник: Часть I → Products → Lucy Admin → Interfaces (строка 189). Продукт: Админка.
- Доказательство: `apps/lucy-admin/web/src/main.tsx`; `apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt`; `apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift`; `services/backend/app/security.py`; `tests/test_admin_route_permissions.py`; `services/backend/app/audit_seal.py`.
- Примечание: Веб-панель, приложения администратора для Android и iOS работают через один API с ролями и журналом. В приложениях 10 разделов против примерно 100 в веб-панели.

> Web Admin; Android Admin; iOS Admin; единый API; RBAC; аудит.

### REQ-ADMIN-0003 — `PARTIAL`

- Источник: Часть I → Products → Lucy Admin → Modules (строка 193). Продукт: Админка.
- Доказательство: `apps/lucy-admin/web/src/sections.ts`; `docs/ru/new/ADMIN_CONTROL_MATRIX.md`; `docs/ru/new/ADMIN_MODULES.md`; `scripts/verify-admin-matrix.py`; `apps/lucy-admin/web/src/install-hub.tsx`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`; `docs/ADMIN_MODULE_COVERAGE.md`; `tests/test_admin_module_coverage.py`; `apps/lucy-admin/web/e2e/masque-panel.spec.ts`; `services/backend/app/install_catalogue.py`; `apps/lucy-admin/web/e2e/audit-seal.spec.ts`; `tests/test_admin_route_permissions.py`.
- Примечание: Все 54 пункта сопоставлены с разделами или отмечены как неподтверждённые. MASQUE встроен в смену протокола. Hysteria 2 входит в общий план установки. Проверены поиск и разбивка на страницы журнала действий, его целостность и декларации прав маршрутов. Остаются проверка прав по ролям во всех разделах, охват снимками, согласование PR и мобильные сценарии.

> Dashboard; Users; Roles; Tariffs; Subscriptions; Payments; Payment Providers; Remnawave; VPN Nodes; Node Provisioning; MASQUE; VLESS/REALITY; Hysteria 2; Server Monitoring; Network Monitoring; Telegram Bot; Telegram Mini App; User Cabinet; VPN Client Management; Commercial App Management; Android Builds; iOS Builds; GitHub; CI/CD; Pull Requests; Releases; Docker; Installer; Database; Backup/Restore/Rollback; Updates; Security Center; Audit Logs; API Management; Notifications; Support; Localization; Documentation; System Settings; Automation Center; Autonomous Audit; Checklist Dashboard; Screenshot Coverage; Admin Feature Parity; Payment Testing; Protocol Compatibility; Infrastructure Diagnostics; Node Installation and Maintenance; Auto-selection Management; Subscription Status Page; Server Protection; Dangerous Operations; Repair and Recovery; Migration Tools.

### REQ-ADMIN-0004 — `PASS`

- Источник: Часть I → Products → Lucy Admin → Parity Document (строка 197). Продукт: Админка.
- Названные файлы: `docs/ADMIN_FEATURE_PARITY_MATRIX.md` — есть (`docs/ADMIN_FEATURE_PARITY_MATRIX.md`).
- Доказательство: `docs/ADMIN_FEATURE_PARITY_MATRIX.md`; `scripts/audit/admin_feature_parity.py`; `tests/test_admin_feature_parity.py`; `scripts/audit/run_full_audit.py`.
- Примечание: Матрица Lucy Admin доступна в отдельном документе. Генератор и отдельный регрессионный тест сверяют все административные операции каталога OpenAPI и относительные ссылки на исходники.

> docs/ADMIN_FEATURE_PARITY_MATRIX.md

### REQ-ADMIN-0005 — `PASS`

- Источник: Часть I → Products → Lucy Admin → Parity Fields (строка 201). Продукт: Админка.
- Доказательство: `docs/ADMIN_FEATURE_PARITY_MATRIX.md`; `scripts/audit/admin_feature_parity.py`; `tests/test_admin_feature_parity.py`; `docs/API_ENDPOINTS.md`; `services/backend/app/mobile_panels.py`; `tests/test_payment_methods.py`; `tests/test_admin_web_ticket.py`; `scripts/audit/run_full_audit.py`.
- Примечание: По каждой из 706 операций API приведены функция, метод и путь, источники Web / Android / iOS, статус сопоставления, тестовое свидетельство при наличии и требуемый доступ. Отдельно перечислена 31 серверная карточка. Статус требования относится к полям матрицы. Совпадение интерфейсов и производственный прогон заявляются отдельно.

> Web; Android; iOS; API; статус; функциональность; тесты; ограничения; evidence.

### REQ-ADMIN-0006 — `PARTIAL`

- Источник: Часть I → Products → Lucy Admin → Rule (строка 205). Продукт: Админка.
- Доказательство: `scripts/verify-admin-matrix.py`; `docs/ru/new/ADMIN_VERIFICATION.md`; `tests/test_admin_center.py`; `apps/lucy-admin/web/e2e/torrent-ban.spec.ts`.
- Примечание: Автоматически проверяется каждый раздел: у него есть маршруты API и тесты. Каждая отдельная кнопка автоматически не проверяется.

> Ни одна кнопка не должна быть декоративной или фиктивной.

### REQ-ADMIN-0007 — `PARTIAL`

- Источник: Часть IV → 27. Lucy Admin — расширение требований → 27.1. RBAC и аудит (строка 2229). Продукт: Админка.
- Доказательство: `services/backend/app/security.py`; `docs/ru/new/RBAC.md`; `tests/test_rbac_doc.py`; `tests/test_admin_route_permissions.py`.
- Примечание: Роли и права по разделам и действиям есть, документ сверяется с кодом тестом. Отдельных прав export и deploy для каждого ресурса нет.

> - Определить роли и permissions по ресурсам и операциям, включая read/create/update/delete/execute/export/refund/deploy.

### REQ-ADMIN-0008 — `PASS`

- Источник: Часть IV → 27. Lucy Admin — расширение требований → 27.1. RBAC и аудит (строка 2230). Продукт: Админка.
- Доказательство: `tests/test_admin_route_permissions.py`; `services/backend/app/security.py`; `tests/test_admin_center.py`.

> - Применять авторизацию на backend, а не только скрывать UI.

### REQ-ADMIN-0009 — `PARTIAL`

- Источник: Часть IV → 27. Lucy Admin — расширение требований → 27.1. RBAC и аудит (строка 2231). Продукт: Админка.
- Доказательство: `services/backend/app/security.py`; `docs/ru/new/RBAC.md`; `tests/test_admin_route_permissions.py`.
- Примечание: Роли оператора и администратора разделены, опасные права выданы только администратору. Разделения обязанностей (двое на одно действие) и прав по окружениям нет.

> - Поддерживать принцип наименьших привилегий, разделение обязанностей и доступ по окружениям.

### REQ-ADMIN-0010 — `PASS`

- Источник: Часть IV → 27. Lucy Admin — расширение требований → 27.1. RBAC и аудит (строка 2232). Продукт: Админка.
- Доказательство: `services/backend/app/admin_stepup.py`; `tests/test_admin_stepup.py`.

> - Критические операции требовать повторной аутентификации или дополнительного подтверждения в соответствии с риском.

### REQ-ADMIN-0011 — `PARTIAL`

- Источник: Часть IV → 27. Lucy Admin — расширение требований → 27.1. RBAC и аудит (строка 2233). Продукт: Админка.
- Доказательство: `services/backend/app/audit_entry.py`; `services/backend/app/main.py`; `services/backend/app/admin_api.py`; `apps/lucy-admin/web/src/control-center.tsx`; `tests/test_audit_changes.py`.
- Примечание: Смена тарифа пишет result и только изменившиеся поля в виде «было → стало». Ключи password, token, secret и похожие сохраняются как unavailable. Список журнала отдаёт result, changes и request_id, панель их показывает. Остальные действия по-прежнему пишут свободные подробности без этих полей. Отдельных столбцов в базе нет: голова миграции магазина остаётся 0094. Дополнение review 17.11.2026: составные/camelCase имена секретов (refresh_token, clientSecret, apiKey), credentials, subscription_url и access_key скрываются при записи; чтение старого структурированного diff повторяет фильтрацию и отдаёт один очищенный набор в details/changes, не переписывая запечатанную строку БД. Добавлены регрессии записи и чтения старых строк; свежий CI требуется отдельно.

> - Audit log должен содержать actor, action, resource, timestamp, result, correlation ID и безопасный diff без секретов.

### REQ-ADMIN-0012 — `PASS`

- Источник: Часть IV → 27. Lucy Admin — расширение требований → 27.1. RBAC и аудит (строка 2234). Продукт: Админка.
- Доказательство: `services/backend/app/audit_seal.py`; `tests/test_audit_seal.py`; `apps/lucy-admin/web/e2e/audit-seal.spec.ts`; `docs/AUDIT_LOG_INTEGRITY.md`; `services/backend/app/admin_api.py`.
- Примечание: Записи запечатываются каждые десять минут подписью с секретом сервера; изменённая или удалённая запись находится проверкой. Пределы защиты описаны в документе.

> - Логи аудита должны быть защищены от незаметного изменения и доступны для расследования.

### REQ-ADMIN-0013 — `PARTIAL`

- Источник: Часть IV → 27. Lucy Admin — расширение требований → 27.2. Административные списки и операции (строка 2238). Продукт: Админка.
- Доказательство: `services/backend/app/admin_api.py`; `apps/lucy-admin/web/src/control-center.tsx`; `docs/ru/new/ADMIN_CONTROL_MATRIX.md`; `apps/lucy-admin/web/e2e/audit-seal.spec.ts`.
- Примечание: Поиск, фильтры и серверная постраничная выдача есть в основных таблицах. В журнале действий проверена постраничная выдача с фильтром и клавиатурным управлением на русском и английском языках. Сохранённых представлений и предпросмотра массовых действий во всех таблицах нет; построчной сверки семи таблиц не было.

> Для таблиц Users, Nodes, Payments, Subscriptions, Orders, Tickets и Audit Logs реализовать поиск, фильтры, сортировку, пагинацию, сохранённые представления, экспорт с RBAC, bulk actions с preview, подтверждением и журналом. Обеспечить серверную пагинацию и устойчивость к большим наборам данных.

### REQ-ADMIN-0014 — `PARTIAL`

- Источник: Часть IV → 27. Lucy Admin — расширение требований → 27.3. Dashboard и мониторинг (строка 2242). Продукт: Админка.
- Доказательство: `apps/lucy-admin/web/src/control-center.tsx`; `docs/ru/new/ADMIN_CONTROL_MATRIX.md`; `apps/lucy-admin/web/src/dashboard.tsx`; `apps/lucy-admin/web/src/main.tsx`; `apps/lucy-admin/web/e2e/all-sections.spec.ts`.
- Примечание: На главной странице Lucy Admin отделены нулевые значения от отсутствующих данных, указаны источники и время получения сводки. Четыре сценария Chromium с тестовыми ответами API проверяют неполные данные, обновление, недоступность Remnawave и ошибочные счётчики. Для остальных показателей, включая отток, задержку очереди и сбои вебхуков, ещё нужна сверка с источниками и периодами.

> Показывать только реальные метрики с указанием источника, периода и времени последнего обновления: revenue, paid orders, conversion, active/expired subscriptions, churn, node health, latency, traffic, service health, payment provider health, queue lag, failed jobs, webhook failures и incidents. Не подменять отсутствующие данные нулями или фиктивными графиками.

### REQ-ADMIN-0015 — `PARTIAL`

- Источник: Часть IV → 27. Lucy Admin — расширение требований → 27.4. Операционный центр (строка 2246). Продукт: Админка.
- Доказательство: `apps/lucy-admin/web/src/control-center.tsx`; `services/backend/app/ecosystem_updates.py`; `apps/lucy-admin/web/src/ecosystem-updates.tsx`; `services/backend/app/ops_alerts.py`.
- Примечание: «Центр управления» и «Готовность» сводят сервисы, ноды, платежи, копии; обновления сведены отдельной таблицей. Состояния мобильных сборок и CI на одном экране нет.

> - Объединить статус сервисов, нод, интеграций, платежей, бота, Mini App, кабинета, мобильных сборок, backup jobs и CI/CD.

### REQ-ADMIN-0016 — `PASS`

- Источник: Часть IV → 27. Lucy Admin — расширение требований → 27.4. Операционный центр (строка 2247). Продукт: Админка.
- Доказательство: `services/backend/app/incident_workflow.py`; `services/backend/app/enterprise_api.py`; `services/backend/app/status_page.py`; `apps/lucy-admin/web/src/incidents.tsx`; `tests/test_incident_workflow.py`; `apps/lucy-admin/web/e2e/incidents.spec.ts`.
- Примечание: Для оператора доступны шесть последовательных этапов от detected до postmortem. API проверяет право ops.incidents, номер редакции и переходы. Хронология фиксирует только пройденные этапы. Сохранены закрытие прежним API и автоматическое восстановление региона. Переходы подтверждены через HTTP и веб-интерфейс.

> - Ввести incident lifecycle: detected, acknowledged, investigating, mitigated, resolved, postmortem.

### REQ-ADMIN-0017 — `PASS`

- Источник: Часть IV → 27. Lucy Admin — расширение требований → 27.4. Операционный центр (строка 2248). Продукт: Админка.
- Доказательство: `services/backend/app/models.py`; `services/backend/alembic/versions/0095_incident_workflow.py`; `services/backend/app/incident_workflow.py`; `apps/lucy-admin/web/src/incidents.tsx`; `apps/lucy-admin/web/e2e/incidents.spec.ts`; `tests/test_incident_workflow.py`; `docs/ru/modules/02-health-incidents-monitoring.md`.
- Примечание: В административной карточке отображаются ответственный, серьёзность, влияние, история с автором и временем, связанные оповещения, действия и итоговый разбор. Привязанные оповещения сохраняются после их закрытия, частные записи исключены из публичной страницы статуса. Изменения проверены в БД и в Chromium через рабочие API.

> - Показывать владельца инцидента, severity, impact, timeline, связанные alerts, действия и postmortem.

### REQ-ADMIN-0018 — `PARTIAL`

- Источник: Часть IV → 27. Lucy Admin — расширение требований → 27.4. Операционный центр (строка 2249). Продукт: Админка.
- Доказательство: `services/backend/app/rw_jobs.py`; `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`; `services/backend/app/rw_api.py`.
- Примечание: Установка и смена протокола идут задачами на сервере с ходом, журналом и откатом. Ключа идемпотентности, общего срока и правила отмены у всех опасных действий нет.

> - Опасные действия выполнять через backend jobs с idempotency key, progress, logs, timeout, cancellation policy и rollback strategy.

### REQ-ADMIN-0019 — `PARTIAL`

- Источник: Часть IV → 27. Lucy Admin — расширение требований → 27.4. Операционный центр (строка 2250). Продукт: Админка.
- Доказательство: `apps/lucy-admin/web/e2e/torrent-ban.spec.ts`; `apps/lucy-admin/web/e2e/protocol-switch.spec.ts`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`; `apps/lucy-admin/web/e2e/rw-drift.spec.ts`; `apps/lucy-admin/web/e2e/push-style.spec.ts`; `apps/lucy-admin/web/src/main.tsx`; `apps/lucy-admin/web/src/dashboard.tsx`; `apps/lucy-admin/web/e2e/all-sections.spec.ts`; `tests/test_behaviour_fulfil_locks.py::test_the_admin_reconcile_confirms_through_the_same_locked_path`; `docs/wiki/ru/Admin.md`; `docs/wiki/en/Admin.md`; `docs/wiki/uk/Admin.md`; `services/backend/app/recovery_api.py`; `services/backend/app/admin_api.py`; `tests/test_behaviour_payment_guards.py`; `tests/test_behaviour_fulfil_locks.py::test_admin_retry_observes_locked_completion_and_does_not_repeat_it`.
- Примечание: Проверенные разделы показывают результат после ответа сервера. Для сброса стиля push проверены подтверждение с клавиатуры, сохранение черновика при отказе и повтор на русском и английском. На главной странице и в разделе платежей сверка показывает только согласованные счётчики из ответа сервера. Повтор загрузки таблицы не запускает сверку заново. В Chromium проверяются неполный ответ, отказ, смена раздела и повторная загрузка. Повтор выдачи требует оплаченного заказа и подтверждения завершения в базе. Повторный вызов после завершения не выдаёт доступ заново. Остальные разделы требуют проверки.

> - UI не должен утверждать, что операция выполнена, пока backend не вернул подтверждённый результат.


## Платежи

### REQ-PAY-0001 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Priority (строка 248). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: 25 из 35 названий владельца есть в коде и покрыты тестами. Нет в коде: Heleket, Kassa AI, RioPay, SeverPay, Overpay, Etoplatezhi, Jupiter, Donut, CisPay, TabPay. Для адаптера нужна документация API кассы или тестовые ключи.

> Обязательная часть реализации, не отложенный backlog.

### REQ-PAY-0002 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Architecture (строка 252). Продукт: Все три.
- Доказательство: `services/backend/app/payment_policy.py`; `services/backend/app/payment_methods.py`; `services/backend/app/gateway_ops.py`; `services/backend/app/payment_journal.py`; `services/backend/app/payment_fraud.py`; `services/backend/app/fiscal.py`; `tests/test_payment_failover_chain.py`; `tests/test_payment_contract.py`.
- Примечание: Очередь касс, способы оплаты, проверка здоровья с выводом кассы из очереди, журнал уведомлений, антифрод и чеки есть и проверены тестами. Каждый из 23 компонентов списка по отдельности ещё не сверен.

> Provider Registry; Adapter Interface; Capabilities Registry; Method Registry; Router; Priority Queue; Health Monitor; Circuit Breaker; Payment API; Webhook Router; Signature Validator; State Machine; Idempotency; Transaction Registry; Order Registry; Reconciliation; Refund Service; Recurring Payments; Risk Assessment; Chargeback Management; Tax/Fiscalization; Analytics; Audit Log.

### REQ-PAY-0003 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Providers (строка 256). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`; `scripts/audit/check_payment_provider_registry.py`.
- Примечание: Нет в коде: Heleket, Kassa AI, RioPay, SeverPay, Overpay, Etoplatezhi, Jupiter, Donut, CisPay, TabPay. Для адаптера нужна документация API кассы или тестовые ключи.

> Telegram Stars; Tribute; CryptoBot; Heleket; YooKassa; MulenPay; Pal24; Platega; WATA; FreeKassa; FreeKassa SBP; FreeKassa Card; CloudPayments; Kassa AI; RioPay; SeverPay; RollyPay; Overpay; AuraPay; Etoplatezhi; Antilopay; Jupiter; Donut; Lava; CisPay; Anore; TabPay; ParityPay; Cashera; Stripe; PayPal; Apple StoreKit; Google Play Billing; Crypto Gateway; Sandbox.

### REQ-PAY-0004 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Configuration Ids (строка 260). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`; `scripts/audit/check_payment_provider_registry.py`.
- Примечание: 19 из 29 ID есть. freekassa_sbp и freekassa_card — способы оплаты кассы freekassa, отдельных ID нет. Нет в коде: Heleket, Kassa AI, RioPay, SeverPay, Overpay, Etoplatezhi, Jupiter, Donut, CisPay, TabPay. Для адаптера нужна документация API кассы или тестовые ключи.

> telegram_stars; tribute; cryptobot; heleket; yookassa; mulenpay; pal24; platega; wata; freekassa; freekassa_sbp; freekassa_card; cloudpayments; kassa_ai; riopay; severpay; rollypay; overpay; aurapay; etoplatezhi; antilopay; jupiter; donut; lava; cispay; anore; tabpay; paritypay; cashera.

### REQ-PAY-0005 — `PASS`

- Источник: Часть I → Payment Ecosystem → Classification (строка 264). Продукт: Все три.
- Доказательство: `services/backend/app/payment_policy.py`; `services/backend/app/payment_methods.py`; `services/backend/app/payment_platform.py`; `docs/PAYMENT_PROVIDER_INVENTORY.md`.

> Не путать провайдера, метод оплаты, конфигурационный ID, платформенный платёж и sandbox. Наличие адаптера/ID не означает работоспособность.

### REQ-PAY-0006 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Methods (строка 268). Продукт: Все три.
- Доказательство: `services/backend/app/payment_methods.py`; `tests/test_payment_methods.py`.
- Примечание: Есть карта, СБП и криптовалюта. Отдельных способов «QR СБП», SberPay и YooMoney в коде нет.

> Банковские карты; СБП; QR СБП; SberPay; YooMoney; криптовалюта; встроенные методы платформ; иные методы только при подтверждении API.

### REQ-PAY-0007 — `PASS`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → YooKassa (строка 274). Продукт: Все три.
- Платформы: services/backend/API.
- Доказательство: `services/backend/app/payment_methods.py`; `tests/test_gateway_ops.py`; `docs/PAYMENT_PROVIDER_INVENTORY.md`.

> card; sbp

### REQ-PAY-0008 — `PASS`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → Pal24 (строка 278). Продукт: Все три.
- Платформы: services/backend/API.
- Доказательство: `services/backend/app/payment_methods.py`; `tests/test_gateway_ops.py`; `docs/PAYMENT_PROVIDER_INVENTORY.md`.

> sbp; card

### REQ-PAY-0009 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → Platega (строка 282). Продукт: Все три.
- Доказательство: `services/backend/app/payment_methods.py`; `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: Platega в коде принимает карту и СБП из постоянной таблицы. Список способов у самой кассы не запрашивается: нужны ключи (O7).

> Динамические методы — проверить.

### REQ-PAY-0010 — `PASS`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → FreeKassa (строка 286). Продукт: Все три.
- Платформы: services/backend/API.
- Доказательство: `services/backend/app/payment_methods.py`; `tests/test_gateway_ops.py`; `docs/PAYMENT_PROVIDER_INVENTORY.md`.

> sbp; card

### REQ-PAY-0011 — `NOT_IMPLEMENTED`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → Kassa AI (строка 290). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: Адаптера Kassa AI в коде нет. Нужна документация API кассы или тестовые ключи.

> sbp; card; sberpay

### REQ-PAY-0012 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → RollyPay (строка 294). Продукт: Все три.
- Доказательство: `services/backend/app/payment_methods.py`; `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: RollyPay: карта и СБП есть, криптовалюты через RollyPay в коде нет.

> sbp; card; crypto

### REQ-PAY-0013 — `NOT_IMPLEMENTED`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → Overpay (строка 298). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: Адаптера Overpay в коде нет. Нужна документация API кассы или тестовые ключи.

> Динамические методы — проверить.

### REQ-PAY-0014 — `PASS`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → AuraPay (строка 302). Продукт: Все три.
- Платформы: services/backend/API.
- Доказательство: `services/backend/app/payment_methods.py`; `tests/test_gateway_ops.py`; `docs/PAYMENT_PROVIDER_INVENTORY.md`.

> card; sbp

### REQ-PAY-0015 — `NOT_IMPLEMENTED`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → Etoplatezhi (строка 306). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: Адаптера Etoplatezhi в коде нет. Нужна документация API кассы или тестовые ключи.

> card; sbp

### REQ-PAY-0016 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → Antilopay (строка 310). Продукт: Все три.
- Доказательство: `services/backend/app/payment_methods.py`; `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: Antilopay: карта и СБП есть, SberPay в коде нет.

> card; sbp; sberpay

### REQ-PAY-0017 — `NOT_IMPLEMENTED`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → Jupiter (строка 314). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: Адаптера Jupiter в коде нет. Нужна документация API кассы или тестовые ключи.

> sbp

### REQ-PAY-0018 — `NOT_IMPLEMENTED`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → Donut (строка 318). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: Адаптера Donut в коде нет. Нужна документация API кассы или тестовые ключи.

> card; sbp; sbp_qr

### REQ-PAY-0019 — `PASS`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → Lava (строка 322). Продукт: Все три.
- Платформы: services/backend/API.
- Доказательство: `services/backend/app/payment_methods.py`; `tests/test_gateway_ops.py`; `docs/PAYMENT_PROVIDER_INVENTORY.md`.

> card; sbp

### REQ-PAY-0020 — `NOT_IMPLEMENTED`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → CisPay (строка 326). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: Адаптера CisPay в коде нет. Нужна документация API кассы или тестовые ключи.

> card; sbp; crypto

### REQ-PAY-0021 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → Anore (строка 330). Продукт: Все три.
- Доказательство: `services/backend/app/payment_methods.py`; `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: Anore: карта и СБП есть, YooMoney и криптовалюты через Anore в коде нет.

> sbp; card; yoomoney; crypto

### REQ-PAY-0022 — `NOT_IMPLEMENTED`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → TabPay (строка 334). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: Адаптера TabPay в коде нет. Нужна документация API кассы или тестовые ключи.

> card; sbp

### REQ-PAY-0023 — `PASS`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → ParityPay (строка 338). Продукт: Все три.
- Платформы: services/backend/API.
- Доказательство: `services/backend/app/payment_methods.py`; `tests/test_gateway_ops.py`; `docs/PAYMENT_PROVIDER_INVENTORY.md`.

> card; sbp

### REQ-PAY-0024 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → Cashera (строка 342). Продукт: Все три.
- Доказательство: `services/backend/app/payment_methods.py`; `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: Cashera в коде принимает карту и СБП из постоянной таблицы. Список способов у самой кассы не запрашивается: нужны ключи (O7).

> Динамические методы — проверить.

### REQ-PAY-0025 — `BLOCKED_SECRETS`

- Источник: Часть I → Payment Ecosystem → Known Capabilities → CloudPayments (строка 346). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: Адаптер CloudPayments есть (карта, СБП, автопродление, возврат). Выбор способа на странице кассы можно увидеть только с тестовым магазином: O7.

> Проверить выбор метода на странице провайдера.

### REQ-PAY-0026 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Verify (строка 351). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`; `tests/test_tribute.py`; `tests/test_payments_pal24_mulenpay.py`; `tests/test_payments_wata_antilopay.py`.
- Примечание: Адаптеры Telegram Stars, Tribute, CryptoBot, MulenPay и WATA есть и покрыты тестами. Heleket, RioPay и SeverPay — нет в коде. Официальные возможности касс заново не сверялись. Mir Pay, T-Pay, Alfa Pay не исследованы.

> Для Telegram Stars, Tribute, CryptoBot, Heleket, MulenPay, WATA, RioPay, SeverPay проверить адаптеры и официальные возможности. Не выдумывать методы. Mir Pay, T-Pay, Alfa Pay исследовать только при подтверждённой технической возможности.

### REQ-PAY-0027 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Statuses (строка 355). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`.
- Примечание: В инвентаре проставлен IMPLEMENTED. Остальные ступени шкалы требуют ключей и ещё никому не присвоены.

> IMPLEMENTED; CONFIGURED; SANDBOX_VERIFIED; PRODUCTION_VERIFIED; BLOCKED_SECRETS; BLOCKED_PROVIDER; NOT_SUPPORTED; RETIRED.

### REQ-PAY-0028 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Scenarios (строка 359). Продукт: Все три.
- Доказательство: `tests/test_payment_contract.py`; `tests/test_behaviour_payment_guards.py`; `tests/test_external_refund.py`; `tests/test_payment_failover_chain.py`; `tests/test_behaviour_webhooks_refunded.py`; `tests/test_payment_fraud.py`.
- Примечание: Тестами проверены: покупка, уведомление, сумма и заказ, защита от повтора, полный и частичный возврат, переход на запасную кассу, повторная выдача, chargeback в антифроде. Ещё не сверены: автопродление, отмена, истечение, финансовый журнал, аналитика.

> Покупка; продление; автопродление; возврат; частичный возврат; повторная оплата; отмена; истечение; неуспешная оплата; сверка; chargeback; повторная проверка статуса; webhook; проверка суммы/валюты/заказа; защита от повторной обработки; восстановление; failover; sandbox; финансовый журнал; аналитика.

### REQ-PAY-0029 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Platforms (строка 363). Продукт: Все три.
- Доказательство: `tests/test_store_billing.py`; `tests/test_behaviour_store_and_webhooks.py`; `tests/test_tribute.py`; `services/backend/app/telegram_stars.py`.
- Примечание: Проверка покупок Apple и Google на сервере, продление и возврат проверены тестами с подменой магазинов. Tribute проверен тестом. Для Telegram Stars поведенческий тест pre-checkout и successful_payment ещё не найден. Вживую — нужны аккаунты магазинов и бот.

> Apple StoreKit и Google Play Billing: серверная проверка транзакций, статусы, отмены, истечения, восстановление. Telegram Stars: invoice, pre-checkout, successful_payment. Tribute: проверить фактические механизмы.

### REQ-PAY-0030 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Security (строка 367). Продукт: Все три.
- Доказательство: `tests/test_behaviour_payment_guards.py`; `tests/test_payment_contract.py`; `tests/test_behaviour_payments_yookassa.py`.
- Примечание: Проверены тестами: подписи, список адресов, сумма и заказ, повторное уведомление, сверка через API кассы, журнал. Права доступа к платёжным действиям и защита секретов в журналах ещё не сверены.

> Подписи webhook; replay protection; idempotency; проверка суммы, валюты, заказа; защита от подмены статуса; проверка через API провайдера; журнал; защита секретов; RBAC.

### REQ-PAY-0031 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Docs (строка 371). Продукт: Все три.
- Названные файлы: `docs/PAYMENT_CAPABILITIES_MATRIX.md` — нет; `docs/PAYMENT_METHODS_MATRIX.md` — нет; `docs/PAYMENT_PROVIDER_INVENTORY.md` — есть (`docs/PAYMENT_PROVIDER_INVENTORY.md`); `docs/PAYMENT_PROVIDER_ONBOARDING.md` — нет; `docs/PAYMENT_RECONCILIATION.md` — нет; `docs/PAYMENT_SECURITY_REPORT.md` — нет; `docs/PAYMENT_TESTING.md` — есть (`docs/ru/new/PAYMENT_TESTING.md`).
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`; `docs/ru/PAYMENTS.md`.
- Примечание: Создан PAYMENT_PROVIDER_INVENTORY.md (в нём же способы и возможности). Остальных шести документов с этими именами нет; руководства по платежам лежат в docs/ru/PAYMENTS*.md.

> docs/PAYMENT_PROVIDER_INVENTORY.md; docs/PAYMENT_METHODS_MATRIX.md; docs/PAYMENT_CAPABILITIES_MATRIX.md; docs/PAYMENT_TESTING.md; docs/PAYMENT_SECURITY_REPORT.md; docs/PAYMENT_RECONCILIATION.md; docs/PAYMENT_PROVIDER_ONBOARDING.md.

### REQ-PAY-0032 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Audit Scripts (строка 375). Продукт: Все три.
- Названные файлы: `check_payment_capabilities.py` — нет; `check_payment_contracts.py` — нет; `check_payment_methods_ui.py` — нет; `check_payment_provider_registry.py` — есть (`scripts/audit/check_payment_provider_registry.py`); `check_payment_reconciliation.py` — нет; `check_payment_webhooks.py` — нет; `scripts/audit/check_payments.py` — нет.
- Доказательство: `scripts/audit/check_payment_provider_registry.py`.
- Примечание: Есть check_payment_provider_registry.py, он работает в CI. Остальных шести скриптов нет.

> scripts/audit/check_payments.py; check_payment_provider_registry.py; check_payment_capabilities.py; check_payment_webhooks.py; check_payment_methods_ui.py; check_payment_contracts.py; check_payment_reconciliation.py.

### REQ-PAY-0033 — `PARTIAL`

- Источник: Часть I → Payment Ecosystem → Rule (строка 379). Продукт: Все три.
- Доказательство: `services/backend/app/sandbox_mode.py`; `services/backend/app/main.py`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: PAYMENTS_SANDBOX в production не действует: процесс не считает sandbox разрешённым, а именованный живой провайдер не подменяется sandbox. Реальные списания при наличии ключей по умолчанию не закрыты отдельным разрешением владельца: их выключает флаг payments.real.closed.

> Не выполнять реальные платежи/возвраты без разрешения. Не выдумывать production secrets.

### REQ-PAY-0034 — `PARTIAL`

- Источник: Часть IV → 28. Платежи — дополнительная строгая спецификация → 28.1. Модель транзакций (строка 2256). Продукт: Все три.
- Доказательство: `services/backend/app/models.py`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: Платёж хранит order_id, сумму, валюту и ключ идемпотентности. Событие кассы — PaymentProviderEvent, возврат — RefundRequest. Отдельных таблиц Order, PaymentAttempt, ProviderTransaction, SubscriptionEntitlement и ReconciliationRecord нет.

> Разделить сущности `Order`, `PaymentAttempt`, `ProviderTransaction`, `WebhookEvent`, `Refund`, `SubscriptionEntitlement`, `ReconciliationRecord`. Один заказ может иметь несколько попыток, но не должен приводить к двойному начислению. Уникальные ключи должны быть определены для order, provider transaction и webhook event.

### REQ-PAY-0035 — `PARTIAL`

- Источник: Часть IV → 28. Платежи — дополнительная строгая спецификация → 28.2. Надёжность (строка 2260). Продукт: Все три.
- Доказательство: `services/backend/app/models.py`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: Отдельной transactional outbox/inbox нет. Повтор платежа держится уникальным order_id и idempotency_key.

> - Использовать transactional outbox/inbox там, где это оправдано архитектурой.

### REQ-PAY-0036 — `PASS`

- Источник: Часть IV → 28. Платежи — дополнительная строгая спецификация → 28.2. Надёжность (строка 2261). Продукт: Все три.
- Платформы: services/backend/API.
- Доказательство: `tests/test_behaviour_webhooks_refunded.py`; `tests/test_payment_contract.py`.

> - Обрабатывать повторные, задержанные и пришедшие не по порядку webhook.

### REQ-PAY-0037 — `PARTIAL`

- Источник: Часть IV → 28. Платежи — дополнительная строгая спецификация → 28.2. Надёжность (строка 2262). Продукт: Все три.
- Доказательство: `tests/test_behaviour_payment_guards.py`; `services/backend/app/schedulers.py`.
- Примечание: Каждые 10 минут (RECONCILE_INTERVAL=600) сверка спрашивает API кассы об открытых платежах за последние 24 часа, не больше 50 за проход: pending и creation_unknown. Подтверждённый заказ проводится. Тест tests/test_behaviour_payment_guards.py проверяет интервал, ЮKassa и Platega, и то, что оплаченный и более старый платёж не спрашиваются. Оплаченные, возвращённые и более старые статусы повторно у кассы не сверяются. Статус остаётся PARTIAL.

> - Периодически сверять локальные статусы с API провайдера.

### REQ-PAY-0038 — `PARTIAL`

- Источник: Часть IV → 28. Платежи — дополнительная строгая спецификация → 28.2. Надёжность (строка 2263). Продукт: Все три.
- Доказательство: `services/backend/app/models.py`; `services/backend/app/schedulers.py`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: У кассы есть circuit_open_until и счётчик ошибок. Повтор автопродления уходит в паузу после отказа. Общего backoff и failover для всех касс этот тест не подтверждает.

> - Предусмотреть timeout, retry with backoff, circuit breaker, provider degradation и безопасный failover.

### REQ-PAY-0039 — `PARTIAL`

- Источник: Часть IV → 28. Платежи — дополнительная строгая спецификация → 28.2. Надёжность (строка 2264). Продукт: Все три.
- Доказательство: `services/backend/app/schedulers.py`; `tests/test_requirement_batch_registry_payments.py`; `services/backend/app/payments_api.py`; `services/backend/app/customer_api.py`; `tests/test_behaviour_payments_v2.py`.
- Примечание: Автопродление не создаёт новую попытку до отказа или отмены предыдущей. При оформлении того же тарифа на ту же подписку и при пополнении кошелька на ту же сумму в той же валюте статусы creating и creation_unknown блокируют новый ключ до сверки. Проверены смена кассы спустя сутки, отмена, независимость подписок, повторное использование ссылки и одновременные пополнения в PostgreSQL. Реальных списаний не было. Отдельно нужны проверка покупки новой подписки и сверка неопределённых операций у внешних провайдеров.

> - Не переключать пользователя на другого провайдера после неопределённого результата первой попытки без проверки, не прошёл ли первый платёж.

### REQ-PAY-0040 — `PASS`

- Источник: Часть IV → 28. Платежи — дополнительная строгая спецификация → 28.2. Надёжность (строка 2265). Продукт: Все три.
- Платформы: services/backend/API.
- Доказательство: `services/backend/app/models.py`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: В таблицах платежа, события кассы, возврата и сохранённого способа нет колонок PAN, CVV или номера карты. Токен автопродления хранится в external_token_encrypted.

> - Хранить минимально необходимые данные; не хранить PAN/CVV и иные запрещённые платёжные данные.

### REQ-PAY-0041 — `PASS`

- Источник: Часть IV → 28. Платежи — дополнительная строгая спецификация → 28.2. Надёжность (строка 2266). Продукт: Все три.
- Платформы: services/backend/API.
- Доказательство: `services/backend/app/sandbox_mode.py`; `services/backend/app/main.py`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: Sandbox разрешён только при APP_ENV development, test или staging. В production именованный провайдер, включая YooKassa, не переписывается в sandbox.

> - Разделять test и live credentials, sandbox и production endpoints.

### REQ-PAY-0042 — `PARTIAL`

- Источник: Часть IV → 28. Платежи — дополнительная строгая спецификация → 28.2. Надёжность (строка 2267). Продукт: Все три.
- Доказательство: `services/backend/app/log_redact.py`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: Обычный журнал маскирует token=, Bearer и токен бота. Полное тело webhook с персональными данными отдельным фильтром этого теста не покрыто.

> - Не писать секреты и полные webhook payload с персональными/платёжными данными в обычные логи.

### REQ-PAY-0043 — `PARTIAL`

- Источник: Часть IV → 28. Платежи — дополнительная строгая спецификация → 28.3. Проверка провайдера (строка 2271). Продукт: Все три.
- Доказательство: `docs/PAYMENT_PROVIDER_INVENTORY.md`; `scripts/audit/check_payment_provider_registry.py`; `tests/test_requirement_batch_client_ops.py`.
- Примечание: Инвентарь сохраняет всех провайдеров списка, в том числе без адаптера. Страна, юрлицо, комиссии и официальная документация каждой кассы не сверялись. Подпись FreeKassa проверена отдельно.

> Для каждого провайдера из исходного списка отдельно проверить: официальный API, документацию, доступность в стране/для юридического лица пользователя, методы, валюты, комиссии, recurring/refund/partial refund, webhook signing, test mode, ограничения, SDK, сроки и статус интеграции. Не удалять провайдер только потому, что документация или credentials сейчас недоступны; отметить blocker и оставить адаптер/контракт только если это оправдано архитектурой.

### REQ-PAY-0044 — `PARTIAL`

- Источник: Часть IV → 28. Платежи — дополнительная строгая спецификация → 28.4. Отображение методов (строка 2275). Продукт: Все три.
- Доказательство: `services/backend/app/payment_methods.py`; `tests/test_payment_methods.py`; `tests/test_payment_failover_chain.py`.
- Примечание: Способ показывается, только если есть включённая касса с ключами. Ограничений по валюте, сумме, стране и платформе в коде нет.

> Список методов оплаты строить из подтверждённых capabilities и настроек merchant account. Не показывать метод, если он не активирован, не доступен для валюты/суммы/страны/платформы. Не смешивать `provider_id`, `method_id`, `config_id`, `payment_system` и `platform_billing`.


## Remnawave

### REQ-RW-0001 — `PARTIAL`

- Источник: Часть I → Remnawave → Goal (строка 386). Продукт: Все три.
- Доказательство: `services/backend/app/remnawave.py`; `services/backend/app/rw_api.py`; `services/backend/app/rw_extensions.py`; `services/backend/app/install_catalogue.py`; `tests/test_remnawave_contract.py`; `.github/workflows/remnawave-live.yml`.
- Примечание: Магазин продаёт и ведёт подписки через панель, ставит панель и ноды, управляет профилями, хостами, плагинами из панели администратора. Требования RW-0004 – 0007 о слое согласования состояния не выполнены.

> Полная интеграция Remnawave в экосистему и Lucy Admin.

### REQ-RW-0002 — `PARTIAL`

- Источник: Часть I → Remnawave → Capabilities (строка 390). Продукт: Все три.
- Доказательство: `services/backend/app/remnawave.py`; `services/backend/app/remnawave_shop_api.py`; `services/backend/app/remnawave_events.py`; `tests/test_remnawave_contract.py`; `tests/test_remnawave_squads.py`.
- Примечание: Пользователи, подписки, сроки, трафик, устройства, ноды, блокировки, продление и выдача есть. Построчной сверки каждого пункта списка с экраном панели администратора не было.

> Пользователи; подписки; тарифы; устройства; трафик; сроки; ноды; конфигурации; статусы; подключения; статистика; блокировки; продление; выдача подписок.

### REQ-RW-0003 — `PARTIAL`

- Источник: Часть I → Remnawave → Requirements (строка 394). Продукт: Все три.
- Доказательство: `.github/workflows/remnawave-live.yml`; `tests/live/test_remnawave_live.py`; `tests/test_remnawave_contract.py`; `services/backend/app/remnawave.py`; `services/backend/app/rw_snapshots.py`.
- Примечание: Настоящий API проверяется в CI на настоящей панели; есть предохранитель от шквала повторов, журнал, копии базы панели. Миграции между панелями нет.

> Проверить реальные API, модели, ограничения и версии; синхронизация; обработка ошибок; повторы; журнал; мониторинг; восстановление; контроль панели; миграция; backup. Продажа подписок через Remnawave через единый backend и платежи.

### REQ-RW-0004 — `PARTIAL`

- Источник: Часть IV → 29. Remnawave и управление нодами — расширение (строка 2279). Продукт: Все три.
- Доказательство: `services/backend/app/remnawave.py`; `tests/test_remnawave_contract.py`; `services/backend/app/rw_autoupdate.py`; `services/backend/app/rw_torrent_ban.py`.
- Примечание: Единый клиент панели с проверкой контракта есть; версия панели читается и сравнивается с проверенной. Таблицы возможностей по версиям нет: проверка версии сделана отдельно в каждой функции.

> - Создать единый Remnawave adapter с versioned API contract и capability detection.

### REQ-RW-0005 — `NOT_IMPLEMENTED`

- Источник: Часть IV → 29. Remnawave и управление нодами — расширение (строка 2280). Продукт: Все три.
- Примечание: Раздельного хранения желаемого и наблюдаемого состояния нет: магазин меняет панель напрямую и читает её состояние по запросу.

> - Разделить desired state и observed state для нод, inbounds, пользователей, подписок и конфигураций.

### REQ-RW-0006 — `NOT_IMPLEMENTED`

- Источник: Часть IV → 29. Remnawave и управление нодами — расширение (строка 2281). Продукт: Все три.
- Примечание: Цикла согласования с повторами, разбросом по времени и очередью неудавшихся операций нет. Есть только предохранитель от шквала повторов в клиенте панели.

> - Реализовать reconciliation loop с ограничением частоты, retries, jitter и dead-letter handling.

### REQ-RW-0007 — `PARTIAL`

- Источник: Часть IV → 29. Remnawave и управление нодами — расширение (строка 2282). Продукт: Все три.
- Доказательство: `services/backend/app/rw_drift.py`; `tests/test_rw_drift.py`; `apps/lucy-admin/web/e2e/rw-drift.spec.ts`; `docs/RW_DRIFT.md`; `services/backend/app/rw_torrent_ban.py`.
- Примечание: Магазин хранит время последней сверки и последней сверки без расхождений и выявляет расхождения с панелью для пула автовыбора и бана за торренты (по кнопке и каждые шесть часов). Подписки, профили и хосты вне пула не сверяются.

> - Сохранять состояние последней успешной синхронизации и выявлять drift.

### REQ-RW-0008 — `PARTIAL`

- Источник: Часть IV → 29. Remnawave и управление нодами — расширение (строка 2283). Продукт: Все три.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`; `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `services/backend/app/rw_torrent_ban.py`; `tests/test_rw_torrent_ban.py`.
- Примечание: Смена протокола сохраняет прежний inbound до первого изменения; автовыбор и бан за торренты не трогают чужие объекты. Общего правила «инвентаризация и копия перед любым изменением inbound» для всех разделов нет.

> - Не удалять и не перезаписывать существующие inbounds без инвентаризации и backup.

### REQ-RW-0009 — `PARTIAL`

- Источник: Часть IV → 29. Remnawave и управление нодами — расширение (строка 2284). Продукт: Все три.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`; `services/backend/app/rw_plan.py`; `services/backend/app/rw_autoselect.py`.
- Примечание: Откат есть у смены протокола и обновлений; установка показывает план до запуска. Пробного запуска без изменений (dry-run) у операций с панелью нет.

> - Поддерживать безопасные операции create/update/disable/enable/delete с dry-run, preview и rollback.

### REQ-RW-0010 — `PARTIAL`

- Источник: Часть IV → 29. Remnawave и управление нодами — расширение (строка 2285). Продукт: Все три.
- Доказательство: `apps/lucy-admin/web/src/torrent-ban.tsx`; `apps/lucy-admin/web/src/protocol-switch.tsx`; `apps/lucy-admin/web/src/autoselect.tsx`; `apps/lucy-admin/web/e2e/torrent-ban.spec.ts`.
- Примечание: Разделы показывают выбранные ноды и что изменится; зависимые сервисы и оценка влияния не выводятся.

> - Для bulk actions выводить список целевых узлов, итоговые изменения, зависимые сервисы и оценку влияния.

### REQ-RW-0011 — `PARTIAL`

- Источник: Часть IV → 29. Remnawave и управление нодами — расширение (строка 2286). Продукт: Все три.
- Доказательство: `services/backend/app/rw_torrent_ban.py`; `tests/test_rw_torrent_ban.py`; `services/backend/app/rw_autoupdate.py`; `services/backend/app/rw_extensions.py`.
- Примечание: Версии ноды и Xray показываются по каждой ноде, плагины не предлагаются старым нодам. sing-box не поддерживается; единой проверки совместимости конфигурации с каждой нодой нет.

> - Учитывать разные версии панели, API, Xray/sing-box и типы серверов; не считать одинаковую конфигурацию совместимой со всеми узлами.

### REQ-RW-0012 — `PASS`

- Источник: Часть IV → 29. Remnawave и управление нодами — расширение (строка 2287). Продукт: Все три.
- Доказательство: `services/backend/app/rw_remote.py`; `tests/test_rw_ssh.py`; `services/backend/app/rw_ssh.py`.

> - Проверять SSH host key, не отключать host key checking ради удобства.

### REQ-RW-0013 — `PARTIAL`

- Источник: Часть IV → 29. Remnawave и управление нодами — расширение (строка 2288). Продукт: Все три.
- Доказательство: `services/backend/app/rw_ssh.py`; `tests/test_rw_ssh.py`; `tests/test_stage15_install.py`.
- Примечание: Службы работают не от root, у ключей SSH есть отпечаток и смена. Установка на ноду идёт от root: отдельной ограниченной учётной записи для неё нет.

> - Использовать ограниченные сервисные учётные записи и минимальные права.

### REQ-RW-0014 — `PARTIAL`

- Источник: Часть IV → 29. Remnawave и управление нодами — расширение (строка 2289). Продукт: Все три.
- Доказательство: `services/backend/app/rw_jobs.py`; `services/backend/app/rw_api.py`; `services/backend/app/remnawave.py`.
- Примечание: Задачи установки идут очередью; у клиента панели есть предохранитель. Явного ограничения числа одновременных SSH-операций и частоты нет.

> - Ограничивать параллелизм SSH операций и иметь rate limits.

### REQ-RW-0015 — `PARTIAL`

- Источник: Часть IV → 29. Remnawave и управление нодами — расширение (строка 2290). Продукт: Все три.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `services/backend/app/rw_autoupdate.py`; `services/backend/app/rw_snapshots.py`; `tests/test_rw_autoupdate.py`; `docs/PROTOCOL_SWITCH.md`.
- Примечание: Перед обновлением делается копия базы панели, смена протокола хранит данные для отката. Доступность восстановления в обход основной сети перед операцией не проверяется.

> - Перед обновлением/сменой протокола проверять backup, доступность out-of-band восстановления и способ rollback.

### REQ-RW-0016 — `PARTIAL`

- Источник: Часть IV → 29. Remnawave и управление нодами — расширение (строка 2291). Продукт: Все три.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`; `services/backend/app/rw_steps.py`; `tests/live/test_node_modules_live.py`.
- Примечание: После операции проверяются состояние в панели и открытый порт; Xray Checker проверяет подключение по расписанию. Проверки настоящим клиентом сразу после операции нет.

> - После операции проверять не только process status, но и реальное подключение клиентом.


## MASQUE

### REQ-MASQUE-0001 — `PASS`

- Источник: Часть I → Masque → Goal (строка 401). Продукт: Все три.
- Доказательство: `services/backend/app/rw_masque.py`; `services/backend/app/masque_panel.py`; `scripts/ci/masque-check.sh`; `apps/lucy-admin/web/e2e/masque-panel.spec.ts`.
- Примечание: Установка одной кнопкой: сертификат, контейнеры, порт, пользователи; дальше доступ сам следует за подписками. Проверено в CI на настоящих Caddy, Xray и HAProxy.

> Максимально автоматизированный Zero-Touch Provisioning MASQUE.

### REQ-MASQUE-0002 — `PARTIAL`

- Источник: Часть I → Masque → Version Claim (строка 405). Продукт: Все три.
- Доказательство: `services/backend/app/rw_masque.py`; `services/backend/app/masque.py`; `docs/MASQUE_IMPLEMENTATION_REPORT.md`.
- Примечание: Тега v26.10.10 не существует. Для MASQUE магазин ставит на ноду свой Xray 26.11.9, закреплённый по хешу образа. Ядро Xray самой ноды Remnawave до этой версии магазин не поднимает.

> Xray-core v26.10.10+

### REQ-MASQUE-0003 — `PASS`

- Источник: Часть I → Masque → Verification (строка 409). Продукт: Все три.
- Доказательство: `docs/MASQUE_IMPLEMENTATION_REPORT.md`; `scripts/masque-selfcheck.sh`; `tests/test_masque.py`.
- Примечание: Теги, код и документация прочитаны из официальных репозиториев на 2026-11-12; inbound и outbound приняты настоящим Xray 26.11.9, страница получена через туннель по HTTP/3 и HTTP/2 (scripts/masque-selfcheck.sh на runner GitHub).

> Проверить существование версии и реальную поддержку MASQUE по официальным источникам. Не утверждать поддержку без подтверждения.

### REQ-MASQUE-0004 — `PARTIAL`

- Источник: Часть I → Masque → Node Provisioning (строка 413). Продукт: Все три.
- Доказательство: `services/backend/app/rw_masque.py`; `scripts/ci/masque-check.sh`; `services/backend/app/masque_panel.py`.
- Примечание: Установка на ноду по SSH, проверка порта, TLS с сертификатом ноды, передача файлов с контрольной суммой — есть и проверены в CI. Свой выпуск сертификата не нужен: берётся сертификат сайта SelfSteal. Занятость порта другим процессом перед установкой не проверяется; на VPS не проверено.

> Python/Next.js; Bash; SSH; Docker; установка на чистую ноду; проверка портов; ACME/Let's Encrypt; TLS; безопасная передача сертификатов и ключей.

### REQ-MASQUE-0005 — `PARTIAL`

- Источник: Часть I → Masque → Multiplexing (строка 417). Продукт: Все три.
- Доказательство: `services/backend/app/rw_masque.py`; `services/backend/app/masque.py`; `scripts/ci/masque-check.sh`; `docs/MASQUE_IMPLEMENTATION_REPORT.md`.
- Примечание: Конфликты исследованы; рабочая схема — отдельный TCP-порт, HAProxy по пути, Xray на loopback — проверена в CI. HTTP/3 не используется: его нельзя спрятать за сайтом. Общий порт 443 с REALITY не делается.

> Исследовать MASQUE HTTP/3 UDP; MASQUE HTTP/2 TCP; Hysteria 2 UDP; VLESS+REALITY TCP/UDP; конфликты 443; разные порты; ALPN; SNI; routing; listener; reverse proxy; ограничения REALITY; QUIC/TCP. Подготовить проверенные inbounds/routing.

### REQ-MASQUE-0006 — `PARTIAL`

- Источник: Часть I → Masque → Grpc (строка 421). Продукт: Все три.
- Доказательство: `services/backend/app/rw_masque.py`; `services/backend/app/masque_panel.py`; `scripts/ci/masque-check.sh`; `tests/test_masque_panel.py`.
- Примечание: Пользователи добавляются и убираются через API Xray без перезапуска; трафик по подпискам копится, лимит тарифа и число устройств применяются — проверено в CI. Отключение по лимиту не мгновенное (до 15 минут); лимит туннелей считается на каждой ноде отдельно.

> Проверить HandlerService, AddInbound, StatsService и необходимые методы. Реализовать hot reload без неоправданного прерывания соединений, точную статистику и синхронизацию лимитов.

### REQ-MASQUE-0007 — `PARTIAL`

- Источник: Часть I → Masque → Subscriptions (строка 425). Продукт: Все три.
- Доказательство: `services/backend/app/masque_panel.py`; `services/backend/app/rw_masque.py`; `tests/test_masque_panel.py`; `docs/MASQUE_PANEL.md`; `apps/user-cabinet/src/masque.tsx`; `apps/user-cabinet/src/masque.test.tsx`.
- Примечание: MASQUE выдаётся своей подпиской в формате JSON и не затрагивает подписку Remnawave; покупатель видит ссылку в кабинете и Mini App и может её перевыпустить. Ссылок для v2rayNG и NekoBox нет; на клиентах не проверено.

> VLESS Reality; Hysteria 2; MASQUE; JSON/Base64 bundle; v2rayNG; NekoBox. Неподдерживаемый MASQUE не должен ломать остальные конфигурации.

### REQ-MASQUE-0008 — `PARTIAL`

- Источник: Часть I → Masque → Admin Ui (строка 429). Продукт: Все три.
- Доказательство: `apps/lucy-admin/web/src/masque-panel.tsx`; `apps/lucy-admin/web/e2e/masque-panel.spec.ts`; `apps/lucy-admin/web/src/masque.tsx`; `services/backend/app/masque_panel.py`.
- Примечание: Есть переключатель выдачи, выбор тарифов, установка с выбором защит, изменение защит, удаление, проверка совместимости и маскировки, состояние ноды, понятные причины отказа. Пошагового прогресса установки нет: кнопка ждёт результата.

> Переключатели MASQUE; проверка совместимости; скрытие дублирующих настроек; fallback domain; мониторинг установки; прогресс; диагностика.

### REQ-MASQUE-0009 — `PASS`

- Источник: Часть I → Masque → Anti Dpi (строка 433). Продукт: Все три.
- Доказательство: `docs/MASQUE_IMPLEMENTATION_REPORT.md`; `scripts/ci/masque-check.sh`; `services/backend/app/rw_masque.py`; `tests/test_masque_panel.py`.
- Примечание: Посторонний видит сайт SelfSteal и его 404, в том числе на секретном пути; строгий SNI, TLS как у сайта, ответы на непонятные запросы и незаметная блокировка зондирования проверены в CI. Ограничения описаны в отчёте, §9. Защита от DPI не обещается.

> Исследовать unauthorized requests; probing; fallback; легитимный веб-сервер; ограничения защиты. Не обещать гарантированную защиту от DPI.

### REQ-MASQUE-0010 — `PASS`

- Источник: Часть I → Masque → Alternative Engine (строка 437). Продукт: Все три.
- Доказательство: `docs/MASQUE_IMPLEMENTATION_REPORT.md`.
- Примечание: sing-box проверен по исходникам: masque-server и masque-client с 1.15.0 (alpha). Вывод: препятствие в панели, а не в ядре.

> Если Xray не поддерживает нужное, исследовать sing-box и другие движки.

### REQ-MASQUE-0011 — `PARTIAL`

- Источник: Часть I → Masque → Deliverables (строка 441). Продукт: Все три.
- Доказательство: `docs/MASQUE_IMPLEMENTATION_REPORT.md`; `docs/MASQUE_PANEL.md`; `services/backend/app/rw_masque.py`; `services/backend/app/masque_panel.py`; `scripts/ci/masque-check.sh`; `tests/test_masque_panel.py`.
- Примечание: Архитектура, подтверждение, код, конфигурации, тесты, ограничения, безопасность и документация есть. Не проверено на VPS и на клиентских устройствах.

> Архитектура; официальное подтверждение; код; конфигурации; тесты; ограничения; безопасность; документация.

### REQ-MASQUE-0012 — `PASS`

- Источник: Часть I → Masque → Report (строка 445). Продукт: Все три.
- Названные файлы: `docs/MASQUE_IMPLEMENTATION_REPORT.md` — есть (`docs/MASQUE_IMPLEMENTATION_REPORT.md`).
- Доказательство: `docs/MASQUE_IMPLEMENTATION_REPORT.md`.
- Примечание: Отчёт написан.

> docs/MASQUE_IMPLEMENTATION_REPORT.md


## Ноды: установка, обслуживание, защита

### REQ-NODE-0001 — `PARTIAL`

- Источник: Часть I → Node Manager → Features (строка 452). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`; `services/backend/app/rw_plan.py`; `services/backend/app/rw_steps.py`; `services/backend/app/node_terminal.py`; `services/backend/app/rw_snapshots.py`.
- Примечание: Добавление, удаление, параметры, SSH, установка, обновление, восстановление из снапшота, копии, проверка конфигурации и защита есть в «Установке» и «Установке Remnawave» (план → подтверждение → шаги → откат). Управление отдельными службами — через терминал сервера, отдельной страницы нет. Вживую на VPS не проверено.

> Добавление; удаление; изменение параметров; доступность; SSH; управление сервисами; мониторинг; диагностика; установка; обновление; восстановление; backup; проверка конфигураций; безопасность.

### REQ-NODE-0002 — `PARTIAL`

- Источник: Часть I → Node Manager → Bulk (строка 456). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_plan.py`; `services/backend/app/rw_jobs.py`; `tests/test_rw_installer.py`; `apps/lucy-admin/web/e2e/rw-installer.spec.ts`.
- Примечание: Модуль ставится на несколько серверов сразу; до запуска показывается план по каждому серверу и шаги отката. Отдельного списка «что будет скопировано до изменения» в плане массовой операции нет. Вживую на VPS не проверено.

> Массовые операции показывают выбранные ноды, компоненты, последствия, rollback и backup до выполнения.

### REQ-NODE-0003 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Rule (строка 463). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`.
- Примечание: Каталог «Установка» восстановлен и проверен тестами и сценарием в браузере. Нет: AdGuard Home, каскада HAProxy, временного бана IP за торренты. CrowdSec — частично.

> Восстановить и полноценно реализовать функциональность «Установка» и «Обслуживание и защита», показанную на скриншотах. Скриншоты — требования, не доказательство реализации. Проверить исходный код; отсутствующее реализовать; существующее проверить.

### REQ-NODE-0004 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Catalog (строка 467). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`; `apps/lucy-admin/web/src/install-hub.tsx`.
- Примечание: Карточка: название, описание, группа, «по SSH / без SSH», выбранный сервер, кнопка, ход выполнения и журнал задачи. Требования к серверу (ресурсы, порты) в карточке не показаны; диагностика — в отдельных разделах.

> Каталог карточек: название; описание; категория; тип подключения; целевые ноды; требования; кнопка; прогресс; результат; журнал; диагностика.

### REQ-NODE-0005 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Mtproto (строка 471). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_netmods.py`; `scripts/ci/mtproto-check.sh`; `tests/test_rw_netmods.py`; `tests/test_install_catalogue.py`; `services/backend/app/rw_ports.py`.
- Примечание: Установка на выбранную ноду, FakeTLS, ссылка tg:// после установки, удаление модуля, порт открывается сам — проверено настоящим запуском в CI. Проверка доступности прокси снаружи после установки и работа с настоящим Telegram не проверены.

> Установка MTProto Proxy на выбранную ноду; автоматическая настройка; корректная ссылка; показ ссылки; проверка доступности; журнал; удаление без влияния на другие сервисы.

### REQ-NODE-0006 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Haproxy Cascade (строка 475). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_extensions.py`; `tests/test_rw_extensions.py`.
- Примечание: Каскад сделан мостом Shadowsocks между двумя нодами через API панели, не HAProxy. Цепочки из 2–3 нод и проверки каждого звена нет.

> Каскад HAProxy через 2–3 ноды; выбор транзитных и конечной; настройка маршрута; проверка каждого звена и TCP; диагностика; без ненужного второго шифрования; безопасное применение; rollback.

### REQ-NODE-0007 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Live Traffic Test (строка 479). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_steps.py`; `tests/test_rw_node_modules.py`; `services/backend/app/install_catalogue.py`.
- Примечание: Xray Checker проверяет каждый сервер подписки настоящим соединением. Внешний адрес выхода и разбор по этапам (DNS, маршрут, подключение) магазин сам не показывает. Вживую на VPS не проверено.

> Проверка реальным трафиком через подписку живого клиента; тестовый запрос; фактический маршрут и внешний адрес; результат; журнал; диагностика DNS, маршрутизации и подключения. Не подменять статической проверкой.

### REQ-NODE-0008 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Geoassets (строка 483). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_netmods.py`; `scripts/ci/geo-check.sh`; `tests/test_rw_netmods.py`; `services/backend/app/rw_autoupdate.py`; `tests/test_rw_autoupdate.py`.
- Примечание: Российские списки geoip/geosite: источник, SHA-256, установка рядом со встроенными, подключение в compose ноды и удаление, обновление по расписанию — проверено настоящим запуском в CI. Копия прежних файлов и откат на неё, версия списка в панели не сверены.

> Обновление geoip.dat, geosite.dat и других GeoAssets; версия; источник; целостность; checksum; хранение; backup; применение; проверка конфигурации; минимальный перезапуск; rollback. Для нод без Docker Compose — безопасный поддерживаемый способ. Ориентир около 10 секунд только измерять, не гарантировать.

### REQ-NODE-0009 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Xray Adblock (строка 487). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_extensions.py`; `tests/test_rw_extensions.py`.
- Примечание: Есть правило geosite:category-ads-all первым в профиле для всех клиентов, выключение возвращает профиль. Нет: выбора нод, своих доменов, проверки DNS.

> Отдельная блокировка рекламы/трекеров через DNS/geosite и подтверждённые возможности Xray; выбор нод; пользовательские домены; проверка DNS; rollback.

### REQ-NODE-0010 — `NOT_IMPLEMENTED`

- Источник: Часть I → Server Installation Maintenance → Adguard Home (строка 491). Продукт: Все три.
- Примечание: AdGuard Home в коде нет.

> Отдельная установка AdGuard Home; выбор нод; DNS; интеграция с Xray; списки; статистика; мониторинг; резервный DNS; диагностика; учитывать ресурсы. Не устанавливать конкурирующие механизмы без проверки.

### REQ-NODE-0011 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Rkn Diagnostics (строка 495). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`; `services/backend/app/rw_selfsteal.py`; `services/backend/app/rw_domains.py`.
- Примечание: «Анти-РКН: чек-лист нод»: свой сайт, проверка снаружи, порт ноды, отпечаток, запасной протокол, защита — и что исправить; панель ничего не обещает. Отдельных проверок редиректа 301 с порта 80, HSTS и версий TLS 1.2/1.3 в чек-листе нет. Вживую на VPS не проверено.

> Проверка 443; selfsteal; порт 80; редирект 301; TLS 1.2/1.3; HSTS; заглушка; Trojan; VLESS; Vision; открытые порты; доступность панели. Исправления безопасные и обратимые; не закрывать админ-доступ; не обещать невозможность блокировки.

### REQ-NODE-0012 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Mss Clamp (строка 499). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_netmods.py`; `scripts/ci/netmods-check.sh`; `tests/test_rw_netmods.py`.
- Примечание: MTU пути до 1.1.1.1 и 77.88.8.8 измеряется, MSS рассчитывается и включается только при необходимости, сохраняется после перезагрузки, нода не перезапускается — проверено настоящим запуском в CI. Проверки соединений клиентов после включения нет; других контрольных адресов нет.

> Проверка MTU/MSS; маршруты до Cloudflare, Яндекс DNS и контрольных адресов; расчёт; необходимость; применение; сохранение после reboot; проверка соединений; не перезапускать VPN без нужды.

### REQ-NODE-0013 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Panel Node Access (строка 503). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_steps.py`; `scripts/ci/node-port-guard.sh`; `tests/test_install_catalogue.py`; `services/backend/app/install_catalogue.py`.
- Примечание: Служебный порт нод открыт только серверу панели, применяется на всех нодах сразу, правило снимается, если панель потеряла ноду — проверено настоящим запуском в CI. Предварительное добавление нового адреса при переезде панели не сверено. Вживую на VPS не проверено.

> SSH-порт; доступ только с IP панели; массовое применение; миграция панели; предварительное добавление нового IP; проверка доступности; автоматическая отмена правила при потере доступа; не блокировать SSH администратора.

### REQ-NODE-0014 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Torrent Blocker (строка 507). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_torrent_ban.py`; `tests/test_rw_torrent_ban.py`; `apps/lucy-admin/web/e2e/torrent-ban.spec.ts`; `services/backend/app/torrent_detection.py`; `tests/test_torrent_detection.py`; `docs/TORRENT_BAN.md`.
- Примечание: Временный бан адреса с автоматическим снятием включается одной кнопкой в «Торренты на узлах»: это плагин Torrent Blocker ноды (nftables), срок, список исключений, выбор нод, журнал блокировок. Счётчики, уведомления и учёт нарушений есть. На настоящей ноде блокировка и её снятие не проверены: нет VPS.

> Обнаружение BitTorrent в логах Xray; временный бан IP; nftables/iptables; правила; журнал; автоматическое снятие; диагностика; предупреждение о влиянии на общие ноды; до перезапуска Xray показать последствия.

### REQ-NODE-0015 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Panel Https (строка 511). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_domains.py`; `tests/test_subscription_portal.py`; `tests/test_install_catalogue.py`; `services/backend/app/ops_alerts.py`.
- Примечание: Домен и сертификат панели, DNS, выпуск по требованию, срок сертификата и оповещение, смена домена с сохранением прежнего. Обнаружение занятого 443 с предложением другого порта и проверка порта 80 для ACME перед выпуском не сверены. Вживую на VPS не проверено.

> HTTPS по домену; ACME; Let's Encrypt; DNS; сертификат; продление; срок; reverse proxy; доступность. При конфликте 443 обнаружить и предложить порт; проверить 80 для ACME; не перезаписывать чужую конфигурацию.

### REQ-NODE-0016 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Status Page (строка 515). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/status_page.py`; `tests/test_status_and_regional_pricing.py`; `services/backend/app/install_catalogue.py`.
- Примечание: Публичная страница статуса на своём домене: состояние сервисов и инциденты, без внутренних адресов. Проверка нод тестовым трафиком и задержка на странице не сверены — источник состояния нод нужно сверить с Xray Checker.

> Публичная статус-страница; реальная доступность нод; тестовый трафик; online/latency; инциденты; состояние сервисов; домен; не раскрывать секреты и внутренние адреса. TCP-порт сам по себе не доказывает работоспособность.

### REQ-NODE-0017 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Bbr (строка 519). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_steps.py`; `tests/test_rw_server_modules.py`; `tests/live/test_node_modules_live.py`.
- Примечание: Перед включением BBR определяются виртуализация и ядро; на OpenVZ и LXC шаг пропускается с объяснением; результат проверяется, выключение возвращает прежнее — проверено на живой машине CI. Отдельной поддержки BBR3 нет.

> Определить ядро Linux, версию, виртуализацию, congestion control, права и совместимость; включать только поддерживаемый BBR/BBR3; проверить результат и rollback.

### REQ-NODE-0018 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Backups (строка 523). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/backups_api.py`; `services/backend/app/backup_verify.py`; `services/backend/app/telegram_backup.py`; `scripts/ci/restore-drill.sh`; `services/backend/app/rw_snapshots.py`; `docs/ru/DISASTER_RECOVERY.md`.
- Примечание: Копии по расписанию (по умолчанию каждый час) с шифрованием, ротацией, проверкой восстановления, копией в S3 и Telegram, оповещением по RPO; ежедневные снапшоты панели. Проверка восстановления идёт в CI на базе магазина; восстановление базы панели на настоящем сервере не проверено.

> Ежедневные backup PostgreSQL Remnawave, конфигураций, необходимых файлов, метаданных и инфраструктуры; расписание; ротация; размер; шифрование; целостность; off-site; Telegram-уведомления; журнал; тест восстановления; срок хранения. Не хранить секреты в открытых архивах.

### REQ-NODE-0019 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Snapshot Download (строка 527). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_snapshots.py`; `tests/test_install_catalogue.py`; `services/backend/app/install_catalogue.py`.
- Примечание: Снапшот: база панели и файлы компонентов, шифрование в магазине, скачивание с подтверждением 2FA, запись в журнал. Контрольная сумма для скачанного архива и срок хранения временного файла не сверены.

> Экспорт дампа БД Remnawave, конфигураций и метаданных; защищённое скачивание на устройство; права; checksum; временное хранение; журнал; предупреждение о конфиденциальности.

### REQ-NODE-0020 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Crowdsec (строка 531). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_netmods.py`; `scripts/ci/crowdsec-check.sh`; `tests/test_rw_netmods.py`; `docs/CROWDSEC.md`.
- Примечание: Есть: установка, блокировка перебора SSH и сканеров, блокировщик nftables, общий список блокировок по желанию, белый список, список блокировок и снятие ложной блокировки из панели, полное удаление — проверено настоящей установкой в CI. Нет: уведомлений о блокировках и сценариев для журналов веб-сервера.

> Установка; защита SSH/web от brute force; обнаружение сканирования; community blocklists при соблюдении условий; мониторинг; журнал; уведомления; firewall bouncer; снятие ложных блокировок.

### REQ-NODE-0021 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Hubguard (строка 535). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_netmods.py`; `scripts/ci/netmods-check.sh`; `tests/test_rw_netmods.py`.
- Примечание: Отдельная таблица nftables, лимит новых соединений с адреса, бан на 10 минут, белый список (магазин, панель, администратор, CGNAT), действующие соединения не трогаются, выключение убирает таблицу — проверено настоящим запуском в CI. Доступность панели после включения отдельно не проверяется.

> Защита nftables; ограничение новых соединений; защита от сканирования и перебора; отдельная таблица; не ломать ufw/CrowdSec; whitelist SSH и необходимого CGNAT; сохранять действующие сессии; проверить доступность панели; rollback.

### REQ-NODE-0022 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Danger Zone → Remove Component (строка 541). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`.
- Примечание: Удаляются по одному: панель (после копии её базы), страница подписки, Caddy, нода, сайт SelfSteal, Xray Checker; MTProto — выключением модуля. Бот и статус-страница — части магазина, а не сервера ноды, отдельной операции для них здесь нет.

> Удалять только выбранный компонент: бот, ноду, status page, MTProto или другой модуль. Не затрагивать остальные сервисы.

### REQ-NODE-0023 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Danger Zone → Clean Server (строка 545). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`; `tests/test_rw_node_modules.py`; `services/backend/app/rw_plan.py`.
- Примечание: Полная очистка требует ввода имени сервера и подтверждения 2FA, пишется в журнал. Показ полного списка удаляемых ресурсов и проверка наличия копии перед очисткой ещё не сверены. 17.11.2026: план действия «Удаление» перечисляет каждый ресурс (база панели и каталог компонента) и что остаётся. Копия базы панели снимается и шифруется до первого compose_down; установка только из ноды копии панели не требует. Проверено tests/test_rw_node_modules.py::test_remove_names_every_resource_and_copies_the_panel_first. Тома и файлы на сервере не удаляются, отдельной проверки уже существующей копии до запуска плана нет. Статус остаётся PARTIAL.

> Полное удаление Remnawave, нод, контейнеров, конфигураций и связанных компонентов. Необратимая операция: повторное подтверждение; точный сервер; список ресурсов; проверка backup; журнал; проверка полномочий.

### REQ-NODE-0024 — `PASS`

- Источник: Часть I → Server Installation Maintenance → Danger Zone → Rule (строка 549). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`.

> Не путать удаление одного компонента с полной очисткой сервера.

### REQ-NODE-0025 — `PASS`

- Источник: Часть I → Server Installation Maintenance → Protocol Switch Repair (строка 554). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`; `apps/lucy-admin/web/src/protocol-switch.tsx`; `apps/lucy-admin/web/e2e/protocol-switch.spec.ts`.

> Последовательные этапы: чтение текущего транспорта; смена протокола inbound; обновление hosts; проверка реконнекта нод. Каждый этап показывает состояние, индикатор, журнал, ошибку, результат, время, диагностику. Определить inbound/profile; обновить и применить; обновить hosts; дождаться реконнекта; проверить все ноды; сохранить старый и новый транспорт. Не объявлять успех до проверок.

### REQ-NODE-0026 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Node Reconnect (строка 558). Продукт: Все три.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`; `apps/lucy-admin/web/src/protocol-switch.tsx`; `docs/PROTOCOL_SWITCH.md`.
- Примечание: Таблица нод после смены протокола есть: номер, страна, имя, состояние, транспорт, время, причина, итог. Проверяется подключение ноды к панели с новым профилем, а не трафик клиента через ноду. После других массовых операций таблица не показывается.

> После смены протокола/массовой операции проверить все ноды: номер; страна; имя; online/offline; транспорт; время; ошибка; итог. Проверять не только SSH, но и реальный VPN-транспорт.

### REQ-NODE-0027 — `PARTIAL`

- Источник: Часть I → Server Installation Maintenance → Common Acceptance (строка 562). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_plan.py`; `services/backend/app/rw_steps.py`; `tests/test_rw_installer.py`; `tests/test_install_catalogue.py`; `docs/SERVER_PORTS.md`.
- Примечание: У модулей по SSH: план, подтверждение, шаги с проверкой, журнал, откат; каждая карточка ведёт к работающему месту (тест). Единой предварительной проверки ресурсов и свободных портов перед каждой операцией нет (порты проверяются у MASQUE и при установке).

> Для каждой операции: предварительная проверка; выбор серверов; совместимость; свободные порты и ресурсы; backup; план; последствия; прогресс; журнал; проверка результата; rollback; документация. Не допускать фиктивных кнопок.

### REQ-NODE-0028 — `PASS`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Note (строка 1282). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`.

> Ниже зафиксированы требования, извлечённые из присланных пользователем скриншотов раздела «Установка». Они являются самостоятельными критериями приёмки.

### REQ-NODE-0029 — `PASS`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Page Heading (строка 1286). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`.

> «Обслуживание и защита» — поддержание сервера в рабочем состоянии и сохранение данных перед изменениями.

### REQ-NODE-0030 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Intro Bullets (строка 1290). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`; `apps/lucy-admin/web/src/install-hub.tsx`.
- Примечание: Группа «Обслуживание и защита» содержит HTTPS и статус, оповещения, копии, защиту и ускорение. Вводного списка из трёх пунктов, как на снимке владельца, над группой нет.

> HTTPS и мониторинг; резервные копии; оптимизация и защита.

### REQ-NODE-0031 — `PASS`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Server Context (строка 1294). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`; `apps/lucy-admin/web/src/install-hub.tsx`.

> Показывать, какой сервер выбран. Сертификаты, ускорение и защита должны настраиваться именно на выбранном сервере. У каждой операции отображать способ выполнения, например SSH, и реальный целевой сервер.

### REQ-NODE-0032 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Cards → HTTPS для этой панели (строки 1299–1301). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_domains.py`; `tests/test_install_catalogue.py`; `services/backend/app/install_catalogue.py`.
- Примечание: Домен и сертификат панели, DNS, выпуск по требованию, срок сертификата и оповещение, смена домена с сохранением прежнего. Обнаружение занятого 443 с предложением другого порта и проверка порта 80 для ACME перед выпуском не сверены. Вживую на VPS не проверено. Связано с REQ-NODE-0015.

> `id` = `panel-https`
> Перевод панели с http://IP:порт на HTTPS по домену. Установка на сервер панели. Если 443 занят нодой, selfsteal или другим web-сервером, предложить другой свободный порт; для ACME проверить требуемый свободный порт 80. Обнаружить конфликт, не перезаписывать чужой web server.

### REQ-NODE-0033 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Cards → Статус-страница VPN (строки 1304–1306). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/status_page.py`; `tests/test_status_and_regional_pricing.py`; `services/backend/app/install_catalogue.py`.
- Примечание: Публичная страница статуса на своём домене: состояние сервисов и инциденты, без внутренних адресов. Проверка нод тестовым трафиком и задержка на странице не сверены — источник состояния нод нужно сверить с Xray Checker. Связано с REQ-NODE-0016.

> `id` = `vpn-status-page`
> Публичная status page для клиентов; проверка каждого конфига реальным трафиком; online и latency; установка в один клик; собственный домен; безопасное публичное отображение без раскрытия внутренней информации.

### REQ-NODE-0034 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Cards → Ускорение BBR / BBR3 (строки 1309–1311). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_steps.py`; `tests/test_rw_server_modules.py`; `tests/live/test_node_modules_live.py`.
- Примечание: Перед включением BBR определяются виртуализация и ядро; на OpenVZ и LXC шаг пропускается с объяснением; результат проверяется, выключение возвращает прежнее — проверено на живой машине CI. Отдельной поддержки BBR3 нет. Связано с REQ-NODE-0017.

> `id` = `bbr`
> Проверить ядро и виртуализацию до изменений; применить только поддерживаемую настройку TCP; не менять VPN-конфигурацию; показать фактический результат.

### REQ-NODE-0035 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Cards → Настроить автобекапы (строки 1314–1316). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_snapshots.py`; `services/backend/app/telegram_backup.py`; `tests/test_install_catalogue.py`; `scripts/ci/restore-drill.sh`.
- Примечание: Копии по расписанию (по умолчанию каждый час) с шифрованием, ротацией, проверкой восстановления, копией в S3 и Telegram, оповещением по RPO; ежедневные снапшоты панели. Проверка восстановления идёт в CI на базе магазина; восстановление базы панели на настоящем сервере не проверено. Связано с REQ-NODE-0018.

> `id` = `automatic-backups`
> Ежедневный дамп БД Remnawave (Postgres) плюс конфигурации, ротация, локальная копия и off-site копия в Telegram/поддерживаемом хранилище; расписание, журнал, уведомления и тест восстановления.

### REQ-NODE-0036 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Cards → Снапшот сервера — скачать (строки 1319–1321). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_snapshots.py`; `tests/test_install_catalogue.py`.
- Примечание: Снапшот: база панели и файлы компонентов, шифрование в магазине, скачивание с подтверждением 2FA, запись в журнал. Контрольная сумма для скачанного архива и срок хранения временного файла не сверены. Связано с REQ-NODE-0019.

> `id` = `snapshot-download`
> Архив дампа БД Remnawave и всех необходимых конфигураций; скачивание инициируется из панели на устройство пользователя; checksum, контроль доступа, срок хранения и безопасное удаление временного архива.

### REQ-NODE-0037 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Cards → CrowdSec — защита от брутфорса (строки 1324–1326). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_netmods.py`; `scripts/ci/crowdsec-check.sh`; `tests/test_rw_netmods.py`; `docs/CROWDSEC.md`.
- Примечание: Есть: установка, блокировка перебора SSH и сканеров, блокировщик nftables, общий список блокировок по желанию, белый список, список блокировок и снятие ложной блокировки из панели, полное удаление — проверено настоящей установкой в CI. Нет: уведомлений о блокировках и сценариев для журналов веб-сервера.

> `id` = `crowdsec`
> Установка CrowdSec; обнаружение brute force и сканеров SSH/web; community blocklist при соблюдении условий; bouncer; журнал, метрики, уведомления, защита от ложных блокировок.

### REQ-NODE-0038 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Cards → HUBGuard — защита nftables (строки 1329–1331). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_netmods.py`; `scripts/ci/netmods-check.sh`; `tests/test_rw_netmods.py`.
- Примечание: Отдельная таблица nftables, лимит новых соединений с адреса, бан на 10 минут, белый список (магазин, панель, администратор, CGNAT), действующие соединения не трогаются, выключение убирает таблицу — проверено настоящим запуском в CI. Доступность панели после включения отдельно не проверяется.

> `id` = `hubguard`
> Ограничение новых соединений на портах ноды; autoban сканеров и перебора; собственная таблица inet hubguard; не ломать ufw и CrowdSec; добавить SSH-адрес администратора и необходимые CGNAT-адреса в whitelist; не обрывать текущую сессию.

### REQ-NODE-0039 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Danger Zone Exact → Remove Component (строка 1338). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`.
- Примечание: Удаляются по одному: панель (после копии её базы), страница подписки, Caddy, нода, сайт SelfSteal, Xray Checker; MTProto — выключением модуля. Бот и статус-страница — части магазина, а не сервера ноды, отдельной операции для них здесь нет. Связано с REQ-NODE-0022.

> Снять с сервера ОДИН компонент (например, бот, ноду, status page, MTProto), не трогая остальные. Ясно объяснить, что это не полная очистка сервера.

### REQ-NODE-0040 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Danger Zone Exact → Clean Server (строка 1342). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`; `tests/test_rw_node_modules.py`; `services/backend/app/rw_plan.py`.
- Примечание: То же, что REQ-NODE-0023. 17.11.2026: план действия «Удаление» перечисляет каждый ресурс (база панели и каталог компонента) и что остаётся. Копия базы панели снимается и шифруется до первого compose_down; установка только из ноды копии панели не требует. Проверено tests/test_rw_node_modules.py::test_remove_names_every_resource_and_copies_the_panel_first. Тома и файлы на сервере не удаляются, отдельной проверки уже существующей копии до запуска плана нет. Статус остаётся PARTIAL.

> Полностью удалить Remnawave, ноду, контейнеры и конфигурации. Необратимо. Требовать точный выбор сервера, перечень удаляемых ресурсов, проверку backup и повторное подтверждение.

### REQ-NODE-0041 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Server Maintenance Screenshot Acceptance → Operation Ui (строка 1347). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`; `apps/lucy-admin/web/src/install-hub.tsx`.
- Примечание: То же, что REQ-NODE-0004; каждая кнопка вызывает настоящую операцию (тест `test_every_card_leads_to_a_working_place`).

> В карточке: категория/тип «Обслуживание сервера»; способ выполнения; иконка; заголовок; описание; кнопка «Установить»/«Скачать»; ход выполнения; журнал; результат; ошибка и диагностика. Кнопка должна вызывать реальную операцию и быть защищена от повторного нажатия.

### REQ-NODE-0042 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Protocol Repair → Title (строка 1356). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `apps/lucy-admin/web/src/protocol-switch.tsx`; `apps/lucy-admin/web/e2e/protocol-switch.spec.ts`.

> Починка блока: смена протокола

### REQ-NODE-0043 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Protocol Repair → Stage (строка 1362). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`.

> Чтение текущего транспорта.

### REQ-NODE-0044 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Protocol Repair → Stage (строка 1366). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`.

> Смена протокола inbound.

### REQ-NODE-0045 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Protocol Repair → Stage (строка 1370). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`.

> Обновление hosts.

### REQ-NODE-0046 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Protocol Repair → Stage (строка 1374). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`.

> Проверка реконнекта нод.

### REQ-NODE-0047 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Protocol Repair → Example Observed State (строка 1379). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`.

> В пользовательском интерфейсе отображался inbound STEAL-T12 в профиле узла; исходный транспорт gRPC, целевой xHTTP. Это пример диагностического сценария, а не фиксированное имя для всех серверов.

### REQ-NODE-0048 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Protocol Repair → Stage Detail (строка 1383). Продукт: Все три.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`; `apps/lucy-admin/web/src/protocol-switch.tsx`.
- Примечание: Все шаги есть. Итоговый транспорт в таблице — тот, что записан в профиль; фактический транспорт на самой ноде не измеряется. На настоящей панели не проверено: O1.

> Показать текущий профиль и inbound; прочитать фактический транспорт; обновить профиль Remnawave; инициировать корректное применение/перегенерацию конфигурации; обновить hosts; дождаться переподключения; проверить каждую ноду и итоговый транспорт.

### REQ-NODE-0049 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Protocol Repair → Progress Ui (строка 1387). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `apps/lucy-admin/web/src/protocol-switch.tsx`; `apps/lucy-admin/web/e2e/protocol-switch.spec.ts`.

> Общий статус; зелёные/ошибочные этапы; раскрываемый лог каждого этапа; временные метки; прогресс; ссылка «К списку»; возможность безопасного просмотра деталей.

### REQ-NODE-0050 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Protocol Repair → Rollback (строка 1391). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`.

> Сохранить старую конфигурацию и транспорт; при ошибке восстановить исходное состояние, если это безопасно; не оставлять часть нод на несовместимых параметрах.

### REQ-NODE-0051 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Protocol Repair → Observed Result Example (строка 1395). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`; `apps/lucy-admin/web/src/protocol-switch.tsx`.

> В одном из показанных тестов обновился один hosts entry, а проверка сообщила об online-статусе 11 из 18 нод; это не считать универсальной нормой. Всегда показывать фактическое количество проверенных, online и offline нод.

### REQ-NODE-0052 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Node Reconnect Matrix (строка 1400). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`; `apps/lucy-admin/web/src/protocol-switch.tsx`; `apps/lucy-admin/web/e2e/protocol-switch.spec.ts`.

> Отображать порядковый номер; страну; название ноды; статус online/offline; транспорт; причину ошибки; время проверки. Проверять все ноды, а не только первые несколько.

### REQ-NODE-0053 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Network And Censorship Diagnostics → Rkn Context (строка 1458). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/block_monitor.py`; `tests/test_block_monitor.py`; `tests/test_filter_geo_ripe.py`; `services/backend/app/install_catalogue.py`.
- Примечание: «Доступность нод»: проверки из разных сетей и RIPE Atlas, монитор блокировок. Различение блокировки одного адреса и подсети /24 отдельно не сверено. Вживую на VPS не проверено.

> Пользователь ранее описывал изменения фильтрации с 20.09.2026 и необходимость диагностировать адресные блокировки /32 и возможные блокировки подсетей /24. Проверять фактическую доступность из нескольких независимых сетей/регионов, SSH, ICMP, TCP и прохождение трафика; не делать вывод по одному ping.

### REQ-NODE-0054 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Network And Censorship Diagnostics → Symptoms (строка 1462). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/block_monitor.py`; `tests/test_block_monitor.py`; `services/backend/app/rw_netmods.py`.
- Примечание: Монитор блокировок и MSS clamp есть. Диагностика по слоям (DNS, маршрут, TCP, TLS, обрыв после объёма, MTU) одним отчётом не собрана.

> Один IP может быть недоступен целиком; при других сценариях TCP может устанавливаться, но поток обрываться/дропаться после определённого объёма. Различать DNS, IP/route, TCP handshake, TLS, DPI/traffic filtering, firewall, MTU/MSS и проблемы самого узла.

### REQ-NODE-0055 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Network And Censorship Diagnostics → Status Communications (строка 1466). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/status_page.py`; `tests/test_incident_mode_maintenance.py`; `docs/BRAND_COPY.md`.
- Примечание: Инциденты и режим технических работ объявляет владелец; сами собой уведомления о блокировках клиентам не уходят, обещаний обхода в текстах нет. Готовых шаблонов сообщения «по подтверждённым данным» нет.

> Готовить уведомления клиентам только по подтверждённым данным. Если сервис не затронут — не заявлять о проблеме; техническое объяснение делать кратким и понятным. Не обещать обход любых блокировок.

### REQ-NODE-0056 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1572). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_netmods.py`; `scripts/ci/netmods-check.sh`; `services/backend/app/rw_steps.py`.
- Примечание: Файл подкачки с проверкой свободного места и vm.swappiness — есть, проверено настоящим запуском в CI. Из sysctl — только подкачка и BBR; общего раздела настроек sysctl нет.

> - swap и sysctl;

### REQ-NODE-0057 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1573). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_ports.py`; `scripts/ci/ports-check.sh`; `docs/SERVER_PORTS.md`.
- Примечание: Порты серверов открываются при установке и из панели (ufw, firewalld, iptables, nftables); iptables и nftables проверены настоящим запуском в CI, ufw и firewalld — нет. Вживую на VPS не проверено.

> - HTTPS ports;

### REQ-NODE-0058 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1574). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_domains.py`; `tests/test_install_catalogue.py`; `services/backend/app/rw_netmods.py`; `tests/test_rw_netmods.py`.
- Примечание: Смена домена панели с сохранением прежнего для подписок и автоподбор SNI для REALITY есть. Перенос SNI на всех хостах одной операцией не сверен. Вживую на VPS не проверено.

> - миграция домена и SNI;

### REQ-NODE-0059 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1575). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_protocol_switch.py`; `tests/test_rw_protocol_switch.py`; `services/backend/app/block_monitor.py`.
- Примечание: «Починка блока: смена протокола» с откатом одной кнопкой — проверено на модели панели. Смена адреса заблокированного узла остаётся ручной. Вживую на VPS не проверено.

> - ремонт заблокированного узла;

### REQ-NODE-0060 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1576). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_extensions.py`; `tests/test_rw_extensions.py`.
- Примечание: Каскад сделан мостом Shadowsocks между двумя нодами через API панели, не HAProxy. Цепочки из 2–3 нод и проверки каждого звена нет. Связано с REQ-NODE-0006.

> - каскадирование HAProxy на 2–3 узла;

### REQ-NODE-0061 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1577). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_steps.py`; `tests/test_cloudflare_cdn.py`; `services/backend/app/install_catalogue.py`.
- Примечание: Cloudflare CDN включается и выключается модулем, проверено на модели API Cloudflare. Отдельной диагностики CDN (что отвечает край, что — источник) нет.

> - CDN diagnostics;

### REQ-NODE-0062 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1578). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_netmods.py`; `scripts/ci/mtproto-check.sh`; `tests/test_rw_netmods.py`.
- Примечание: Установка на выбранную ноду, FakeTLS, ссылка tg:// после установки, удаление модуля, порт открывается сам — проверено настоящим запуском в CI. Проверка доступности прокси снаружи после установки и работа с настоящим Telegram не проверены. Связано с REQ-NODE-0005.

> - MTProto Proxy;

### REQ-NODE-0063 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1579). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_netmods.py`; `scripts/ci/geo-check.sh`; `tests/test_rw_netmods.py`.
- Примечание: Российские списки geoip/geosite: источник, SHA-256, установка рядом со встроенными, подключение в compose ноды и удаление, обновление по расписанию — проверено настоящим запуском в CI. Копия прежних файлов и откат на неё, версия списка в панели не сверены. Связано с REQ-NODE-0008.

> - GEO, geoip.dat и geosite.dat с checksum и rollback;

### REQ-NODE-0064 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1580). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_extensions.py`; `tests/test_rw_extensions.py`.
- Примечание: Блокировка рекламы правилом Xray есть (REQ-NODE-0009). AdGuard Home нет.

> - Xray AdBlock и AdGuard Home;

### REQ-NODE-0065 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1581). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`; `services/backend/app/rw_selfsteal.py`.
- Примечание: «Анти-РКН: чек-лист нод»: свой сайт, проверка снаружи, порт ноды, отпечаток, запасной протокол, защита — и что исправить; панель ничего не обещает. Отдельных проверок редиректа 301 с порта 80, HSTS и версий TLS 1.2/1.3 в чек-листе нет. Вживую на VPS не проверено. Связано с REQ-NODE-0011.

> - RKN diagnostics: 443, selfsteal, 80/301, TLS 1.2/1.3, HSTS, Trojan, VLESS/Vision;

### REQ-NODE-0066 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1582). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_netmods.py`; `scripts/ci/netmods-check.sh`; `tests/test_rw_netmods.py`.
- Примечание: MTU пути до 1.1.1.1 и 77.88.8.8 измеряется, MSS рассчитывается и включается только при необходимости, сохраняется после перезагрузки, нода не перезапускается — проверено настоящим запуском в CI. Проверки соединений клиентов после включения нет; других контрольных адресов нет.

> - MSS clamp и MTU;

### REQ-NODE-0067 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1583). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_steps.py`; `scripts/ci/node-port-guard.sh`; `tests/test_admin_ssh_ip.py`; `infrastructure/deployment/install-vps.sh`.
- Примечание: Служебный порт нод — только для панели, с автоснятием правила; SSH сервера магазина — только с адреса владельца по вопросу установщика (по умолчанию «нет»), правило не применяется, если отрезало бы текущую сессию. Проверено в CI. Вживую на VPS не проверено.

> - ограничение SSH доступа к панели с безопасным rollback;

### REQ-NODE-0068 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1584). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_torrent_ban.py`; `tests/test_rw_torrent_ban.py`; `apps/lucy-admin/web/e2e/torrent-ban.spec.ts`; `services/backend/app/torrent_detection.py`; `tests/test_torrent_detection.py`; `docs/TORRENT_BAN.md`.
- Примечание: Временный бан адреса с автоматическим снятием включается одной кнопкой в «Торренты на узлах»: это плагин Torrent Blocker ноды (nftables), срок, список исключений, выбор нод, журнал блокировок. Счётчики, уведомления и учёт нарушений есть. На настоящей ноде блокировка и её снятие не проверены: нет VPS. Связано с REQ-NODE-0014.

> - временная блокировка torrent IP через nftables/iptables;

### REQ-NODE-0069 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1585). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_netmods.py`; `scripts/ci/netmods-check.sh`; `scripts/ci/crowdsec-check.sh`; `tests/test_install_catalogue.py`.
- Примечание: CrowdSec — частично (REQ-NODE-0020). Защита nftables и снапшоты есть и проверены.

> - CrowdSec, HUBGuard, nftables, backup snapshots;

### REQ-NODE-0070 — `PASS`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1586). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/install_catalogue.py`; `tests/test_install_catalogue.py`; `apps/lucy-admin/web/e2e/install-hub.spec.ts`.

> - безопасное удаление отдельного компонента и отдельный сценарий полной очистки сервера;

### REQ-NODE-0071 — `PARTIAL`

- Источник: Часть II → II.2. Дополнительные серверные операции, которые нельзя потерять (строка 1587). Продукт: Все три.
- Платформы: server, services/backend/API, Web.
- Доказательство: `services/backend/app/rw_steps.py`; `tests/test_rw_node_modules.py`.
- Примечание: Xray Checker проверяет каждый сервер подписки настоящим соединением. Внешний адрес выхода и разбор по этапам (DNS, маршрут, подключение) магазин сам не показывает. Вживую на VPS не проверено. Связано с REQ-NODE-0007.

> - реальный тест трафика через клиентскую подписку.


## Автовыбор

### REQ-AUTO-0001 — `PARTIAL`

- Источник: Часть I → Auto Selection → Purpose (строка 569). Продукт: Все три.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/src/autoselect.tsx`; `docs/AUTO_SELECTION.md`.
- Примечание: Проверено на модели панели. На настоящей панели Remnawave и в приложениях клиентов не проверено: нужен VPS (O1).

> Полноценный пул автовыбора VPN-ноды.

### REQ-AUTO-0002 — `PARTIAL`

- Источник: Часть I → Auto Selection → Modes → server-side (строка 575). Продукт: Все три.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `docs/AUTO_SELECTION.md`.
- Примечание: Панель формирует отдельную плитку и шаблон с балансировщиком; узел по этому шаблону выбирает ядро Xray в приложении клиента. Выбора узла на самом сервере при выдаче подписки нет. Проверено на модели панели. На настоящей панели Remnawave и в приложениях клиентов не проверено: нужен VPS (O1).

> Панель/сервер выбирает ноду и формирует подписку или отдельную плитку.

### REQ-AUTO-0003 — `PARTIAL`

- Источник: Часть I → Auto Selection → Modes → client-side (строка 579). Продукт: Все три.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/ConfigBuilder.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/ConfigBuilderTest.kt`; `tests/test_requirement_batch_client_ops.py`.
- Примечание: Android при нескольких серверах ставит балансировщик leastPing. Отдельного iOS-конфигуратора в дереве нет, на устройстве выбор не прогонялся.

> Ноду выбирает сам VPN-клиент.

### REQ-AUTO-0004 — `PASS`

- Источник: Часть I → Auto Selection → Modes → Rule (строка 583). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `docs/AUTO_SELECTION.md`; `apps/lucy-admin/web/src/autoselect.tsx`.

> Не смешивать серверный и клиентский автовыбор.

### REQ-AUTO-0005 — `PASS`

- Источник: Часть I → Auto Selection → Delivery → separate-tile (строка 590). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`.

> Отдельная плитка «Автовыбор»; обычные ноды могут отображаться отдельно.

### REQ-AUTO-0006 — `PASS`

- Источник: Часть I → Auto Selection → Delivery → all-list (строка 594). Продукт: Все три.
- Доказательство: `services/backend/app/rw_extensions.py`; `tests/test_rw_extensions.py`; `tests/live/test_remnawave_live.py`; `tests/test_rw_autoselect.py`; `docs/AUTO_SELECTION.md`.
- Примечание: Старый режим «Весь список» пул не меняет: узлы остаются в списке, пока не включено скрытие (тесты пула). Заготовка балансировщика для шаблона Xray JSON — в «Расширения Remnawave → Готовые фрагменты»; тест проверяет, что это целый балансировщик (observatory и balancer над одними outbound, запасной direct), а живой тест в CI записывает её в шаблон настоящей панели Remnawave в контейнере. Плитка пула раздаётся только в формате Xray JSON, если узлы не скрыты.

> Старый режим «Весь список»; балансировка только при поддержке формата.

### REQ-AUTO-0007 — `PASS`

- Источник: Часть I → Auto Selection → Algorithms → leastPing (строка 601). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`.

> По минимальной задержке.

### REQ-AUTO-0008 — `PASS`

- Источник: Часть I → Auto Selection → Algorithms → leastLoad (строка 605). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`.

> По минимальной нагрузке.

### REQ-AUTO-0009 — `PASS`

- Источник: Часть I → Auto Selection → Algorithms → roundRobin (строка 609). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`.

> По кругу.

### REQ-AUTO-0010 — `PASS`

- Источник: Часть I → Auto Selection → Algorithms → random (строка 613). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`.

> Случайно.

### REQ-AUTO-0011 — `PASS`

- Источник: Часть I → Auto Selection → Algorithms → Rule (строка 617). Продукт: Все три.
- Доказательство: `docs/AUTO_SELECTION.md`; `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`.

> Для каждого алгоритма определить входные данные, выбор, недоступность, обновление метрик, равные значения и fallback.

### REQ-AUTO-0012 — `PASS`

- Источник: Часть I → Auto Selection → Management (строка 622). Продукт: Все три.
- Доказательство: `services/backend/app/rw_autoselect.py`; `apps/lucy-admin/web/src/autoselect.tsx`; `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`.
- Примечание: Есть: включение, отключение («Убрать плитку»), «Обновить пул», «Сбросить шаблон» (с v28.159.0: шаблон пула пишется заново из Default и сохранённого выбора, плитка и скрытые узлы не меняются, повтор ничего не пишет), удаление плитки, имя, алгоритм, выбор узлов, «Выбрать все» и «Снять все», скрытие, состав, доступность. Проверено тестами на модели панели Remnawave; на настоящей панели — нужен VPS (O1).

> Включение; отключение; обновление; сброс шаблона; удаление плитки; имя; алгоритм; выбор нод; массовое включение/исключение; скрытие; состав; доступность.

### REQ-AUTO-0013 — `PARTIAL`

- Источник: Часть I → Auto Selection → Hide Nodes (строка 626). Продукт: Все три.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/src/autoselect.tsx`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`.
- Примечание: На модели Remnawave проверены скрытие и возврат узлов, восстановление после внешнего изменения видимости и повтор после отказа панели. Узлы, скрытые владельцем до включения пула, остаются скрытыми. Ограничения форматов показаны в интерфейсе. Обновление подписки в реальных клиентах Clash, sing-box и Base64 ещё не проверено.

> Опция «Скрыть узлы пула из списка приложения»: при включении клиент видит только плитку «Автовыбор»; при выключении узлы возвращаются после обновления подписки. Проверить Clash, sing-box, Base64 и другие клиенты. Если формат не поддерживает настоящий балансировщик, показать ограничение; не выдавать первую ноду за балансировщик.

### REQ-AUTO-0014 — `PASS`

- Источник: Часть I → Auto Selection → Statistics (строка 630). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/src/autoselect.tsx`.

> Количество нод в подписке и пуле; доступные; выдаваемые; online/offline; исключённые; последняя проверка; актуальность метрик. Только реальные данные.

### REQ-AUTO-0015 — `PASS`

- Источник: Часть I → Auto Selection → Tile (строка 634). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/src/autoselect.tsx`.

> Имя; иконка; алгоритм; ноды; видимость; состояние; отображение клиенту. Пример: ⚡ Автовыбор.

### REQ-AUTO-0016 — `PARTIAL`

- Источник: Часть I → Auto Selection → Failure (строка 638). Продукт: Все три.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `docs/AUTO_SELECTION.md`.
- Примечание: При сохранении и обновлении скрытого пула магазин выбирает хост на связи, при отсутствии подтверждения допускает неизвестный статус. Если все подходящие узлы отключены, запись отклоняется. Журнал фиксирует смену хоста плитки. Переключения Xray на устройстве не подтверждены.

> При недоступности выбранной ноды выбрать доступную; fallback; не выдавать недействительную конфигурацию; записать событие; обновить состояние.

### REQ-AUTO-0017 — `PARTIAL`

- Источник: Часть I → Auto Selection → Tests (строка 642). Продукт: Все три.
- Доказательство: `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`.
- Примечание: На модели панели проверены четыре алгоритма, скрытие и возврат, удаление плитки, смена имени и состава, пустой пул, отключение и восстановление связи, отсутствие доступных узлов и смена адреса плитки. Изменение задержки и нагрузки, реконнект и разные форматы подписки требуют настоящего клиента Xray: O1.

> Все четыре алгоритма; отключение ноды; изменение нагрузки/задержки; обновление подписки; скрытие/возврат; удаление плитки; изменение имени; отсутствие доступных нод; совместимость форматов; реконнект; fallback.

### REQ-AUTO-0018 — `PASS`

- Источник: Часть I → Auto Selection → Documentation (строка 646). Продукт: Все три.
- Названные файлы: `docs/AUTO_SELECTION.md` — есть (`docs/AUTO_SELECTION.md`).
- Доказательство: `docs/AUTO_SELECTION.md`.

> docs/AUTO_SELECTION.md

### REQ-AUTO-0019 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Auto Selection Pool Ui → Heading (строка 1406). Продукт: Все три.
- Платформы: Web.
- Доказательство: `apps/lucy-admin/web/src/autoselect.tsx`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`.

> Пул автовыбора — «быстрейшая нода клиенту».

### REQ-AUTO-0020 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Auto Selection Pool Ui → Actions (строка 1410). Продукт: Все три.
- Доказательство: `services/backend/app/rw_autoselect.py`; `apps/lucy-admin/web/src/autoselect.tsx`; `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`.
- Примечание: Все четыре действия есть на странице: «Сбросить шаблон», «Убрать плитку», «Включить leastPing» (кнопка включения называет выбранный алгоритм), «Обновить пул». Проверено тестами на модели панели; на настоящей панели — O1.

> Сбросить шаблон; убрать плитку; включить leastPing; обновить пул.

### REQ-AUTO-0021 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Auto Selection Pool Ui → Metrics (строка 1414). Продукт: Все три.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/src/autoselect.tsx`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`; `tests/live/test_remnawave_live.py::test_autoselect_rebinds_existing_tile_on_real_panel`; `docs/AUTO_SELECTION.md`.
- Примечание: Реальная панель Remnawave 3.4.11 и публичная подписка Xray JSON подтвердили состав пула, видимость обычных хостов и участие входящего подключения. На 2372fa44711e4a361bb040db1ed4161809a90eb7 задание панели 154351602627 прошло 15/15. Скрытие последнего обычного хоста убрало открытую плитку узла, оба хоста остались в автовыборе, а восстановление видимости вернуло плитку. Chromium проверил представление этих состояний в Lucy Admin на русском и английском языках.

> Видны в подписке X/Y; раздаются клиентам X/Y; у ноды есть открытая плитка; inbound входит в пул. Значения брать из реального состояния.

### REQ-AUTO-0022 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Auto Selection Pool Ui → Mode (строка 1418). Продукт: Все три.
- Доказательство: `docs/AUTO_SELECTION.md`; `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`.

> Отдельная плитка «Автовыбор» (новый режим) либо «Весь список» (старый режим). Обеспечить совместимость и не менять режим без явного действия администратора.

### REQ-AUTO-0023 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Auto Selection Pool Ui → Algorithm Options (строка 1422). Продукт: Все три.
- Платформы: Web.
- Доказательство: `services/backend/app/rw_autoselect.py`; `apps/lucy-admin/web/src/autoselect.tsx`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`.

> По задержке (leastPing); по нагрузке (leastLoad); по кругу (roundRobin); случайно (random).

### REQ-AUTO-0024 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Auto Selection Pool Ui → Tile Name (строка 1426). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`.

> Настраиваемое имя, пример «⚡ Автовыбор».

### REQ-AUTO-0025 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Auto Selection Pool Ui → Hide Pool Nodes (строка 1430). Продукт: Все три.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/src/autoselect.tsx`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`.
- Примечание: Переключатель есть, скрытие и возврат проверены на модели панели. Возврат узлов у настоящего клиента после обновления подписки не проверен: O1.

> Переключатель скрытия узлов пула из списка приложения. При включении клиенты видят только плитку; при выключении обычные узлы возвращаются после обновления подписки.

### REQ-AUTO-0026 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Auto Selection Pool Ui → Client Compatibility Warning (строка 1434). Продукт: Все три.
- Платформы: Web.
- Доказательство: `apps/lucy-admin/web/src/autoselect.tsx`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`; `docs/AUTO_SELECTION.md`.

> В Clash/sing-box/Base64 и других форматах может отсутствовать поддержка настоящего балансировщика. В таком случае честно объяснить, что плитка может вести на первый узел пула; не заявлять полноценный клиентский балансировщик.

### REQ-AUTO-0027 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Auto Selection Pool Ui → Explanation (строка 1438). Продукт: Все три.
- Доказательство: `docs/AUTO_SELECTION.md`; `apps/lucy-admin/web/src/autoselect.tsx`.

> Панельный автовыбор выбирает ноду на серверной стороне; «Автовыбор в приложении» выбирает клиент. Отдельная плитка означает, что клиент видит одну плитку «Автовыбор» плюс обычные ноды, если скрытие не включено.

### REQ-AUTO-0028 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Auto Selection Pool Ui → Node Table (строка 1442). Продукт: Все три.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/src/autoselect.tsx`.
- Примечание: Есть: галочка, страна с флагом, имя, состояние, признак «раздаётся», число клиентов. Задержки и нагрузки по узлам нет: их измеряет приложение клиента, панели они неизвестны. Время проверки одно на всю страницу.

> Чекбокс включения ноды в пул; флаг/страна; имя; статус online; признак «раздаётся»; число пользователей; доступность; задержка/нагрузка; последняя проверка.

### REQ-AUTO-0029 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Auto Selection Pool Ui → Observed Example (строка 1446). Продукт: Все три.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`.

> В показанном интерфейсе было 11/11 видимых в подписке и 11/11 раздаваемых; пример пула включал Германию №1, Чехию №1 и Нидерланды №2. Эти числа и страны не являются константами — только динамические данные.

### REQ-AUTO-0030 — `PASS`

- Источник: Часть I → Completeness Supplement → Protocol Switch And Node Pool Screenshot Acceptance → Auto Selection Pool Ui → Retry (строка 1450). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`.

> Повторный запуск обновляет пул по отмеченным галочкам; проверить идемпотентность и корректное сохранение настроек.

### REQ-AUTO-0031 — `PASS`

- Источник: Часть II → II.3. Автовыбор узлов — уточнения из скриншотов/описаний (строка 1590). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/src/autoselect.tsx`.

> - Пул должен показывать число узлов в подписке и пуле, доступные/выдаваемые, online/offline, исключённые, последнюю проверку и актуальность метрик.

### REQ-AUTO-0032 — `PASS`

- Источник: Часть II → II.3. Автовыбор узлов — уточнения из скриншотов/описаний (строка 1591). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/src/autoselect.tsx`.

> - Плитка имеет имя, иконку, алгоритм, список узлов, видимость и состояние; пример имени — `⚡ Автовыбор`.

### REQ-AUTO-0033 — `PARTIAL`

- Источник: Часть II → II.3. Автовыбор узлов — уточнения из скриншотов/описаний (строка 1592). Продукт: Все три.
- Доказательство: `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`; `docs/AUTO_SELECTION.md`.
- Примечание: Проверены замена адреса существующей плитки и запись UUID выбранного хоста на модели панели. События выбора узла самим клиентом Xray остаются непроверенными.

> - При недоступности выбранной ноды выполнить fallback на доступную, не выдавать недействительную конфигурацию, записать событие.

### REQ-AUTO-0034 — `PARTIAL`

- Источник: Часть II → II.3. Автовыбор узлов — уточнения из скриншотов/описаний (строка 1593). Продукт: Все три.
- Доказательство: `tests/test_rw_autoselect.py`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`.
- Примечание: На модели панели проверены четыре алгоритма, скрытие и возврат, удаление плитки, смена имени и состава, пустой пул, отключение и восстановление связи, отсутствие доступных узлов и смена адреса плитки. Изменение задержки и нагрузки, реконнект и разные форматы подписки требуют настоящего клиента Xray: O1. Связано с REQ-AUTO-0017.

> - Проверить все алгоритмы: leastPing, leastLoad, roundRobin, random; отключение узла; изменение метрик; обновление подписки; скрытие/возврат; удаление плитки; переименование; отсутствие доступных узлов; совместимость форматов; reconnect и fallback.

### REQ-AUTO-0035 — `PASS`

- Источник: Часть II → II.3. Автовыбор узлов — уточнения из скриншотов/описаний (строка 1594). Продукт: Все три.
- Платформы: Web, services/backend/API.
- Доказательство: `apps/lucy-admin/web/src/autoselect.tsx`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`; `services/backend/app/rw_autoselect.py`; `tests/test_rw_autoselect.py`.

> - Если формат клиента не поддерживает настоящий балансировщик, честно показать ограничение; не выдавать первую ноду за полноценный балансировщик.


## Инфраструктура, установщик, копии

### REQ-INFRA-0001 — `PARTIAL`

- Источник: Часть I → Additional Infrastructure → Items (строка 653). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `services/backend/app/install_catalogue.py`; `services/backend/app/rw_netmods.py`; `services/backend/app/rw_plan.py`; `services/backend/app/rw_ports.py`; `services/backend/app/rw_torrent_ban.py`; `services/backend/app/rw_extensions.py`; `services/backend/app/rw_autoselect.py`; `services/backend/app/rw_domains.py`; `docs/SERVER_PORTS.md`.
- Примечание: Есть в коде: swap, sysctl/BBR, порты HTTPS (rw_ports), автовыбор, смена домена и SNI, каскад мостом Shadowsocks, CDN, MTProto, гео-списки, снимки, CrowdSec, nftables, Torrent Blocker, MSS clamp, антицензура, блокировка рекламы списками, удаление компонента. Нет: AdGuard Home (REQ-NODE-0010), каскад HAProxy на 2–3 ноды (REQ-NODE-0006). На VPS вживую не проверено.

> swap; sysctl; HTTPS ports; auto-select; domain migration; SNI; repair blocked node; cascade; CDN diagnostics; MTProto; GEO; backup snapshots; CrowdSec; nftables; torrent-blocker; MSS clamp; anti-censorship; AdBlock; AdGuard; safe component removal.

### REQ-INFRA-0002 — `PASS`

- Источник: Часть I → Additional Infrastructure → Groups (строка 657). Продукт: Все три.
- Доказательство: `docs/ru/new/BACKLOG.md`.

> O1–O14; N7; N10; N11; N12.

### REQ-INFRA-0003 — `PASS`

- Источник: Часть I → Additional Infrastructure → Rule (строка 661). Продукт: Все три.
- Доказательство: `docs/ru/new/BACKLOG.md`.

> Найти точные исходные формулировки этих задач в backlog, документации, issues, исходных промптах и истории. Не угадывать содержание. Создать реестр с критериями, статусами и доказательствами.

### REQ-INFRA-0004 — `PARTIAL`

- Источник: Часть I → Docker Installer Vps Termux → Checks (строка 728). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `docker-compose.yml`; `tests/test_stage15_install.py`; `tests/test_zero_downtime_deploy.py`; `.github/workflows/ci.yml`.
- Примечание: В docker-compose.yml у служб есть проверки здоровья (14) и политики перезапуска (16), тома, сети, зависимости и переменные окружения; CI проверяет `docker compose config` и поднимает интеграционный стенд. Не сверены по пунктам журналы (ротация) и доступность служб снаружи на живом сервере.

> Dockerfile; Compose; volumes; networks; ports; health checks; restart policies; dependencies; environment; secrets; database; migrations; logs; доступность сервисов.

### REQ-INFRA-0005 — `PARTIAL`

- Источник: Часть I → Docker Installer Vps Termux → Installer (строка 732). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `install.sh`; `scripts/update.sh`; `scripts/rollback.sh`; `scripts/backup.sh`; `scripts/doctor.sh`; `scripts/preflight.sh`; `scripts/ci/restore-drill.sh`.
- Примечание: Есть установка, обновление с откатом, резервная копия и восстановление (проверяется в CI), проверка окружения и диагностика. Чистая установка и повторный запуск не проверялись на VPS.

> Чистая установка; обновление; повторный запуск; восстановление; backup; rollback; проверка конфигурации; доменов; диагностика.

### REQ-INFRA-0006 — `PASS`

- Источник: Часть I → Docker Installer Vps Termux → Vps (строка 736). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `docs/INSTALLATION.md`; `docs/ru/new/DEPLOYMENT_AGENT.md`.

> Подробная инструкция установки на тестовый VPS.

### REQ-INFRA-0007 — `PARTIAL`

- Источник: Часть I → Docker Installer Vps Termux → Termux (строка 740). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `docs/ru/new/TERMUX_GUIDE.md`.
- Примечание: Пошаговая инструкция для Android/Termux написана (v28.159.0): установка Termux, SSH и ключ, установка в tmux, проверка, обновление, журналы, диагностика. На настоящем телефоне не проверена.

> Android/Termux: инструменты; подключение к VPS; Git; проверка репозитория; установка; запуск; обновление; логи; диагностика. Пошагово для новичка.

### REQ-INFRA-0008 — `PASS`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.1. Установщик (строка 2297). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `infrastructure/deployment/install-status.sh`; `infrastructure/deployment/install-vps.sh`; `tests/test_install_status.py`.
- Примечание: Этапы с машиночитаемым состоянием и ошибкой (v28.159.0); повторный запуск после сбоя продолжает с упавшего этапа без повторных вопросов (v28.159.0, решение владельца 2026-11-14). На VPS не проверено.

> Поддерживать идемпотентные этапы: preflight → environment validation → DNS/ports → secrets → dependencies → database → migrations → services → health checks → admin bootstrap → final report. Каждый этап должен иметь машинно-читаемый статус, лог, понятную ошибку и безопасный повтор.

### REQ-INFRA-0009 — `PASS`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.2. Обновление (строка 2301). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `scripts/github_release_fetch.py`; `release-manifest.template.json`; `tests/test_distribution_update.py`.

> - Проверять совместимость текущей и целевой версии.

### REQ-INFRA-0010 — `PASS`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.2. Обновление (строка 2302). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `scripts/update.sh`; `tests/test_v2018_recovery.py`.

> - Создавать backup до миграции.

### REQ-INFRA-0011 — `PARTIAL`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.2. Обновление (строка 2303). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `scripts/update-space.sh`; `scripts/update.sh`; `tests/test_update_space.py`; `scripts/github_release_fetch.py`.
- Примечание: Свободное место для снимка, дампа и образов проверяется до любых изменений (v28.159.0); недоступный GitHub останавливает обновление до изменений. Доступность реестров образов отдельно не проверяется — сбой сборки откатывает обновление.

> - Проверять свободное место и доступность внешних зависимостей.

### REQ-INFRA-0012 — `PASS`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.2. Обновление (строка 2304). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `services/backend/alembic/env.py`; `scripts/auto_update.py`; `scripts/backup.sh`.

> - Выполнять миграции с блокировкой конкурентного запуска.

### REQ-INFRA-0013 — `PASS`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.2. Обновление (строка 2305). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `scripts/zero-downtime-backend.sh`; `infrastructure/deployment/build-production.sh`; `infrastructure/reverse-proxy/Caddyfile`; `tests/test_zero_downtime_deploy.py`.

> - Поддерживать rolling/blue-green подход, если он совместим с фактической архитектурой.

### REQ-INFRA-0014 — `PASS`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.2. Обновление (строка 2306). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `scripts/update.sh`; `scripts/auto_update.py`; `tests/test_v2018_recovery.py`.

> - При неуспехе останавливать rollout и выполнять документированный rollback.

### REQ-INFRA-0015 — `PARTIAL`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.2. Обновление (строка 2307). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `scripts/update.sh`; `services/backend/alembic/env.py`.
- Примечание: Миграции не откатываются вниз автоматически: при сбое обновления база восстанавливается из копии, снятой перед обновлением и проверенной на непустоту. Отдельной пометки необратимых миграций нет.

> - Не откатывать базу данных автоматически, если миграция необратима или rollback не проверен.

### REQ-INFRA-0016 — `PARTIAL`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.2. Обновление (строка 2308). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `scripts/update.sh`; `scripts/doctor.sh`; `scripts/zero-downtime-backend.sh`.
- Примечание: После обновления — doctor.sh (API, панель, кабинет, Mini App) и /health/ready нового выпуска до переключения. Ключевые E2E-сценарии после выкладки на сервере не запускаются.

> - Проверять post-deploy health и ключевые E2E сценарии.

### REQ-INFRA-0017 — `PARTIAL`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.3. Миграция в монорепозиторий (строка 2312). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/PROJECT_INVENTORY.md`; `docs/PROJECT_FILE_MAP.md`; `docs/MIGRATION_MAPPING.md`; `docs/API_ENDPOINTS.md`.
- Примечание: Опись целевого репозитория есть: файлы, модули, таблицы, маршруты, workflows. Опись источников — только remnawave-manager (меню из 33 пунктов). Нет отдельных списков фоновых задач, вебхуков, ссылок на секреты и целей развёртывания по каждому исходному проекту; lucy-vpn-android недоступен (решение № 16).

> - Создать inventory файлов, модулей, конфигураций, таблиц, endpoints, background jobs, webhooks, cron jobs, secrets references, workflows и deploy targets каждого исходного проекта.

### REQ-INFRA-0018 — `PARTIAL`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.3. Миграция в монорепозиторий (строка 2313). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MIGRATION_MAPPING.md`; `docs/MONOREPO_LAYOUT.md`; `docs/REFERENCE_REPOSITORIES.md`.
- Примечание: Для remnawave-manager записаны репозиторий, ветка, коммит, лицензия, модуль назначения, тесты и итог по каждому пункту меню; для перекладки папок — откуда, куда и выпуск. Для чужих источников записаны только лицензия и запрет копирования (решение № 13), построчной привязки нет.

> - Для каждого компонента зафиксировать source repo/branch/commit, license, destination path, адаптации, тесты и результат.

### REQ-INFRA-0019 — `PASS`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.3. Миграция в монорепозиторий (строка 2314). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/MONOREPO_LAYOUT.md`; `tests/test_layout_stage4.py`.

> - Сохранять Git history, если это возможно и не создаёт конфликтов/рисков.

### REQ-INFRA-0020 — `PARTIAL`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.3. Миграция в монорепозиторий (строка 2315). Продукт: Все три.
- Платформы: all products.
- Доказательство: `tests/test_layout_stage4.py`; `tests/test_layout_stage5.py`; `tests/test_v2018_recovery.py`; `.github/workflows/ci.yml`; `docs/MONOREPO_LAYOUT.md`.
- Примечание: После каждого этапа перекладки идёт тот же полный CI (тесты, сборки Android и iOS, образы, e2e); этапы 4 и 5 проверяют старые пути, обновление и откат на модели (`tests/test_layout_stage4.py`, `tests/test_layout_stage5.py`). Сравнение на установленном сервере (обновление настоящего VPS со старой раскладки) не проводилось: VPS нет (решение № 11).

> - Сравнить поведение до и после миграции.

### REQ-INFRA-0021 — `PASS`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.3. Миграция в монорепозиторий (строка 2316). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `scripts/ci/secret-leak-check.py`; `tests/test_secret_leak_check.py`; `.github/workflows/ci.yml`.

> - Проверить отсутствие случайного попадания `.env`, токенов, приватных ключей, дампов и пользовательских конфигураций.

### REQ-INFRA-0022 — `PASS`

- Источник: Часть IV → 30. Установка, обновления и миграции — расширение → 30.3. Миграция в монорепозиторий (строка 2317). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/OWNER_DECISIONS.md`; `docs/MIGRATION_MAPPING.md`; `docs/MONOREPO_LAYOUT.md`.

> - Не удалять старые проекты/ветки/артефакты без отдельного разрешения.

### REQ-INFRA-0023 — `PASS`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.1. Health и observability (строка 2323). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `services/backend/app/main.py`; `tests/test_diagnostics.py`.

> - Разделить liveness, readiness и dependency health.

### REQ-INFRA-0024 — `PARTIAL`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.1. Health и observability (строка 2324). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `services/backend/app/log_format.py`; `services/backend/app/main.py`; `services/backend/app/errors.py`; `tests/test_ops_alerts.py`.
- Примечание: Есть сквозной X-Request-ID (журналы, ответы, аудит), метрики /metrics, журналы в JSON при LOG_FORMAT=json (v28.159.0). Трассировки (OpenTelemetry) нет.

> - Добавить structured logs, metrics, traces и correlation IDs.

### REQ-INFRA-0025 — `PARTIAL`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.1. Health и observability (строка 2325). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `services/backend/app/host_metrics.py`; `services/backend/app/observability.py`; `services/backend/app/observation_state.py`; `services/backend/app/node_health.py`; `services/backend/app/ops_alerts.py`; `services/backend/app/main.py`; `tests/test_host_metrics.py`; `tests/test_operational_observation_metrics.py`; `docs/OBSERVABILITY.md`.
- Примечание: В /metrics есть перцентили задержки, диск, память, нагрузка CPU, память процесса и пул БД, ошибки, очередь и воркеры. Добавлены агрегаты локальной обработки вебхуков и общие для реплик наблюдения доступности нод и срока сертификатов с возрастом и явными missing/invalid/stale/failed/partial состояниями; отсутствие достоверного наблюдения даёт NaN. Время вебхука отсчитывается от последнего локального приёма или claim, который обновляется при повторе: это не задержка доставки провайдером и не возраст с первого приёма. Полная приёмка всех перечисленных метрик и стоимость запросов на производственном объёме истории событий не подтверждены; статус остаётся PARTIAL.

> - Отслеживать error rate, latency percentiles, throughput, saturation, queue depth, failed jobs, webhook lag, DB pool, disk, memory, CPU, node availability и certificate expiry.

### REQ-INFRA-0026 — `BLOCKED_EXTERNAL`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.1. Health и observability (строка 2326). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `docs/ru/OPERATIONS_MONITORING.md`; `infrastructure/monitoring/prometheus/vpnshop-alerts.yml`; `docs/SLO_BASELINE.md`; `docs/OWNER_DECISIONS.md`.
- Примечание: docs/SLO_BASELINE.md записывает решение № 8 (RPO 1 час, RTO 4 часа) и технические пороги оповещений. Проценты доступности и бюджеты задержки не заданы: базовых замеров на рабочем VPS нет (решение № 11). Статус остаётся BLOCKED_EXTERNAL, пока владелец не согласует цели после этих замеров.

> - Определить SLI/SLO только после измерения baseline и согласования целей; не придумывать SLA.

### REQ-INFRA-0027 — `PARTIAL`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.1. Health и observability (строка 2327). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `services/backend/app/ops_alerts.py`; `services/backend/app/masque_panel.py`; `services/backend/app/rw_drift.py`; `tests/test_ops_alerts.py`.
- Примечание: Оповещения: сбой и непроверяемость копии, нарушение RPO, срок сертификатов доменов магазина (v28.159.0), отключение кассы, недоступность Remnawave и нод, блокировки, сертификат MASQUE. Нет: сбой миграций (бэкенд с упавшей миграцией не стартует и сообщить не может; ловит doctor.sh и откат обновления), инциденты безопасности.

> - Уведомлять о backup failures, certificate expiry, payment provider outage, node degradation, failed migrations и security incidents.

### REQ-INFRA-0028 — `PARTIAL`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.1. Health и observability (строка 2328). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `services/backend/app/ops_alerts.py`; `tests/test_ops_alerts.py`.
- Примечание: Расхождение часов сервера больше минуты — оповещение (сверка с HTTPS-сервером раз в 6 часов, v28.159.0). Часовые пояса расписаний (МСК для ночного автообновления Remnawave) не сверены по всем задачам.

> - Учитывать timezone и clock drift для cron, webhook signature и сертификатов.

### REQ-INFRA-0029 — `PASS`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.2. Backup и disaster recovery (строка 2332). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `docs/ru/DISASTER_RECOVERY.md`.

> - Классифицировать данные по критичности и допустимой потере.

### REQ-INFRA-0030 — `PARTIAL`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.2. Backup и disaster recovery (строка 2333). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `docs/OWNER_DECISIONS.md`; `services/backend/app/ops_alerts.py`; `services/backend/app/backups_api.py`; `tests/test_ops_alerts.py`.
- Примечание: RPO 1 ч и RTO 4 ч согласованы владельцем 2026-11-14; есть расписание «Каждый час» и оповещение при нарушении RPO. Время восстановления (RTO) на VPS не измерено.

> - Установить RPO/RTO только после согласования и тестирования.

### REQ-INFRA-0031 — `PASS`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.2. Backup и disaster recovery (строка 2334). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `scripts/backup.sh`; `scripts/backup_bundle.py`; `tests/test_backup_cli.py`.

> - Защищать backup шифрованием, ограничением доступа и отдельными credentials.

### REQ-INFRA-0032 — `PASS`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.2. Backup и disaster recovery (строка 2335). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `services/backend/app/backups_api.py`; `services/backend/app/telegram_backup.py`; `tests/test_promo_generator_and_tg_backup.py`.
- Примечание: Копии уходят в S3-совместимое хранилище (размер сверяется после загрузки) и/или в Telegram; включается в панели «Резервные копии».

> - Хранить копии отдельно от production host.

### REQ-INFRA-0033 — `PASS`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.2. Backup и disaster recovery (строка 2336). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `scripts/backup.sh`; `services/backend/app/backups_api.py`; `services/backend/app/backup_verify.py`; `services/backend/app/ops_alerts.py`.

> - Проверять checksum, полноту, срок хранения и доступность.

### REQ-INFRA-0034 — `PASS`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.2. Backup и disaster recovery (строка 2337). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `scripts/ci/restore-drill.sh`; `.github/workflows/ci.yml`.

> - Выполнять регулярный restore drill в изолированной среде.

### REQ-INFRA-0035 — `PASS`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.2. Backup и disaster recovery (строка 2338). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `docs/ru/DISASTER_RECOVERY.md`; `docs/ru/BACKUP_CURRENT.md`; `scripts/ci/restore-drill.sh`; `tests/test_recovery_runbook.py`; `services/backend/app/rw_autoupdate.py`; `services/backend/app/rw_steps.py`; `services/backend/app/rw_plan.py`.
- Примечание: Документированы восстановление обеих баз, конфигураций, ключей, внешней панели и нод, переключение и возврат DNS. Восемь проверок сверяют команды с CI, маршрут копий панели и порядок переключения. На изолированном PostgreSQL 19 восстановлены три контрольные базы. Оценена инструкция. Промышленное восстановление, доступность нод, RPO и RTO отдельно не подтверждены.

> - Документировать восстановление БД, конфигураций, секретов, панели, нод и DNS.

### REQ-INFRA-0036 — `PASS`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.2. Backup и disaster recovery (строка 2339). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `docs/ru/DISASTER_RECOVERY.md`.

> - Снапшоты сервера не считать полноценной заменой согласованной стратегии backup.

### REQ-INFRA-0037 — `PASS`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.2. Backup и disaster recovery (строка 2340). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `services/backend/app/backups_api.py`; `tests/test_backup_retention_verified.py`; `scripts/auto_update.py`; `scripts/backup.sh`.
- Примечание: v28.159.0: срок хранения в панели больше не удаляет последнюю копию, прошедшую проверку восстановления (раньше могла, если после неё было много непроверенных).

> - Не удалять последний проверенный backup автоматически.

### REQ-INFRA-0038 — `PARTIAL`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.3. Сертификаты и DNS (строка 2344). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `services/backend/app/rw_domains.py`; `services/backend/app/selfsteal_check.py`; `services/backend/app/ops_alerts.py`.
- Примечание: Проверяются DNS доменов, сертификат сайта SelfSteal (выпускатель, имя, срок), срок сертификатов доменов магазина; конфликты портов — rw_ports и проверка порта MASQUE. TTL, цепочка и SAN отдельно не контролируются.

> - Контролировать DNS records, TTL, ACME challenge, certificate chain, expiry, SAN, renewal и port conflicts.

### REQ-INFRA-0039 — `PARTIAL`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.3. Сертификаты и DNS (строка 2345). Продукт: Все три.
- Платформы: services/backend/API, web admin.
- Доказательство: `services/backend/app/rw_domains.py`; `tests/test_subscription_portal.py`; `apps/lucy-admin/web/src/domains.tsx`.
- Примечание: Запись A работающего имени переносится только на адрес, который принимает соединения на 443; прежние адреса возвращаются и пишутся в журнал (путь назад), обход — явной кнопкой. Смена сертификата и домена панели мастером установки такой проверки не делает; вживую на DNS-провайдере не проверено.

> - Перед изменением DNS или TLS проверять доступность панели и способ восстановления.

### REQ-INFRA-0040 — `PASS`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.3. Сертификаты и DNS (строка 2346). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `services/backend/app/rw_steps.py`.
- Примечание: Каждый файл Caddy, compose и .env на сервере перед заменой сохраняется как .rw-prev и возвращается при откате шага.

> - Не перезаписывать существующие reverse proxy/server blocks без backup.

### REQ-INFRA-0041 — `PASS`

- Источник: Часть IV → 31. Инфраструктура, наблюдаемость и SRE → 31.3. Сертификаты и DNS (строка 2347). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `services/backend/app/rw_ssh.py`; `services/backend/app/security.py`.
- Примечание: Приватные SSH-ключи хранятся зашифрованными, срок жизни ключа ограничен; файлы с секретами на серверах — с правами 600.

> - Поддерживать безопасное хранение приватных ключей и ограничение доступа.


## Backend, API, база

### REQ-API-0001 — `PARTIAL`

- Источник: Часть I → Backend Api Database → Scope (строка 668). Продукт: Все три.
- Доказательство: `docs/architecture/API_CATALOG.md`; `tests/test_rbac_doc.py`; `tests/test_error_format.py`; `services/backend/app/audit_seal.py`.
- Примечание: API, RBAC, миграции, единый формат ошибок, журнал действий и фоновые задачи есть и покрыты тестами. Построчной сверки каждого пункта для каждого маршрута не было; отдельной очереди задач нет — фоновые циклы идут в процессе API под блокировкой Redis.

> API; авторизация; RBAC; модели; схемы; миграции; транзакции; обработка ошибок; валидация; аудит; фоновые задачи; очереди; уведомления.

### REQ-API-0002 — `PARTIAL`

- Источник: Часть I → Backend Api Database → Rules (строка 672). Продукт: Все три.
- Доказательство: `docs/architecture/DOMAIN_BOUNDARIES.md`; `tests/test_client_api_contract.py`; `docs/API_ENDPOINTS.md`.
- Примечание: Данные магазина и Support Pro лежат в раздельных схемах и миграциях; контракты клиентского API проверяются тестом. Версионирования API в адресах нет; границы областей в коде автоматически не проверяются (REQ-ARCH-0006).

> Не объединять бизнес-данные трёх продуктов в неразделённую модель. Общие библиотеки — общие, бизнес-логика сохраняет границы. Единые API-контракты; версионирование; обратная совместимость; документация; интеграционные тесты; контроль доступа; логирование; rate limiting.


## Интерфейсы

### REQ-UI-0001 — `PARTIAL`

- Источник: Часть I → Ui Ux → Design (строка 679). Продукт: Все три.
- Доказательство: `docs/ru/new/UI_UX_GUIDE.md`; `apps/lucy-admin/web/e2e/mobile-layout.spec.ts`; `tests/test_mobile_layout.py`; `apps/lucy-admin/web/e2e/all-sections.spec.ts`.
- Примечание: Единые карточки, статусы, боковое меню и мобильная раскладка есть и проверяются в браузере. Приложения Android собраны на Material 3; веб-панель следует собственной дизайн-системе, а не Material 3. Доступность проверена частично (REQ-UI-0007).

> Material Design/Material 3; адаптивность; понятное боковое меню; современные кнопки; единые карточки; ясные статусы; мобильная совместимость; доступность; светлая/тёмная темы по необходимости.

### REQ-UI-0002 — `PASS`

- Источник: Часть I → Ui Ux → Reference (строка 683). Продукт: Все три.
- Доказательство: `docs/ru/new/UI_UX_GUIDE.md`; `docs/THIRD_PARTY_NOTICES.md`.
- Примечание: Интерфейс написан с нуля в репозитории; кода и материалов Support Pro сторонних авторов в нём нет — состав стороннего кода перечислен в docs/THIRD_PARTY_NOTICES.md.

> Ориентироваться на функциональную ясность Support Pro, не копируя закрытые код и материалы.

### REQ-UI-0003 — `PARTIAL`

- Источник: Часть I → Ui Ux → Fix (строка 687). Продукт: Все три.
- Доказательство: `apps/lucy-admin/web/e2e/all-sections.spec.ts`; `scripts/check-runtime-placeholders.py`; `tests/test_error_format.py`; `apps/user-cabinet/src/app/error.test.tsx`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`; `apps/user-cabinet/src/documents.test.tsx`; `apps/lucy-admin/web/e2e/content-publishing.spec.ts`.
- Примечание: Тест открывает каждый раздел веб-панели и проверяет, что он не пуст; заглушки в коде останавливают CI. Формы, модальные окна и таблицы всех разделов по отдельности не проверялись; мобильные экраны на устройстве не проверены. Для сбоя отрисовки кабинета и Telegram Mini App проверены экран восстановления, повтор и перезагрузка. Диагностическое сообщение остаётся в консоли браузера. В Chromium проверены восстановление запуска Lucy Admin и повторное открытие раздела после сбоя отрисовки в той же сессии. Повтор выполняет только чтение пула, диагностические подробности остаются в консоли браузера. В каталоге публикаций запоздалый ответ или ошибка предыдущей страницы не меняют список после смены типа или языка.

> Чёрные страницы; недоступные и пустые разделы; фиктивные кнопки; ошибки форм, модальных окон, таблиц, мобильных экранов и API. Показывать загрузку, успех и понятные ошибки.

### REQ-UI-0004 — `PARTIAL`

- Источник: Часть IV → 33. Локализация, доступность и качество интерфейсов (строка 2365). Продукт: Все три.
- Доказательство: `tests/test_critical_startup_and_i18n.py`; `packages/localization/user.json`; `packages/localization/admin.json`; `README.en.md`; `README.uk.md`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/Components.kt`; `apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt`; `apps/user-cabinet/src/i18n.tsx`; `apps/user-cabinet/src/account-merge.tsx`; `apps/user-cabinet/src/account-merge.test.tsx`; `apps/user-cabinet/src/cabinet-texts.test.tsx`; `scripts/generate-cabinet-strings.py`; `tests/test_cabinet_texts.py`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`; `apps/lucy-admin/web/e2e/preferences-help.spec.ts`; `apps/user-cabinet/src/app/error.test.tsx`; `tests/test_content_publishing.py`; `apps/lucy-admin/web/e2e/content-publishing.spec.ts`; `apps/lucy-admin/web/e2e/all-sections.spec.ts`; `apps/lucy-admin/web/src/stepUp.ts`; `apps/user-cabinet/src/miniapp-sections.tsx`; `apps/user-cabinet/src/app-config.test.tsx`; `apps/lucy-admin/web/e2e/cabinet-design.spec.ts`; `apps/lucy-admin/web/src/i18n-uk.ts`; `apps/lucy-admin/web/e2e/preferences-help.spec.ts`; `apps/lucy-admin/web/src/dashboard.tsx`; `docs/screenshots/admin/dashboard-uk.png`; `docs/screenshots/admin/payments-retry-uk.png`; `docs/screenshots/admin/error-journal-uk.png`; `docs/screenshots/admin/autoselect-nodes-uk.png`; `docs/screenshots/admin/autoselect-summary-uk.png`; `docs/screenshots/admin/system-status-uk.png`; `apps/lucy-admin/web/e2e/push-status.spec.ts`; `docs/screenshots/admin/push-status-uk.png`.
- Примечание: Для 643 ключей кабинета проверены оба перевода и подстановки. При объединении аккаунтов кабинет переводит план, предупреждения и итог на выбранный язык. В тесте смена языка сохраняет введённый код. В Android-клиенте русский текст внутри иллюстраций отделён от английских и украинских заголовков. Добавлена проверка настроек в трёх языковых режимах. В таблице пула Lucy Admin проверены английские заголовки, состояния и доступные названия флажков выбора узлов при ширине 390 px. Смена языка сохраняет выбор, для неизвестного счётчика показан прочерк, для измеренного нуля — 0. На том же экране переведены название и поля плитки, описания алгоритмов и подсказки о скрытии узлов. Браузерный сценарий проверяет английские доступные названия и сохранение введённого имени, выбранного алгоритма и флажка при смене языка. Полнота перевода всех разделов, ошибок, писем, установщика и документации не подтверждена. Экран восстановления кабинета и Telegram Mini App проверен на русском, английском и украинском языках, в том числе при недоступном хранилище браузера. Экран восстановления Lucy Admin проверен на русском и английском языках при ширине 390 px. Когда сохранённый язык недоступен, используется язык браузера. В Lucy Admin переключатель языка применяет выбор и сохраняет фокус, когда браузер отклоняет сохранение настройки. Проверены русская и английская версии панели. Для каталога публикаций API принимает RU, EN и UK. В Chromium проверены создание украинского черновика в Lucy Admin, публикация и чтение в украинском кабинете. В Lucy Admin проверены английский диалог повторного подтверждения платежа и сообщения API 401 при неверном коде и пароле. После повторного ввода кода или пароля при ответе 429 английская версия сообщает о лимите попыток и ожидании 10 минут. Для интерфейса самой панели доступны RU и EN, перевод на украинский остаётся открытым. Во время отправки диалог подтверждения сообщает об ожидании на русском и английском языках. Таймер акций Mini App показывает локализованные дни, часы и минуты на RU/EN/UK. Для остатка меньше суток сохранён формат ЧЧ:ММ:СС. Просроченная акция скрыта. Каталог серверов кабинета и Mini App локализует стандартные группы, счётчики и состояния. Названия пользовательских групп сохраняются. Сценарии EN/UK проверены на ширине 390 px. В Lucy Admin пункт «Українська (частково)» переводит вход, его подсказки, меню языка и темы, повторное подтверждение и результат сверки. Chromium проверяет хранение выбора, оба вида подтверждения, ошибки и переключение обратно на EN/RU. Остальные разделы Lucy Admin требуют перевода. В Lucy Admin переведена главная страница с диагностикой, поиском и фильтрами серверов. Сценарий Chromium переключает EN → UK → RU и сохраняет имя узла и выбранный фильтр. В разделе «Платежи» на украинском проверены заголовки, поиск, статусы, разбиение на страницы, сообщения о пустом результате и отказе, а также формат суммы с исходной валютой. В украинском журнале ошибок проверены заголовки таблицы, управление стеком, локализация числа повторений и исходный текст записей. В украинском пуле автовыбора проверены таблица узлов, настройки плитки, формат времени и сохранение введённых значений при смене языка. В украинской сводке пула проверены числовой формат, предупреждения, подтверждения сброса и удаления и состояние недоступности панели. В украинском разделе «Состояние системы» проверены статусы, сводка, числовой формат и время. Подробности диагностики API показаны в исходном виде. В диагностике push Lucy Admin проверены украинские состояния, причины отключения, счётчики и переключение UK → EN → RU. Запросы к диагностике выполняются методом GET.

> - Полностью поддерживать русский, английский и украинский языки во всех трёх продуктах, включая ошибки, уведомления, письма, bot, Mini App, installer и документацию.

### REQ-UI-0005 — `PARTIAL`

- Источник: Часть IV → 33. Локализация, доступность и качество интерфейсов (строка 2366). Продукт: Все три.
- Доказательство: `packages/localization/user.json`; `tests/test_critical_startup_and_i18n.py`.
- Примечание: Строки приложений и кабинета вынесены в словари. В бэкенде и веб-панели администратора часть русских строк стоит прямо в коде.

> - Не смешивать локализованные строки с бизнес-логикой.

### REQ-UI-0006 — `PARTIAL`

- Источник: Часть IV → 33. Локализация, доступность и качество интерфейсов (строка 2367). Продукт: Все три.
- Доказательство: `tests/test_mobile_layout.py`; `apps/lucy-admin/web/e2e/mobile-layout.spec.ts`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`; `apps/lucy-admin/web/e2e/all-sections.spec.ts`; `apps/lucy-admin/web/src/dashboard.tsx`; `apps/lucy-admin/web/src/i18n.tsx`; `apps/lucy-admin/web/src/components/ui/search-input.tsx`; `docs/screenshots/admin/dashboard-uk.png`; `docs/screenshots/admin/payments-retry-uk.png`; `docs/screenshots/admin/error-journal-uk.png`; `docs/screenshots/admin/autoselect-nodes-uk.png`; `docs/screenshots/admin/autoselect-summary-uk.png`; `docs/screenshots/admin/system-status-uk.png`; `apps/lucy-admin/web/e2e/push-status.spec.ts`; `docs/screenshots/admin/push-status-uk.png`.
- Примечание: Обрезание и горизонтальная прокрутка проверяются на узком экране. Chromium с часовым поясом Asia/Tokyo проверяет дату применения и дату проверки пула в Lucy Admin при переключении между русским и английским. Сценарий охватывает UTC без суффикса и явное смещение от UTC. Множественное число, длинные переводы, часовые пояса в остальных разделах и RTL системно не проверялись. На главной Lucy Admin время получения и числа в счётчиках, выручке и строках узлов следуют выбранному языку. Сценарий Chromium на ширине 390 px проверяет RU → EN при настройках браузера en-US и часового пояса Asia/Tokyo. При смене языка момент времени не меняется. На главной Lucy Admin проверены английские подписи состояния платформы, поиска, фильтра серверов и быстрых действий. На ширине 390 px клавиатурный сценарий проверяет доступные имена, очистку поиска с возвратом фокуса и сохранение выбранного фильтра при EN → RU. Имена серверов из данных сохраняются. Главная страница Lucy Admin проверена на украинском при ширине 390 px и часовом поясе Asia/Tokyo. Подтверждены формат чисел и даты, валюта показателей и отсутствие горизонтальной прокрутки. Таблица платежей на украинском проверена в Chromium при ширине 390 px. Сумма и статусы видны в прокручиваемой таблице без горизонтальной прокрутки всей страницы. Украинский журнал ошибок проверен на ширине 390 px в Chromium. Прокручивается только таблица, вся страница помещается по ширине. Таблица пула на украинском проверена в Chromium при ширине 390 px. Проверены доступные заголовки и отсутствие горизонтальной прокрутки всей страницы. Сводка пула на украинском при ширине 390 px помещается без горизонтальной прокрутки всей страницы. Украинский раздел «Состояние системы» при ширине 390 px помещается без горизонтальной прокрутки всей страницы. Карточка диагностики push проверена в Chromium при ширине 390 px без горизонтальной прокрутки страницы.

> - Проверять длинные строки, pluralization, даты, валюты, timezone, RTL readiness при необходимости и отсутствие обрезания.

### REQ-UI-0007 — `PARTIAL`

- Источник: Часть IV → 33. Локализация, доступность и качество интерфейсов (строка 2368). Продукт: Все три.
- Доказательство: `docs/ru/new/UI_UX_GUIDE.md`; `apps/lucy-admin/web/e2e/masque.spec.ts`; `docs/ACCESSIBILITY_AUDIT.md`; `apps/lucy-admin/web/e2e/remna-design.spec.ts`; `apps/lucy-admin/web/e2e/cabinet-design.spec.ts`; `apps/user-cabinet/src/ui-accessibility.test.tsx`; `apps/user-cabinet/src/workspace.test.tsx`; `apps/user-cabinet/src/filter.test.tsx`; `apps/user-cabinet/src/support-conversation.test.tsx`; `apps/lucy-admin/web/e2e/support-attachments.spec.ts`; `apps/user-cabinet/src/feedback.tsx`; `apps/user-cabinet/src/cabinet-texts.test.tsx`; `apps/user-cabinet/src/app/error.test.tsx`; `apps/lucy-admin/web/e2e/autoselect.spec.ts`; `apps/user-cabinet/src/scroll-motion.ts`; `apps/lucy-admin/web/e2e/reduced-motion.ts`; `apps/lucy-admin/web/src/admin-shell.tsx`; `apps/lucy-admin/web/e2e/content-publishing.spec.ts`; `apps/user-cabinet/src/surveys.test.tsx`; `apps/lucy-admin/web/e2e/customer-desk.spec.ts`; `apps/user-cabinet/src/growth.test.tsx`; `apps/user-cabinet/src/documents.test.tsx`; `apps/lucy-admin/web/e2e/all-sections.spec.ts`; `apps/lucy-admin/web/src/stepUp.ts`; `apps/lucy-admin/web/src/dashboard.tsx`; `apps/user-cabinet/src/keys.tsx`; `apps/user-cabinet/src/keys.test.tsx`; `apps/lucy-admin/web/src/reconciliation.tsx`; `docs/screenshots/admin/payments-retry-uk.png`; `docs/screenshots/admin/error-journal-uk.png`; `docs/screenshots/admin/autoselect-nodes-uk.png`; `docs/screenshots/admin/autoselect-summary-uk.png`; `docs/screenshots/admin/system-status-uk.png`; `apps/lucy-admin/web/e2e/push-status.spec.ts`; `docs/screenshots/admin/push-status-uk.png`.
- Примечание: В форме оценки поддержки и NPS после ошибки фокус остаётся на выбранной кнопке. После повтора с клавиатуры фокус переходит к подтверждению, если пользователь не перешёл к другому элементу. При отправке ответа в поддержку кнопка сохраняет фокус. После ошибки Enter повторяет отправку, а после успешного ответа фокус переходит к подтверждению, если пользователь остался на кнопке. A11Y-01…04 проверены на 873febf0: 71 браузерный сценарий Chromium и 74 модульных теста. Проверялись контраст в обеих темах, фокус и закрытие модальных окон, клавиатура вкладок входа и границы индикаторов. В новых сценариях подтверждены фокус после отметки уведомления через Enter, роль alert при отказе WebAuthn или буфера и состояние aria-pressed фильтров. Остаются проверки физических устройств, экранных дикторов, всех форм и целей касания, полного прохода axe и уменьшенного движения на других экранах. Программные переходы к чек-листу нод, снапшотам и полю Mini App учитывают предпочтение уменьшенного движения при каждом нажатии. Браузерные сценарии проверяют оба режима и фокус клавиатуры. На экране восстановления кабинета фокус переходит на локализованный заголовок, а затем Tab переводит его к повтору и перезагрузке. Enter запускает повтор. В Lucy Admin при ширине 390 px фокус переходит на заголовок экрана восстановления. Tab и Shift+Tab переводят фокус между кнопками, Enter повторно открывает раздел. В Lucy Admin быстрый поиск на ширине 390 px сохраняет доступное имя при переходе RU → EN. Клавиатурный сценарий проверяет открытие, локализованные элементы диалога, поиск по английскому названию раздела и возврат фокуса. Локальный axe-core 4.10.3 подтвердил устранение button-name на проверенном экране. Проверка контраста остаётся открытой. На ширине 390 px при оформлении #39ff88 светлая тема сохраняет контраст текста восстановления пароля и всех пунктов нижней навигации не ниже 4,5:1. Отдельно проверены фирменная заливка кнопки входа и переключение обратно на тёмную тему без перезагрузки. На стартовой странице Lucy Admin проверены контраст восьми счётчиков групп и четырёх подписей показателей на ширине 390 и 1440 px. Браузерный сценарий переключает тему без перезагрузки и требует не менее 4,5:1 во всех проверенных сочетаниях. В каталоге публикаций на ширине 390 px Enter запрашивает следующую страницу. Фокус остаётся на фильтре при смене типа стрелкой, даже если предыдущий запрос ещё выполняется. В опросах кабинет сохраняет фокус на кнопке повтора после ошибки загрузки. Успешная загрузка переводит фокус к заголовку первого нового опроса, если пользователь остался на кнопке. Chromium подтвердил переход клавишей Tab к полю опроса при ширине 390 px, модульные тесты проверили подписи и фокус на русском, английском и украинском. В списке клиентов Lucy Admin на ширине 390 px Enter перелистывает предыдущую выборку, не сбрасывая фокус кнопок. Проверены доступные имена и применённый запрос после перехода с русского на английский. В форме семейного приглашения кабинет сохраняет фокус на кнопке после отказа сервера. Chromium на ширине 390 px проверил повтор Enter и переключение между русским, английским и украинским без потери кода. В каталоге публикаций Chromium на ширине 390 px проверяет, что кнопка сохраняет фокус при ожидании и ошибке, повторный Enter загружает ту же страницу, а после успеха фокус переходит к первой новой ссылке. В модульных тестах проверены пустая последняя страница и сохранение выбранного пользователем фокуса. При повторе первой загрузки каталога или статьи фокус остаётся на кнопке во время запроса и после повторного HTTP 503. Восстановление переводит фокус к заголовку, если пользователь не переместил его. Проверено модульными тестами и в Chromium на украинском при ширине 390 px. В браузерном сценарии Lucy Admin клавиша Enter отправляет повторное подтверждение платежа. При ответе 401 сообщение доступно через role=alert, поле очищается и получает фокус. При отмене диалог закрывается, исходный запрос не повторяется. При повторной ошибке 429 ввод снова доступен с клавиатуры, сообщение об ограничении объявляется через role=alert. Во время запроса подтверждения диалог объявляет ожидание через status и оставляет кнопку отмены доступной. После ответа об ошибке статус очищается перед объявлением ошибки. В Lucy Admin после отмены дополнительного подтверждения через Escape фокус возвращается к кнопке «Действия», когда сверка освобождает её. В английском интерфейсе при отложенном отказе сервера фокус остаётся на другой кнопке, выбранной оператором. Оба сценария проверены в Chromium. В кабинете после открытия QR ключа сервера или конфигурации WireGuard с клавиатуры фокус переходит на кнопку скрытия, затем возвращается к исходной кнопке. Если пользователь сменил фокус до ответа, поздний QR его не перемещает. В журнале ошибок Lucy Admin Enter раскрывает стек вызовов, а пробел скрывает его. Кнопка сообщает состояние на RU/EN и сохраняет фокус. Для строки без стека кнопки нет. Раскрытие не отмечает ошибку решённой. В диалоге Lucy Admin на ширине 390 px клавиатурный фокус остаётся на «Подтвердить» во время запроса. Tab переводит фокус на «Отмена». В украинском разделе «Платежи» проверены доступные имена таблицы и поиска, переход на следующую страницу и повтор выдачи с клавиатуры, объявление отказа HTTP 409 и обновление списка после успешного ответа. В журнале ошибок проверены управление стеком с клавиатуры в RU, EN и UK, фокус на кнопке раскрытия и повтор загрузки после HTTP 503 на украинском. В украинской таблице пула проверены доступное имя таблицы, названия флажков, переключение выбора пробелом и сохранение фокуса. В украинской сводке пула проверены повтор чтения после HTTP 503 через Enter, отмена двух подтверждений и сохранение фокуса. В разделе «Состояние системы» результаты имеют текстовые статусы. Проверены доступное имя области, повтор загрузки и переход к резервным копиям через Enter. В диагностике push Chromium видит именованные область, группу доставки и список ошибок. Загрузка и ошибка API получают статус с текстом на выбранном языке. В обеих темах текст восьми индикаторов использует контрастный цвет интерфейса. Axe-core проверяет контраст карточки, ограничение 4,5:1 пройдено в обеих темах.

> - Проверять keyboard navigation, focus management, labels, contrast, touch target sizes, screen readers, semantic headings и reduced motion.

### REQ-UI-0008 — `PARTIAL`

- Источник: Часть IV → 33. Локализация, доступность и качество интерфейсов (строка 2369). Продукт: Все три.
- Доказательство: `apps/lucy-admin/web/e2e/mobile-layout.spec.ts`; `tests/test_mobile_layout.py`; `apps/lucy-admin/web/e2e/all-sections.spec.ts`; `apps/lucy-admin/web/src/theme.css`.
- Примечание: Раскладка проверяется в браузере на ширине телефона, длинные таблицы прокручиваются внутри блока. Безопасные области и экранная клавиатура на настоящих устройствах не проверены. На узкой главной Lucy Admin число пользователей онлайн видно в каждой карточке сервера, а при отсутствии данных виден прочерк. Chromium на ширине 320 и 390 px проверяет видимость показателей и отсутствие горизонтальной прокрутки в карточке с длинным именем и большим счётчиком.

> - Проверять responsive layouts на реальных viewport widths, safe areas, virtual keyboard и длинных таблицах.

### REQ-UI-0009 — `PARTIAL`

- Источник: Часть IV → 33. Локализация, доступность и качество интерфейсов (строка 2370). Продукт: Все три.
- Доказательство: `apps/lucy-admin/web/e2e/masque.spec.ts`; `apps/lucy-admin/web/e2e/plans-editor.spec.ts`; `tests/test_error_format.py`; `apps/user-cabinet/src/support-attachments.test.tsx`; `apps/user-cabinet/src/support-conversation.test.tsx`; `apps/lucy-admin/web/e2e/support-attachments.spec.ts`; `apps/user-cabinet/src/feedback.tsx`; `apps/user-cabinet/src/cabinet-texts.test.tsx`; `apps/lucy-admin/web/e2e/cabinet-design.spec.ts`; `apps/user-cabinet/src/surveys.test.tsx`; `apps/lucy-admin/web/e2e/customer-desk.spec.ts`; `apps/user-cabinet/src/growth.test.tsx`; `apps/lucy-admin/web/src/stepUp.ts`; `apps/lucy-admin/web/e2e/all-sections.spec.ts`; `apps/user-cabinet/src/miniapp-sections.tsx`; `apps/user-cabinet/src/app-config.test.tsx`.
- Примечание: Для оценки поддержки и NPS в Chromium проверены блокировка повтора во время запроса, сохранение комментария после HTTP 503 и повтор с тем же баллом, включая ноль. В переписке повтор после потери подтверждения сохраняет черновик и ключ запроса. Для того же файла в следующем сообщении создаётся новое вложение. Серверная проверка и единый формат ошибок есть везде; в новых формах есть проверка в браузере, состояние отправки и сообщение у поля. По каждой форме проекта проверка не проводилась. Пагинация опросов отклоняет повторный Enter во время запроса. После отказа доступен повтор с тем же курсором, уже загруженные опросы остаются видимыми. Список клиентов Lucy Admin сохраняет последнюю успешную страницу при отказе нового поиска. Кнопки «Далее» и «Назад» используют применённый запрос, даже если оператор уже набрал другой текст. При отказе семейного приглашения код остаётся в поле, повтор Enter во время отправки не дублирует запрос. Ответ на предыдущий код не очищает новый черновик. В Lucy Admin на ширине 390 px два нажатия Enter до ответа отправляют одно подтверждение. Пробелы в пароле сохраняются, в одноразовом коде удаляются. Только после успешного подтверждения сверка платежей повторяется один раз. Проверено в Chromium с локальными ответами API. При сохранении согласия с офертой кнопка сохраняет клавиатурный фокус, сообщает о занятости и блокирует повторную отправку. После отказа согласие можно отправить повторно. Ссылка на оферту доступна отдельно от флажка. Регрессия Lucy Admin проверяет, что повторный Enter на самой кнопке подтверждения в ожидании отправляет пароль только один раз. После успеха сверка возобновляется один раз.

> - Для каждой формы проверять client-side и server-side validation, field-level errors, submit loading, duplicate submit и сохранение данных при ошибке.

### REQ-UI-0010 — `PARTIAL`

- Источник: Часть IV → 33. Локализация, доступность и качество интерфейсов (строка 2371). Продукт: Все три.
- Доказательство: `apps/lucy-admin/web/e2e/protocol-switch.spec.ts`; `apps/lucy-admin/web/e2e/rw-installer.spec.ts`; `apps/lucy-admin/web/e2e/cabinet-design.spec.ts`; `apps/user-cabinet/src/workspace.test.tsx`; `apps/user-cabinet/src/filter.test.tsx`.
- Примечание: Опасные операции с нодами имеют подтверждение, ход выполнения, результат и откат. В кабинете проверены подтверждение чтения уведомления при сбое сводки, повтор после отказа и один запрос при повторном нажатии, сохранение подтверждённого фильтра без второго чтения, ручное копирование и отказ входа по ключу доступа. Реакции кабинета проверены в изолированных тестах. Остаётся проверить прочие операции проекта.

> - Для каждой операции иметь понятные confirmation, progress, success/failure и recovery states.

### REQ-UI-0011 — `PARTIAL`

- Источник: Часть IV → 41. Орфография во всех продуктах и документации (строка 2503). Продукт: Все три.
- Доказательство: `scripts/audit/check_spelling.py`; `tests/test_spelling.py`; `docs/SPELLING_AUDIT.md`; `.github/workflows/ci.yml`.
- Примечание: Первый этап проверяет 1 075 строк двух JSON-файлов локализации и семи Android XML на RU/EN/UK. Реальные словари, положительные и отрицательные контроли и CI44060625876 на cb72dd36 прошли; весь CI — 20/20 success. Пока не охвачены остальные строки Kotlin/Swift/TypeScript/Python, серверные шаблоны, бот, письма, установщик и документация; грамматика и визуальная проверка всех экранов не выполнены. Полный PASS не подтверждён.

> - Во всех продуктах проекта не должно быть орфографических ошибок и опечаток: в бесплатном VPN-клиенте, магазине, кабинете, Telegram-боте и Mini App, административных приложениях Web/Android/iOS, установщике, уведомлениях, письмах, текстах по умолчанию, переводах RU/EN/UK, README, Wiki и действующей документации. Источник: поручение владельца от 17.11.2026. Критерии приёмки: составить полный перечень текстовых поверхностей и языков, проверить их орфографию, исправить найденные ошибки, проверить отображение исправлений в соответствующих интерфейсах и добавить автоматическую проверку доступных текстовых источников в CI. Технические идентификаторы, команды, URL, имена собственные и исторические цитаты сверять с источником, не искажая их ради словаря. Указывать проверенный охват и оставшиеся недоступные поверхности; наличие словаря или отсутствие ошибок в одной выборке не считать доказательством полного PASS.


## Мобильные приложения

### REQ-MOBILE-0001 — `PARTIAL`

- Источник: Часть I → Mobile → Android (строка 709). Продукт: Все три.
- Доказательство: `docs/ru/new/VPN_ENGINE.md`; `apps/vpn-client/android`; `tests/test_v290_android_apk.py`; `.github/workflows/build-mobile.yml`; `.github/workflows/android-client.yml`; `scripts/mobile/xray-artifact.py`; `tests/test_xray_artifact.py`; `tests/test_workflows_parse.py`.
- Примечание: В Android-клиенте применяются Kotlin, Compose, Material 3, VpnService и Xray-core. В CI добавлена сборка неподписанного AAB и сверка библиотек APK и AAB по четырём архитектурам. Сравнение производительности движков и приёмка на физическом устройстве остаются открытыми.

> Kotlin; Jetpack Compose; Material 3; VPNService; выбранный VPN-движок; GitHub Actions; APK/AAB. Сравнить sing-box и Xray по VLESS, REALITY, Hysteria 2, производительности, лицензиям, ограничениям, стабильности и интеграции.

### REQ-MOBILE-0002 — `PARTIAL`

- Источник: Часть I → Mobile → Ios (строка 713). Продукт: Все три.
- Доказательство: `apps/vpn-shop/ios`; `docs/ru/new/VPN_ENGINE.md`; `docs/ru/new/KNOWN_LIMITATIONS.md`; `scripts/ios/build-tunnel-frameworks.sh`; `tests/test_ios_tunnel_frameworks.py`.
- Примечание: SwiftUI, Packet Tunnel Provider, Keychain и биометрия собираются и проходят UI-тесты в CI на симуляторе. Подписанной сборки и проверки на устройстве нет: нужен Apple Developer. Сборка зависимостей iOS повторяет загрузку фиксированного коммита при сбое DNS. Регрессии проверяют ограничение числа попыток, остановку при других ошибках и сверку SHA перед сборкой.

> Swift 6; SwiftUI; Network Extension; NEVPNManager; Packet Tunnel Provider; Keychain; Face ID; Touch ID; entitlements; Apple Developer requirements. Не обещать возможности, ограниченные iOS или правилами Apple.

### REQ-MOBILE-0003 — `PARTIAL`

- Источник: Часть I → Mobile → Admin Mobile (строка 717). Продукт: Все три.
- Доказательство: `apps/lucy-admin/android`; `apps/lucy-admin/ios`; `tests/test_v270_mobile_apps.py`; `docs/ADMIN_FEATURE_PARITY_MATRIX.md`.
- Примечание: Мобильная и веб-панель используют общий API с серверной проверкой прав. В матрице показаны сопоставленные вызовы и доступность серверных карточек для Android и iOS. Мобильные панели отдельно выводят состояние платежа и результат исполнения. Данные API, словари RU/EN/UK и регрессия для оплаченного заказа с ошибкой исполнения подготовлены. Проверка изменённых нативных экранов и полное совпадение операций на всех трёх интерфейсах остаются открытыми.

> Android/iOS Lucy Admin; функциональная совместимость с Web Admin; критические действия доступны согласно RBAC.

### REQ-MOBILE-0004 — `PASS`

- Источник: Часть I → Mobile → Rule (строка 721). Продукт: Все три.
- Доказательство: `apps/vpn-shop/android`; `apps/lucy-admin/android`; `apps/vpn-client/android`; `apps/vpn-shop/ios`; `apps/lucy-admin/ios`.
- Примечание: Все пять приложений лежат в каталоге mobile/ этого репозитория.

> Все мобильные приложения находятся внутри shop-by-boo.


## CI/CD и выпуски

### REQ-CI-0001 — `PASS`

- Источник: Часть I → Github Cicd → Workflows (строка 747). Продукт: Все три.
- Доказательство: `.github/workflows/ci.yml`; `.github/workflows/docker.yml`; `.github/workflows/publish-release.yml`; `.github/workflows/docs-links.yml`; `scripts/ci/check-licenses.py`; `tests/test_license_check.py`; `.github/workflows/mobile-release.yml`; `tests/mobile-client-release.test.cjs`.
- Примечание: Mobile packages оставляет сборки обслуживающих коммитов в Actions, если тег выпуска указывает на другой SHA. Регрессии проверяют раннее завершение, появление нового тега во время ожидания и повторную проверку SHA после успешного CI.

> Проверка кода; линтеры; тесты; backend/frontend builds; Android; iOS; Docker; security scanning; dependency checks; лицензии; audit; releases; документация.

### REQ-CI-0002 — `PARTIAL`

- Источник: Часть I → Github Cicd → Nightly (строка 751). Продукт: Все три.
- Доказательство: `scripts/auto_update.py`; `tests/test_auto_update_agent.py`; `services/backend/app/rw_autoupdate.py`; `tests/test_rw_autoupdate.py`; `.github/workflows/xray-core-watch.yml`; `docs/AUTO_UPDATE.md`.
- Примечание: Ночной агент проверяет выпуск, делает копию, обновляет, проверяет и откатывает; есть отчёт. Проверено тестами и на машине CI. Ночной прогон на настоящем сервере не проверен: нет VPS.

> Проверка новых изменений; получение обновлений; анализ diff; dependency checks; backup; тестирование; сборка; совместимость; отчёт; rollback.

### REQ-CI-0003 — `PASS`

- Источник: Часть I → Github Cicd → Production Rule (строка 755). Продукт: Все три.
- Доказательство: `scripts/auto_update.py`; `tests/test_auto_update_agent.py`; `.github/workflows/deploy.yml`; `.github/workflows/publish-release.yml`; `tests/test_production_installer_v2016.py`.

> Не обновлять production автоматически без проверок и разрешений.

### REQ-CI-0004 — `PASS`

- Источник: Часть I → Github Cicd → Runner Rule (строка 759). Продукт: Все три.
- Доказательство: `docs/AUTO_UPDATE.md`; `services/backend/app/ecosystem_updates.py`; `tests/test_ecosystem_updates.py`; `services/backend/app/auto_update_api.py`.

> Не обещать работу без реального runner или иной среды выполнения.

### REQ-CI-0005 — `PARTIAL`

- Источник: Часть I → Github Cicd → Admin Control (строка 763). Продукт: Все три.
- Доказательство: `apps/lucy-admin/web/src/autoUpdate.tsx`; `apps/lucy-admin/web/src/ecosystem-updates.tsx`; `services/backend/app/auto_update_api.py`; `services/backend/app/ecosystem_updates.py`; `tests/test_auto_update_api.py`.
- Примечание: Раздел «Обновления» показывает версии, выпуски, дату и итог последнего запуска, ошибки; откат агент делает сам. Запуска GitHub workflow из панели нет.

> Lucy Admin показывает версии, изменения, проверки, дату, ошибки и rollback; может безопасно инициировать GitHub workflow. Не хранить токены открыто.

### REQ-CI-0006 — `PASS`

- Источник: Часть IV → 35. CI/CD, релизы и управление версиями (строка 2408). Продукт: Все три.
- Доказательство: `docs/VERSIONING.md`; `scripts/check-current-docs.py`; `tests/test_mobile_family_status.py`; `tests/mobile-client-release.test.cjs`; `CHANGELOG.md`.

> - Установить единые правила versioning и changelog для каждого независимо выпускаемого приложения/сервиса.

### REQ-CI-0007 — `PASS`

- Источник: Часть IV → 35. CI/CD, релизы и управление версиями (строка 2409). Продукт: Все три.
- Доказательство: `.github/workflows/ci.yml`; `.github/workflows/docker.yml`; `.github/workflows/remnawave-live.yml`; `.github/workflows/mobile-release.yml`; `.github/workflows/android-client.yml`; `tests/test_workflows_parse.py`.

> - Проверять lint, format, typecheck, unit, integration, contract, security, build, Docker, installer и mobile build jobs.

### REQ-CI-0008 — `PASS`

- Источник: Часть IV → 35. CI/CD, релизы и управление версиями (строка 2410). Продукт: Все три.
- Доказательство: `services/backend/requirements.txt`; `apps/lucy-admin/web/package-lock.json`; `apps/user-cabinet/package-lock.json`; `apps/telegram-mini-app/package-lock.json`; `.github/workflows/ci.yml`.

> - Кэшировать зависимости безопасно и фиксировать lockfiles.

### REQ-CI-0009 — `PASS`

- Источник: Часть IV → 35. CI/CD, релизы и управление версиями (строка 2411). Продукт: Все три.
- Доказательство: `tests/test_workflows_parse.py`; `.github/workflows/ci.yml`; `.github/workflows/deploy.yml`; `.github/dependabot.yml`.

> - Использовать минимальные GitHub Actions permissions, pin action versions и защищать secrets/environments.

### REQ-CI-0010 — `PARTIAL`

- Источник: Часть IV → 35. CI/CD, релизы и управление версиями (строка 2412). Продукт: Все три.
- Доказательство: `.github/workflows/deploy.yml`; `.github/workflows/mobile-release.yml`; `.github/workflows/ci.yml`.
- Примечание: Есть предпросмотр (сборки и пакеты pull request) и production (окружение GitHub `production`). Отдельного окружения staging нет: для него нужен второй сервер.

> - Разделить preview, staging и production.

### REQ-CI-0011 — `PASS`

- Источник: Часть IV → 35. CI/CD, релизы и управление версиями (строка 2413). Продукт: Все три.
- Доказательство: `docs/VERSIONING.md`; `docs/ru/RELEASE_V28_122_0.md`; `docs/ru/RELEASE_V28_159_0.md`; `scripts/check-current-docs.py`; `scripts/package-distribution.py`.
- Примечание: С v28.159.0 заметки текущего выпуска обязаны содержать разделы «Ломающие изменения», «Миграции», «Откат», «Известные ограничения» и «Чем проверено» — scripts/check-current-docs.py в CI не пропускает выпуск без них; у файлов выпуска есть SHA-256 (package-distribution.py). Заметки прежних выпусков не переписывались.

> - Создавать release notes с breaking changes, migrations, rollback, known issues и checksum artifacts.

### REQ-CI-0012 — `PASS`

- Источник: Часть IV → 35. CI/CD, релизы и управление версиями (строка 2414). Продукт: Все три.
- Доказательство: `.github/workflows/publish-release.yml`; `scripts/package-distribution.py`; `scripts/auto_update.py`; `docs/VERSIONING.md`.
- Примечание: Аттестация происхождения архива v28.123.0 создана и видна через API GitHub (проверено 2026-11-12); агент обновления сверяет SHA-256 и манифест.

> - Проверять подпись/происхождение релизных артефактов, где поддерживается.

### REQ-CI-0013 — `PASS`

- Источник: Часть IV → 35. CI/CD, релизы и управление версиями (строка 2415). Продукт: Все три.
- Доказательство: `.github/workflows/publish-release.yml`; `tests/test_production_installer_v2016.py`; `tests/release-publisher.test.cjs`; `tests/test_workflows_parse.py`.

> - Не публиковать release, пока критические проверки не прошли или не зафиксированы явно разрешённые исключения.

### REQ-CI-0014 — `PASS`

- Источник: Часть IV → 35. CI/CD, релизы и управление версиями (строка 2416). Продукт: Все три.
- Доказательство: `scripts/auto_update.py`; `tests/test_auto_update_agent.py`; `services/backend/app/rw_autoupdate.py`; `tests/test_rw_autoupdate.py`.

> - Nightly jobs не должны автоматически внедрять непроверенные изменения в production.

### REQ-CI-0015 — `PASS`

- Источник: Часть IV → 35. CI/CD, релизы и управление версиями (строка 2417). Продукт: Все три.
- Доказательство: `docs/AUTO_UPDATE.md`; `services/backend/app/ecosystem_updates.py`; `tests/test_ecosystem_updates.py`.

> - Не обещать автоматическое выполнение задач, если runner отключён или не настроен.


## Документация

### REQ-DOC-0001 — `PASS`

- Источник: Часть I → Documentation → Readme (строка 770). Продукт: Все три.
- Платформы: GitHub README, Web, Android, iOS.
- Доказательство: `README.md`; `README.en.md`; `README.uk.md`; `docs/ru/README.md`; `docs/en/README.md`; `docs/uk/README.md`; `docs/ru/new/TERMUX_GUIDE.md`; `screenshots/README.md`; `scripts/audit/check-mobile-release-links.py`; `tests/test_current_documentation.py`; `tests/test_download_links.py`; `tests/test_release_tooling.py`; `tests/test_screenshots.py`.
- Примечание: 27.11.2026: полный README принят PR #508. Проверены назначение, архитектура, продукты, требования, установка, обновление, Docker/VPS/Termux, семь мобильных загрузок и их SHA-256, платежи, Remnawave, админка, диагностика, безопасность и ссылки на русском, английском и украинском. PR HEAD a53a45f001c84b70390da26c9e71a90a9e6196fc: CI 45976511356 — 28/28, mobile screenshots 45976511442 — 3 успешных и 3 штатно пропущенных. Подписанный main 34a436d9aa0f25d68d93ccdacd19b339fe7623d2: семь push-процессов, 46/46 заданий успешны; основной CI 45980692980 — 28/28.

> Назначение; архитектура; продукты; требования; установка; обновление; Docker; VPS; Termux; мобильные приложения; платежи; Remnawave; админка; диагностика; безопасность; ссылки.

### REQ-DOC-0002 — `PASS`

- Источник: Часть I → Documentation → Wiki Languages (строка 774). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/wiki/README.md`; `docs/wiki/ru/Home.md`; `docs/wiki/en/Home.md`; `docs/wiki/uk/Home.md`; `scripts/export_wiki.py`; `tests/test_wiki_export.py`.
- Примечание: 17.12.2026. С главной страницы GitHub Wiki без авторизации открыты русский, английский и украинский указатели. В каждом проверены 11 ссылок и заголовки статей на соответствующем языке в main. В исходниках каждого языка 12 страниц и меню.

> Русский; English; Українська.

### REQ-DOC-0003 — `PASS`

- Источник: Часть I → Documentation → Guides (строка 778). Продукт: Все три.
- Платформы: Документация монорепозитория и исходники Wiki (RU/EN/UK).
- Доказательство: `docs/INDEX.md`; `docs/architecture/SYSTEM_OVERVIEW.md`; `docs/INSTALLATION.md`; `docs/ru/new/ADMIN_PANEL_GUIDE.md`; `docs/ru/new/USER_CABINET_GUIDE.md`; `CONTRIBUTING.md`; `docs/wiki/ru/Payments.md`; `docs/ru/new/REMNAWAVE_INSTALLATION_GUIDE.md`; `docs/ru/new/NODE_PLUGINS.md`; `docs/MASQUE_PANEL.md`; `docs/ru/MOBILE_GUIDE.md`; `docs/ru/BACKUP_CURRENT.md`; `docs/wiki/ru/Updates.md`; `docs/wiki/ru/Security.md`; `tests/test_current_documentation.py::test_guides_index_reaches_each_topic_from_the_source_requirement`; `tests/test_wiki_export.py`; `scripts/check-doc-links.py`.
- Примечание: На коммите 773b94940ed84e51f5cc16576f89d4524b517cae сверены 13 тем исходного требования, содержание целевых руководств, относительные ссылки, входы из исходников Wiki на трёх языках и их экспорт. Для инструкций установки и обновления дополнительно проверены имена параметров установщика и томов Compose. Опубликованная Wiki, реальные устройства, платежи и восстановление на VPS имеют отдельные критерии приёмки.

> Архитектура; установка; администратор; пользователь; разработчик; платежи; Remnawave; VPN-ноды; MASQUE; мобильные приложения; восстановление; обновления; безопасность.

### REQ-DOC-0004 — `PARTIAL`

- Источник: Часть I → Documentation → Rule (строка 782). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/OBSERVABILITY.md`; `docs/ru/OPERATIONS_MONITORING.md`; `docs/ru/new/REMNAWAVE_MONITORING.md`; `scripts/check-doc-links.py`; `scripts/check-current-docs.py`; `scripts/audit/check-mobile-release-links.py`; `docs/ru/DISASTER_RECOVERY.md`; `docs/ru/modules/30-backups-recovery.md`; `docs/wiki/ru/Backup.md`; `docs/wiki/en/Backup.md`; `docs/wiki/uk/Backup.md`; `tests/test_current_documentation.py::test_wiki_backup_inventory_matches_the_cli_bundle`; `tests/test_current_documentation.py::test_backup_module_documents_the_default_schedule_and_retention`; `docs/ru/new/ANDROID_CLIENT_APP.md`; `docs/en/guides/CLIENT_APPS.md`; `docs/uk/guides/CLIENT_APPS.md`; `docs/MOBILE.md`; `tests/test_app_versions.py::test_client_guides_offer_the_installed_feed_and_current_downloads`; `docs/INSTALLATION.md`; `docs/modules/zero_downtime.md`; `docs/modules/auto_update_and_rollback.md`; `docs/ru/modules/16-mobile-apps.md`; `docs/wiki/ru/Updates.md`; `docs/wiki/en/Updates.md`; `docs/wiki/uk/Updates.md`; `tests/test_current_documentation.py::test_upgrade_guides_bound_standby_to_the_backend_switch`; `tests/test_current_documentation.py::test_installation_guides_describe_the_published_mobile_packages`; `tests/test_current_documentation.py::test_installation_manual_update_requires_a_successful_backup`; `docs/current-guides.json`; `docs/CI_CD_RU.md`; `docs/ru/new/CI_CD.md`; `tests/test_current_documentation.py::test_source_guide_index_matches_distribution_manifest`; `tests/test_current_documentation.py::test_ci_guide_matches_the_backend_matrix`; `tests/test_current_documentation.py::test_release_guide_links_compilation_publication_and_promotion_separately`; `tests/test_current_documentation.py::test_operator_guide_reports_actual_workflow_triggers`.
- Примечание: В инструкциях по мониторингу обновлены ссылка на выпуск, версия promtool и порог оповещения о давности резервной копии. На 17.12.2026 в трёх языковых версиях README и Wiki сверены команды установки, версия дистрибутива, загрузки мобильных приложений и их контрольные суммы. 20.12.2026 в трёх языковых версиях Wiki сверены шесть файлов архива .vpb, включая два файла при наличии Support Pro. Регламент восстановления сопоставлен с Compose v29.7.0 и томами основного стека. Интервал и число копий по умолчанию в руководстве Lucy Admin сверены с API. Добавлены регрессии к руководству и трём статьям Wiki. В справке Android-клиента на трёх языках уточнены установленный канал обновлений и загрузки из мобильного выпуска. В обзоре приложений указаны варианты iOS и состояние подписи. В руководстве установки и трёх статьях Wiki переключение API через standby отделено от остановки стека при переносе PostgreSQL 19 и откате. В двух русскоязычных руководствах уточнено наличие подписанных APK и IPA без подписи. Команда ручного обновления продолжает работу только после успешной резервной копии. Индекс текущих руководств проверяется по манифесту исходников. Сведения о PostgreSQL 19 и двух версиях Python сверены с матрицей CI. В руководствах описаны отдельно сборка, подписание, публикация в мобильных каналах и переключение GitHub Latest. Требуется содержательная проверка остальных руководств и устранение дублирующих инструкций.

> Не оставлять устаревшие инструкции и ненужные дубли.

### REQ-DOC-0005 — `PARTIAL`

- Источник: Часть II → II.5. VPS, Termux, GitHub и документация (строка 1606). Продукт: Все три.
- Доказательство: `docs/INSTALL_STEPS.md`; `tests/test_requirement_batch_client_ops.py`.
- Примечание: Документ задаёт шаги SSH и подъёма тестового магазина на VDS. Установка на живой VDS не выполнялась (решение владельца № 11).

> - Пошаговая установка на тестовый VDS.

### REQ-DOC-0006 — `PASS`

- Источник: Часть II → II.5. VPS, Termux, GitHub и документация (строка 1607). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/ru/new/TERMUX_GUIDE.md`.
- Примечание: Установка и управление с Android через Termux: SSH, вход по ключу, установка, проверка, обновление, журналы.

> - Пошаговая установка/управление через Android Termux.

### REQ-DOC-0007 — `PASS`

- Источник: Часть II → II.5. VPS, Termux, GitHub и документация (строка 1608). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/ru/new/TERMUX_GUIDE.md`.
- Примечание: Раздел 9: git config user.name / user.email, глобально и для репозитория, в Termux и на компьютере.

> - Инструкция по `git config user.name` и `git config user.email`, включая Android.

### REQ-DOC-0008 — `PASS`

- Источник: Часть II → II.5. VPS, Termux, GitHub и документация (строка 1609). Продукт: Все три.
- Платформы: GitHub README, Web, Android, iOS.
- Доказательство: `README.md`; `README.en.md`; `README.uk.md`; `docs/ru/new/TERMUX_GUIDE.md`; `docs/ru/BACKUP_CURRENT.md`; `docs/wiki/ru/Installation.md`; `docs/wiki/en/Installation.md`; `docs/wiki/uk/Installation.md`; `docs/wiki/ru/Backup.md`; `docs/wiki/en/Backup.md`; `docs/wiki/uk/Backup.md`; `docs/wiki/ru/Updates.md`; `docs/wiki/en/Updates.md`; `docs/wiki/uk/Updates.md`; `scripts/audit/check-mobile-release-links.py`; `tests/test_current_documentation.py`; `tests/test_download_links.py`; `tests/test_release_tooling.py`; `tests/test_screenshots.py`.
- Примечание: 27.11.2026: критерий полного README с мобильными ссылками, установкой, обновлением и восстановлением принят PR #508. В трёх языках проверены семь опубликованных загрузок, собственные SHA-256, подписанные Android APK, неподписанные iOS IPA и ZIP симулятора, SSH host-key verification, стабильная установка v28.161.0, backup/update/isolated restore. На PR HEAD a53a45f001c84b70390da26c9e71a90a9e6196fc прошли 33 применимые проверки и 3 штатных skip; на подписанном main 34a436d9aa0f25d68d93ccdacd19b339fe7623d2 — 46/46 заданий семи push-процессов, включая CI 45980692980 и Mobile packages 45980692916.

> - Полный README с мобильными ссылками, установкой, обновлением и восстановлением.

### REQ-DOC-0009 — `PASS`

- Источник: Часть II → II.5. VPS, Termux, GitHub и документация (строка 1610). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/wiki/README.md`; `docs/wiki/ru/Troubleshooting.md`; `docs/wiki/en/Troubleshooting.md`; `docs/wiki/uk/Troubleshooting.md`; `scripts/export_wiki.py`; `tests/test_wiki_export.py`.
- Примечание: 17.12.2026. Созданы Home, ru-Home, en-Home и uk-Home в отдельной GitHub Wiki. Проверены конечные адреса гостевых запросов, ссылки на последний выпуск и 33 статьи из main. В руководствах описаны включение, создание первой страницы и диагностика перенаправлений и ошибок доступа.

> - GitHub Wiki на русском, английском и украинском; инструкции включения/создания и диагностики.

### REQ-DOC-0010 — `PASS`

- Источник: Часть II → II.5. VPS, Termux, GitHub и документация (строка 1611). Продукт: Все три.
- Платформы: Репозиторий и три опубликованных канала GitHub.
- Доказательство: `README.md`; `README.en.md`; `README.uk.md`; `docs/ru/README.md`; `docs/en/README.md`; `docs/uk/README.md`; `LICENSE`; `docs/ru/RELEASE_V29_7_0.md`; `docs/RELEASE_CHANGELOG_POLICY.md`; `scripts/check-current-docs.py`; `scripts/audit/check_release_changelog.py`; `tests/test_release_changelog.py`.
- Примечание: 21.12.2026 опубликованный промежуточный v29.7.0 (4c7b7ac756f49024e94fc541be50b5540b69beb9) сверён с main db62b17574a7b24fc3612fb4e15440ae8049e2cb. Проверены шесть README, 60 ссылок на загрузку, установщик, миграции и отдельные мобильные теги. LICENSE 2.9 на русском, английском и украинском совпал побайтно в main, теге и архиве. Сверены защищённый main, ветка обновлений mobile-updates и единственный на момент приёмки PR #740. GitHub подтвердил линейное слияние двух коммитов и совпадение проверенного дерева. Рабочие ветки сохранены.

> - Обновить README, LICENSE, документацию, выпустить релиз и проверить ветки; удалять ветки только безопасно и с разрешением.

### REQ-DOC-0011 — `PASS`

- Источник: Часть II → II.5. VPS, Termux, GitHub и документация (строка 1612). Продукт: Все три.
- Доказательство: `.github/workflows/autonomous-audit.yml`; `.github/workflows/xray-core-watch.yml`; `scripts/audit/run_full_audit.py`; `scripts/mobile/xray-core-watch.py`; `docs/AUTONOMOUS_AUDIT.md`; `docs/CI_CD_RU.md`.
- Примечание: 26.11.2026. Проверены два запуска события schedule в main на назначенных GitHub-hosted Ubuntu 24.04. Аудит из PR #377 на 2cdf72092d174849b4d9fc9ae1dcd48739b5a304, run 45807443215, job 139866286052 сохранил отчёт по 657 ID и семь успешных проверок. Наблюдатель Xray с изменениями из PR #396 на 26dc21f2dac8882e33685fc0f3ff471888ce16e9, run 45819915923, job 139909208792 получил up-to-date для v26.11.26. В руководстве сопоставлены плановое время, начало работы runner и фактический результат. Область подтверждения — процессы репозитория на main.

> - Ночные GitHub Actions для аудита/обновлений только при наличии реального runner; не обещать непрерывную работу без runner.

### REQ-DOC-0012 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2431). Продукт: Все три.
- Доказательство: `docs/REQUIREMENTS_MASTER_REGISTER.md`; `docs/architecture/DOMAIN_BOUNDARIES.md`; `docs/SECURITY_BASELINE.md`; `docs/SLO_BASELINE.md`; `tests/test_requirement_batch_client_ops.py`; `docs/DISASTER_RECOVERY.md`; `docs/INCIDENT_RESPONSE.md`; `tests/test_incident_workflow.py`; `tests/test_backup_cli.py`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: Все 24 пути из раздела 37 сверены с каталогом. Дополнены руководства по восстановлению и реагированию; проверены команды упаковки, этапы обработки инцидента и конфликт ревизий, включая тесты на PostgreSQL. PASS относится к каталогу.

> Помимо файлов, уже перечисленных в Частях I–III, создать при необходимости:

### REQ-DOC-0013 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2432). Продукт: Все три.
- Названные файлы: `docs/REQUIREMENTS_MASTER_REGISTER.md` — есть (`docs/REQUIREMENTS_MASTER_REGISTER.md`).
- Доказательство: `docs/REQUIREMENTS_MASTER_REGISTER.md`.

> - `docs/REQUIREMENTS_MASTER_REGISTER.md`

### REQ-DOC-0014 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2433). Продукт: Все три.
- Названные файлы: `docs/REQUIREMENTS_CHANGELOG.md` — есть (`docs/REQUIREMENTS_CHANGELOG.md`).
- Доказательство: `docs/REQUIREMENTS_CHANGELOG.md`.

> - `docs/REQUIREMENTS_CHANGELOG.md`

### REQ-DOC-0015 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2434). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/SOURCE_TRACEABILITY_MATRIX.md` — есть (`docs/SOURCE_TRACEABILITY_MATRIX.md`).
- Доказательство: `docs/SOURCE_TRACEABILITY_MATRIX.md`; `scripts/audit/source_traceability.py`; `.github/workflows/ci.yml`.
- Примечание: Создана содержательная матрица всех 657 требований: точные диапазоны и SHA источника, статусы, декларированные пути кода, тестов и других evidence и отдельная связь с релизом. Исходные SHA сверяются, отсутствующие/внешние evidence и устаревший результат отклоняются в CI. Неподтверждённые связи прямо обозначены; матрица не подменяет выполнение тестов или production-приёмку.

> - `docs/SOURCE_TRACEABILITY_MATRIX.md`

### REQ-DOC-0016 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2435). Продукт: Все три.
- Общий документ: каноническое требование `REQ-ARCH-0010`. Статус этой записи проверяется отдельно.
- Платформы: all products.
- Названные файлы: `docs/architecture/SYSTEM_OVERVIEW.md` — есть (`docs/architecture/SYSTEM_OVERVIEW.md`).
- Доказательство: `docs/architecture/SYSTEM_OVERVIEW.md`.
- Примечание: Обзор системы.

> - `docs/architecture/SYSTEM_OVERVIEW.md`

### REQ-DOC-0017 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2436). Продукт: Все три.
- Общий документ: каноническое требование `REQ-ARCH-0011`. Статус этой записи проверяется отдельно.
- Платформы: all products.
- Названные файлы: `docs/architecture/CONTEXT_MAP.md` — есть (`docs/architecture/CONTEXT_MAP.md`).
- Доказательство: `docs/architecture/CONTEXT_MAP.md`.
- Примечание: Карта контекстов.

> - `docs/architecture/CONTEXT_MAP.md`

### REQ-DOC-0018 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2437). Продукт: Все три.
- Общий документ: каноническое требование `REQ-ARCH-0012`. Статус этой записи проверяется отдельно.
- Платформы: all products.
- Названные файлы: `docs/architecture/CONTAINER_DIAGRAM.md` — есть (`docs/architecture/CONTAINER_DIAGRAM.md`).
- Доказательство: `docs/architecture/CONTAINER_DIAGRAM.md`.
- Примечание: Диаграмма контейнеров.

> - `docs/architecture/CONTAINER_DIAGRAM.md`

### REQ-DOC-0019 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2438). Продукт: Все три.
- Общий документ: каноническое требование `REQ-ARCH-0013`. Статус этой записи проверяется отдельно.
- Платформы: all products.
- Названные файлы: `docs/architecture/DATA_FLOW.md` — есть (`docs/architecture/DATA_FLOW.md`).
- Доказательство: `docs/architecture/DATA_FLOW.md`.
- Примечание: Потоки данных.

> - `docs/architecture/DATA_FLOW.md`

### REQ-DOC-0020 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2439). Продукт: Все три.
- Общий документ: каноническое требование `REQ-ARCH-0014`. Статус этой записи проверяется отдельно.
- Платформы: all products.
- Названные файлы: `docs/architecture/DOMAIN_BOUNDARIES.md` — есть (`docs/architecture/DOMAIN_BOUNDARIES.md`).
- Доказательство: `docs/architecture/DOMAIN_BOUNDARIES.md`.
- Примечание: Границы доменов.

> - `docs/architecture/DOMAIN_BOUNDARIES.md`

### REQ-DOC-0021 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2440). Продукт: Все три.
- Общий документ: каноническое требование `REQ-ARCH-0015`. Статус этой записи проверяется отдельно.
- Платформы: all products.
- Названные файлы: `docs/architecture/API_CATALOG.md` — есть (`docs/architecture/API_CATALOG.md`).
- Доказательство: `docs/architecture/API_CATALOG.md`; `docs/API_ENDPOINTS.md`.
- Примечание: Каталог API генерируется scripts/generate-architecture-docs.py из API_ENDPOINTS.md.

> - `docs/architecture/API_CATALOG.md`

### REQ-DOC-0022 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2441). Продукт: Все три.
- Общий документ: каноническое требование `REQ-ARCH-0016`. Статус этой записи проверяется отдельно.
- Платформы: all products.
- Названные файлы: `docs/architecture/EVENT_CATALOG.md` — есть (`docs/architecture/EVENT_CATALOG.md`).
- Доказательство: `docs/architecture/EVENT_CATALOG.md`.
- Примечание: Каталог событий.

> - `docs/architecture/EVENT_CATALOG.md`

### REQ-DOC-0023 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2442). Продукт: Все три.
- Общий документ: каноническое требование `REQ-ARCH-0018`. Статус этой записи проверяется отдельно.
- Платформы: all products.
- Названные файлы: `docs/architecture/THREAT_MODEL.md` — есть (`docs/architecture/THREAT_MODEL.md`).
- Доказательство: `docs/architecture/THREAT_MODEL.md`; `docs/THREAT_MODEL.md`.
- Примечание: Модель угроз ведётся одним документом docs/THREAT_MODEL.md, в architecture/ — ссылка.

> - `docs/architecture/THREAT_MODEL.md`

### REQ-DOC-0024 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2443). Продукт: Все три.
- Общий документ: каноническое требование `REQ-ARCH-0019`. Статус этой записи проверяется отдельно.
- Платформы: all products.
- Названные файлы: `docs/architecture/DEPLOYMENT_TOPOLOGY.md` — есть (`docs/architecture/DEPLOYMENT_TOPOLOGY.md`).
- Доказательство: `docs/architecture/DEPLOYMENT_TOPOLOGY.md`.
- Примечание: Топология развёртывания.

> - `docs/architecture/DEPLOYMENT_TOPOLOGY.md`

### REQ-DOC-0025 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2444). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/SECURITY_BASELINE.md` — есть (`docs/SECURITY_BASELINE.md`).
- Доказательство: `docs/SECURITY_BASELINE.md`; `services/backend/app/security.py`; `services/backend/app/operations_api.py`; `services/backend/app/models.py`; `services/support-pro/app/models.py`.
- Примечание: Создан содержательный документ по исходникам main4a7cb78d: границы реализованных мер/данных, фактические хранилища и внешние потоки, доступ, сроки и остатки. Не является сертификацией ASVS/MASVS, подтверждением полноты удаления, юридическим заключением или живой проверкой VPS. После #355 пересверить изменения логирования и кабинета; PASS относится к документу.

> - `docs/SECURITY_BASELINE.md`

### REQ-DOC-0026 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2445). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/PRIVACY_DATA_MAP.md` — есть (`docs/PRIVACY_DATA_MAP.md`).
- Доказательство: `docs/PRIVACY_DATA_MAP.md`; `services/backend/app/security.py`; `services/backend/app/operations_api.py`; `services/backend/app/models.py`; `services/support-pro/app/models.py`.
- Примечание: Создан содержательный документ по исходникам main4a7cb78d: границы реализованных мер/данных, фактические хранилища и внешние потоки, доступ, сроки и остатки. Не является сертификацией ASVS/MASVS, подтверждением полноты удаления, юридическим заключением или живой проверкой VPS. После #355 пересверить изменения логирования и кабинета; PASS относится к документу.

> - `docs/PRIVACY_DATA_MAP.md`

### REQ-DOC-0027 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2446). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/DISASTER_RECOVERY.md` — есть (`docs/DISASTER_RECOVERY.md`).
- Доказательство: `docs/ru/DISASTER_RECOVERY.md`.
- Примечание: Документ на русском в docs/ru/: классы данных, RPO/RTO, полное восстановление.

> - `docs/DISASTER_RECOVERY.md`

### REQ-DOC-0028 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2447). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/OBSERVABILITY.md` — есть (`docs/OBSERVABILITY.md`).
- Доказательство: `docs/OBSERVABILITY.md`; `services/backend/app/observability.py`; `services/backend/app/ops_alerts.py`; `services/backend/app/host_metrics.py`; `infrastructure/monitoring/prometheus/vpnshop-alerts.yml`.
- Примечание: Написан содержательный docs/OBSERVABILITY.md по коду main4a7cb78d и изменениям правила RPO: маршруты health/ready/metrics и ошибки авторизации, каталог и область метрик, ограничения реплик/квантилей, JSON/request_id, error log, оповещения и их гарантии/планировщик, Prometheus/Grafana, read-only диагностика и фактические пробелы. PASS относится к документу, не к живому мониторингу VPS или результату нового promtool; для инфраструктуры остаются внешние проверки. После слияния #355 нужно пересверить описание маскирования журналов.

> - `docs/OBSERVABILITY.md`

### REQ-DOC-0029 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2448). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/SLO_BASELINE.md` — есть (`docs/SLO_BASELINE.md`).
- Доказательство: `docs/SLO_BASELINE.md`; `docs/OWNER_DECISIONS.md`; `services/backend/app/ops_alerts.py`; `services/backend/app/schedulers.py`; `services/backend/app/host_metrics.py`; `services/backend/app/main.py`.
- Примечание: docs/SLO_BASELINE.md есть и сверен с кодом и решением владельца № 8: RPO 1 час, RTO 4 часа, предупреждение о сертификате за 14 дней, часы сервера магазина от 60 секунд, сверка pending за 24 часа каждые 10 минут, квантили /metrics без порога. Проценты доступности и бюджеты задержки не записаны: их не измеряли и владелец их не утверждал. Живые замеры на VPS остаются у REQ-INFRA-0026 (BLOCKED_EXTERNAL). PASS относится к документу, не к измеренному SLO.

> - `docs/SLO_BASELINE.md`

### REQ-DOC-0030 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2449). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/RELEASE_PROCESS.md` — есть (`docs/RELEASE_PROCESS.md`).
- Доказательство: `docs/RELEASE_PROCESS.md`; `docs/RELEASE_CHECKLIST.md`.
- Примечание: Путь изменения до выпуска с 33 файлами, сверен с workflow.

> - `docs/RELEASE_PROCESS.md`

### REQ-DOC-0031 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2450). Продукт: Все три.
- Платформы: server, all products.
- Названные файлы: `docs/UPGRADE_ROLLBACK.md` — есть (`docs/UPGRADE_ROLLBACK.md`).
- Доказательство: `docs/UPGRADE_ROLLBACK.md`; `scripts/update-from-github.sh`; `scripts/github_release_fetch.py`; `scripts/update.sh`; `scripts/rollback.sh`; `scripts/upgrade-postgres.sh`.
- Примечание: Содержательный документ по проверенному коду: стадирование до snapshot, предел80MiB/дефект опубликованного состава, незашифрованный SQL только магазина, сохранение секретов, PG16→18, recovery marker, ручной откат, границы doctor и ещё не измеренные VPS RPO/RTO. PASS относится к документу, не живому обновлению.

> - `docs/UPGRADE_ROLLBACK.md`

### REQ-DOC-0032 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2451). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/MOBILE_RELEASE_GUIDE.md` — есть (`docs/MOBILE_RELEASE_GUIDE.md`).
- Доказательство: `docs/MOBILE_RELEASE_GUIDE.md`; `.github/workflows/mobile-release.yml`; `.github/workflows/build-mobile.yml`; `scripts/build-android-apk.sh`; `scripts/build-ios-signed.sh`.
- Примечание: Создан MOBILE_RELEASE_GUIDE по реальным скриптам/workflow: отдельные версии/продукты, PR против production signing, AndroidAPK/AAB и манифесты, iOSunsigned/signing/entitlements, проверка33assets и Main moved, риски clobber, самостоятельный клиентский тег и ограничения обновления/отката. Это статус документа; подписи Apple, магазины и физические устройства не объявляются проверенными.

> - `docs/MOBILE_RELEASE_GUIDE.md`

### REQ-DOC-0033 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2452). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/INCIDENT_RESPONSE.md` — есть (`docs/INCIDENT_RESPONSE.md`).
- Доказательство: `docs/ru/new/INCIDENT_RESPONSE.md`.
- Примечание: Признаки, порядок действий; документ на русском в docs/ru/new/.

> - `docs/INCIDENT_RESPONSE.md`

### REQ-DOC-0034 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2453). Продукт: Все три.
- Платформы: all products; static web audit, native checks NOT_RUN.
- Названные файлы: `docs/ACCESSIBILITY_AUDIT.md` — есть (`docs/ACCESSIBILITY_AUDIT.md`).
- Доказательство: `docs/ACCESSIBILITY_AUDIT.md`; `apps/lucy-admin/web/src/admin-shell.tsx`; `apps/user-cabinet/src/main.tsx`; `apps/user-cabinet/src/ui.tsx`; `apps/user-cabinet/src/style.css`; `apps/lucy-admin/web/src/theme.css`.
- Примечание: Содержательный аудит по снимку92363652: измерены шесть непрозрачных цветовых пар, описаны четыре A11Y-находки с исходниками/приоритетом/регрессиями и матрица непроверенных браузерных/нативных направлений. PASS относится только к документу; WCAG, screen readers, устройства и устранение дефектов не подтверждены.

> - `docs/ACCESSIBILITY_AUDIT.md`

### REQ-DOC-0035 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2454). Продукт: Все три.
- Платформы: services/backend API, CI.
- Названные файлы: `docs/PERFORMANCE_BASELINE.md` — есть (`docs/PERFORMANCE_BASELINE.md`).
- Доказательство: `docs/PERFORMANCE_BASELINE.md`; `tests/load/shop.js`; `.github/workflows/load-security.yml`; `docker-compose.test.yml`.
- Примечание: Зафиксирован реальный k6 run43820979540/job133143742123 на e4df01b6: окружение, профиль, точные метрики, допустимые409/429 и отсутствие разбивки статусов, пределы sandbox/локальногоCI. Это документ замера; production/VPS/VPN SLO и устройства не подтверждены.

> - `docs/PERFORMANCE_BASELINE.md`

### REQ-DOC-0036 — `PARTIAL`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2455). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/SBOM_AND_LICENSES.md` — есть (`docs/SBOM_AND_LICENSES.md`).
- Доказательство: `scripts/audit/list-release-notices.py`; `tests/test_license_notices.py`; `docs/SBOM_AND_LICENSES.md`; `docs/THIRD_PARTY_NOTICES.md`; `scripts/ci/check-licenses.py`; `.github/workflows/ci.yml`; `.github/workflows/publish-release.yml`; `scripts/ci/android-sbom.gradle`; `scripts/ci/android-sbom.py`; `scripts/ci/check-sbom.py`; `scripts/package-distribution.py`; `scripts/ci/merge-cyclonedx.py`; `scripts/publish-github-release.cjs`; `tests/test_sbom_release.py`; `tests/test_android_sbom.py`; `.github/workflows/build-mobile.yml`; `scripts/mobile/xray-artifact.py`; `tests/test_xray_artifact.py`.
- Примечание: Опубликованные CycloneDX 1.7 и файл SHA-256 v29.7.0 сверены с манифестом и коммитом 4c7b7ac. В графах трёх Android-приложений сверены четыре именованные декларации Maven и ссылки издателей. Для трёх опубликованных пакетов совпали все 12 JNI-хешей. Историческое расхождение v29.6.0 сохранено в руководстве. Сверены файлы уведомлений по трём опубликованным тегам. В исходном ZIP найдено пять файлов, в APK и AAB по пять файлов AndroidX, в восьми IPA и ZIP симулятора отдельных файлов под проверяемыми именами нет. Исправлена текущая строка ZXing с 3.5.3 на 3.5.4 по Gradle и SBOM. Добавлены инвентаризация архивов с SHA-256 и регрессии. Осталось подтвердить комплектность ресурсов и условия распространения выбранных каналов.

> - `docs/SBOM_AND_LICENSES.md`

### REQ-DOC-0037 — `PASS`

- Источник: Часть IV → 37. Полный каталог документов и артефактов (строка 2457). Продукт: Все три.
- Платформы: all products.
- Доказательство: `scripts/audit/state_tracking.py`; `docs/IMPLEMENTATION_STATUS.md`; `docs/MASTER_ROADMAP.md`; `docs/KNOWN_LIMITATIONS.md`; `tests/test_requirement_batch_registry_payments.py`.
- Примечание: Три сводки состояния собираются из реестра и не пустые. Тест отклоняет короткий файл и слово TODO. Это не проверка каждого документа репозитория.

> Не создавать фиктивные пустые документы ради наличия файла. Документ должен содержать проверенное содержание и соответствовать фактическому коду.

### REQ-DOC-0038 — `PARTIAL`

- Источник: Часть IV → 42. Обязательный табличный changelog каждого нового релиза (строка 2507). Продукт: Все три.
- Доказательство: `docs/RELEASE_CHANGELOG_POLICY.md`; `docs/templates/RELEASE_CHANGELOG_TEMPLATE.md`; `scripts/audit/check_release_changelog.py`; `tests/test_release_changelog.py`; `.github/workflows/ci.yml`; `.github/workflows/publish-release.yml`; `.github/workflows/mobile-release.yml`; `tests/mobile-client-release.test.cjs`.
- Примечание: В опубликованном v29.7.0 все 33 интегрированных PR от предыдущего тега указаны в таблице. Четырнадцать строк CHANGELOG из тега совпадают с опубликованными заметками GitHub Release. Проверка --previous-tag обнаруживает изменения первого родителя без ссылки, включая прямые коммиты. Полнота описания каждого самостоятельного изменения внутри PR, вычитка и отображение следующих выпусков остаются предметом редакторской приёмки. 21.12.2026 добавлена сверка фактического GitHub Latest с CHANGELOG, названием из манифеста, ссылками на архив и SBOM, SHA-256 и коммитом. Регрессии охватывают прежние рекомендации для кандидата, расхождение таблицы и ссылок, подмену хеша и заголовка.

> - Для каждого нового релиза проекта обязательно оформлять красивый и единообразный changelog в табличном виде с подробными описаниями всех изменений, без грамматических и орфографических ошибок. Источник: поручение владельца от 17.11.2026. Каждое изменение должно быть отражено: продукт или компонент, суть и причина изменения, подробности поведения до и после, влияние на пользователя и необходимые действия, совместимость, миграции и откат, выполненные проверки с результатами и ссылка на соответствующий PR или коммит. Таблица changelog и заметки нового GitHub Release должны содержать согласованные сведения; улучшения, исправления, документация, зависимости и технические изменения нельзя пропускать. До публикации сверить полноту с изменениями после предыдущего релиза, вычитать грамматику, орфографию и пунктуацию, проверить отображение таблицы и ссылки. Не выдавать автоматическую проверку структуры за редакторскую проверку или доказательство полноты; опубликованные релизы и их артефакты не переписывать.


## Аудит, тесты, скриншоты

### REQ-QA-0001 — `NOT_TESTED`

- Источник: Часть I → Full Audit → Scope (строка 213). Продукт: Все три.
- Примечание: Нет единого протокола проверки всех перечисленных направлений на одном коммите. Аудит согласованности не запускает мобильные сборки и внешние интеграции.

> Архитектура; backend; frontend; API; мобильные приложения; БД; миграции; Telegram; платежи; Remnawave; Docker; installer; инфраструктура; безопасность; CI/CD; документация; лицензии; тесты; зависимости; конфигурации; производительность.

### REQ-QA-0002 — `NOT_TESTED`

- Источник: Часть I → Full Audit → Find (строка 217). Продукт: Все три.
- Примечание: Нужна сверка обнаруженных дефектов с результатами повторной проверки экранов, схем данных, зависимостей и дублирующихся сервисов на одной версии.

> Критические ошибки; уязвимости; неработающие функции; чёрные/пустые страницы; недоступные модули; фиктивные кнопки; неиспользуемый код; дублирующиеся сервисы/API; конфликтующие схемы БД; несовместимые библиотеки; ошибки сборки и развёртывания.

### REQ-QA-0003 — `PASS`

- Источник: Часть I → Full Audit → Known Error (строка 221). Продукт: Все три.
- Платформы: server.
- Доказательство: `tests/test_v313.py`.

> ERROR: installation failed at line 427

### REQ-QA-0004 — `PASS`

- Источник: Часть I → Full Audit → Known Error (строка 225). Продукт: Все три.
- Платформы: services/backend/API.
- Доказательство: `services/backend/app/db.py`; `docs/MASTER_EXECUTION_REPORTS.md`.

> ImportError: cannot import AsyncSessionLocal from app.db; suggested SessionLocal

### REQ-QA-0005 — `PASS`

- Источник: Часть I → Full Audit → Known Error (строка 229). Продукт: Все три.
- Платформы: Web.
- Доказательство: `apps/lucy-admin/web/src/safe.ts`; `tests/admin-safe.test.mjs`; `tests/test_mobile_layout.py`; `docs/MASTER_EXECUTION_REPORTS.md`.
- Примечание: Метки панель получает и отдаёт только целыми: safe.label() дополняет недостающие языки строками, LabelFields и обработчики «Тексты» и «Строки» работают через неё. Тест tests/admin-safe.test.mjs воспроизводит исходное падение (undefined.trim) и проверяет, что помощник его не допускает; tests/test_mobile_layout.py проверяет, что сервер отдаёт ru/en/uk строками даже для макета, сохранённого с одной русской меткой.

> Cannot read properties of undefined (reading 'trim')

### REQ-QA-0006 — `PASS`

- Источник: Часть I → Full Audit → Known Error (строка 233). Продукт: Все три.
- Платформы: Web.
- Доказательство: `apps/lucy-admin/web/src/safe.ts`; `apps/lucy-admin/web/src/main.tsx`; `tests/admin-safe.test.mjs`.
- Примечание: list() вынесена в apps/lucy-admin/web/src/safe.ts и используется панелью. Тест tests/admin-safe.test.mjs воспроизводит исходное падение ((s || []).map на объекте) и проверяет, что list() отдаёт массив для обёрток items/results/data и пустой массив для любых других ответов.

> (s || []).map is not a function

### REQ-QA-0007 — `PASS`

- Источник: Часть I → Full Audit → Docker Checks (строка 237). Продукт: Все три.
- Платформы: server, CI/CD.
- Доказательство: `docs/DOCKER_ACCEPTANCE.md`; `docker-compose.yml`; `docker-compose.integration.yml`; `docker-compose.test.yml`; `services/support-pro/docker-compose.yml`; `scripts/ci/check-compose-profiles.py`; `scripts/ci/restore-drill.sh`; `tests/test_docker_installer.py`; `tests/test_container_logs.py`; `.github/workflows/ci.yml`; `.github/workflows/docker.yml`.
- Примечание: Все перечисленные части Docker-аудита связаны с исполняемыми проверками: Dockerfile и multi-arch сборки, все комбинации Compose-профилей, постоянные тома и восстановление после их удаления, сети и опубликованные порты, healthcheck/dependencies, restart/read-only/non-root, окружение и обязательные секреты, чистые PostgreSQL 19/Alembic и восстановленная база, маскирование логов. Точная карта критериев и границ доказательства приведена в docs/DOCKER_ACCEPTANCE.md.

> Dockerfile; Compose; volumes; networks; ports; health checks; restart policies; dependencies; environment; secrets; database; migrations; logs; доступность сервисов.

### REQ-QA-0008 — `PASS`

- Источник: Часть I → Full Audit → Rule (строка 241). Продукт: Все три.
- Доказательство: `services/backend/app/bot.py`; `tests/test_telegram_bot.py`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: Исходный журнал привёл к двум отдельно воспроизводимым причинам: несовпадающей классификации сбоя XCTest и недопустимому для SQLite SQL в очереди. Исправление проверено на исходном артефакте и на SQLite/PostgreSQL с проверкой конкуренции. Успешная повторная попытка без диагностики доказательством не считалась.

> Устранять первопричины, а не только симптомы.

### REQ-QA-0009 — `PARTIAL`

- Источник: Часть I → Screenshot Coverage → Purpose (строка 789). Продукт: Все три.
- Платформы: Lucy Admin Web и веб-кабинет.
- Доказательство: `docs/screenshots/README.md`; `apps/lucy-admin/web/e2e/support-attachments.spec.ts`; `scripts/audit/check_screenshots.py`.
- Примечание: На тестовом VPS просмотрены реальные снимки: удаление вложения с клавиатуры на английском и повтор загрузки переписки на русском. Для VPN Shop сохранены кадры подключённого VPN, а для Lucy Admin — кадры отдельных статусов оплаты и исполнения. Для четырёх мобильных кадров проверяются размеры и SHA-256. Все продукты, модули и подразделы ещё предстоит визуально сверить.

> Фактическая визуальная проверка всех продуктов, экранов, модулей и подразделов.

### REQ-QA-0010 — `PARTIAL`

- Источник: Часть I → Screenshot Coverage → Coverage → VPN Shop (строка 795). Продукт: Все три.
- Платформы: Веб-кабинет VPN Shop, настольный и мобильный браузер.
- Доказательство: `screenshots/storefront_user/03_overview.png`; `screenshots/storefront_user/04_plans.png`; `screenshots/storefront_user/05_checkout_success.png`; `screenshots/storefront_user/17_notifications.png`; `docs/screenshots/README.md`; `apps/lucy-admin/web/scripts/screenshots-catalog.mjs`.
- Примечание: Просмотрены главная, тарифы, история после покупки в песочнице, уведомления, мобильная ошибка чеков и восстановление. Кадр после покупки показывает запись в истории. Остаются отдельные кадры подтверждения заказа и оплаты, а также сверка остальных состояний на целевых поверхностях.

> Главная; тарифы; покупка; оплата; подписка; история платежей; профиль; уведомления; ошибки; мобильная версия.

### REQ-QA-0011 — `PASS`

- Источник: Часть I → Screenshot Coverage → Coverage → User Cabinet (строка 799). Продукт: Все три.
- Платформы: Веб-кабинет.
- Доказательство: `screenshots/storefront_user/01_login.png`; `docs/screenshots/cabinet/profile-form.png`; `docs/screenshots/cabinet/profile-saved.png`; `docs/screenshots/cabinet/renewal-selection.png`; `docs/screenshots/cabinet/renewal-result.png`; `screenshots/storefront_user/02_register.png`; `screenshots/storefront_user/07_connection.png`; `screenshots/storefront_user/09_support.png`; `screenshots/storefront_user/10_devices.png`; `screenshots/storefront_user/13_subscription.png`; `screenshots/storefront_user/14_payments.png`; `screenshots/storefront_user/18_security.png`; `docs/screenshots/README.md`; `apps/lucy-admin/web/e2e/cabinet-design.spec.ts`.
- Примечание: В галерее проверены регистрация, вход, профиль, подписка, устройства, конфигурация подключения, продление, платежи, поддержка и настройки. На изолированном VPS сняты форма и результат редактирования профиля, выбор тарифа и результат продления текущей подписки. Два браузерных сценария прошли. Продление и списание моделировались, это приёмка покрытия экранами.

> Регистрация; авторизация; профиль; подписка; устройства; конфигурация; продление; платежи; поддержка; настройки.

### REQ-QA-0012 — `PARTIAL`

- Источник: Часть I → Screenshot Coverage → Coverage → Telegram Mini App (строка 803). Продукт: Все три.
- Платформы: Telegram Mini App, браузерный стенд.
- Доказательство: `docs/img/miniapp-overview.png`; `docs/img/miniapp-plans.png`; `docs/img/miniapp-wallet.png`; `docs/img/miniapp-support.png`; `scripts/screenshots/miniapp.mjs`.
- Примечание: Просмотрены все восемь кадров Mini App. Видны нижняя навигация, главная с подпиской, тарифы, кошелёк, серверы, поддержка, рефералы и документы. Нужны кадры шагов покупки и оплаты, загрузки и отказа. Работа в клиенте Telegram требует отдельной проверки.

> Все основные экраны; навигация; покупка; подписка; платежи; ошибки; загрузка.

### REQ-QA-0013 — `NOT_TESTED`

- Источник: Часть I → Screenshot Coverage → Coverage → Telegram Bot (строка 807). Продукт: Все три.
- Примечание: Нет протокола диалога в Telegram от команды до оплаты, выдачи подписки и уведомления об ошибке. Нужны тестовый бот и тестовая касса.

> Команды; меню; диалоги; покупка; оплата; подписка; уведомления; ошибки.

### REQ-QA-0014 — `PARTIAL`

- Источник: Часть I → Screenshot Coverage → Coverage → Lucy Admin Web (строка 811). Продукт: Все три.
- Платформы: Lucy Admin Web.
- Доказательство: `docs/screenshots/README.md`; `apps/lucy-admin/web/e2e/support-attachments.spec.ts`; `scripts/audit/check_screenshots.py`; `apps/user-cabinet/src/support-attachments.test.tsx`.
- Примечание: Для Lucy Admin добавлена проверка восстановления файла после потери ответа и повторного выбора файла для следующего сообщения. Для обращений проверены доступное имя кнопки удаления, ограничение числа файлов, повтор загрузки после HTTP 503 и сохранение черновика. Для настроек есть снимки выбора языка и подсказки входа. Для остальных разделов нужны проверки действий и состояний на целевом выпуске.

> Dashboard; Users; Roles; Tariffs; Subscriptions; Payments; Payment Providers; Remnawave; VPN Nodes; Node Provisioning; MASQUE; Monitoring; Docker; Installer; Backup; Security; Logs; Automation; GitHub; Documentation и все дополнительные модули.

### REQ-QA-0015 — `PARTIAL`

- Источник: Часть I → Screenshot Coverage → Coverage → Lucy Admin Android/iOS (строка 815). Продукт: Все три.
- Платформы: Lucy Admin Android и iOS, демонстрационные данные.
- Доказательство: `.github/workflows/mobile-screenshots.yml`; `screenshots/mobile/android-admin-overview.png`; `screenshots/mobile/ios-admin-overview.png`; `screenshots/mobile/android-admin-ops.png`; `screenshots/mobile/ios-admin-ops.png`; `docs/screenshots/mobile/android-admin-payments.png`; `docs/screenshots/mobile/ios-admin-payments.png`; `docs/screenshots/README.md`.
- Примечание: На обеих платформах просмотрены по семь кадров. Видны навигация, сводка, готовность к запуску, очередь касс, состояние нод, операционный центр, поддержка и переход к веб-панели. Число клиентов в сводке не подтверждает экран управления пользователями. Требуются кадры пользователей, обновления, безопасности и результатов операций.

> Основные экраны; меню; пользователи; ноды; платежи; обновления; безопасность; диагностика; операции.

### REQ-QA-0016 — `PARTIAL`

- Источник: Часть I → Screenshot Coverage → Coverage → VPN Client Android/iOS (строка 819). Продукт: Все три.
- Платформы: Corgi Lusi VPN Client Android.
- Доказательство: `apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt`; `screenshots/client/home.png`; `screenshots/client/servers.png`; `screenshots/client/settings.png`; `screenshots/client/apps.png`; `screenshots/client/routing.png`; `screenshots/client/netlog.png`; `screenshots/client/stats.png`.
- Примечание: Просмотрены десять файлов Android с девятью различными SHA-256. Видны отключённый клиент, список серверов, настройки, выбор приложений, правила маршрутизации, сетевой журнал и статистика. Главная и home-v150 совпадают побайтно. Для полного критерия остаются iOS, onboarding, импорт и подписки, успешное подключение, PIN, биометрия и ошибки.

> Onboarding; импорт; подписки; серверы; подключение; настройки; PIN; биометрия; диагностика; Split Tunneling; Smart Routing; статистика; ошибки.

### REQ-QA-0017 — `NOT_TESTED`

- Источник: Часть I → Screenshot Coverage → Coverage → Installer and Node Maintenance (строка 823). Продукт: Все три.
- Примечание: Для полного прогона мастера нужны изолированные серверы и проверка каждого модуля после установки и удаления. В частности, не реализован AdGuard Home.

> Каталог; MTProto; HAProxy cascade; live test; GeoAssets; Xray ad block; AdGuard Home; RKN diagnostics; MSS clamp; panel access; Torrent-blocker; HTTPS; Status Page; BBR/BBR3; backups; snapshots; CrowdSec; HUBGuard; danger zone; remove component; clean server; protocol repair; reconnect stages.

### REQ-QA-0018 — `NOT_TESTED`

- Источник: Часть I → Screenshot Coverage → Coverage → Auto-selection (строка 827). Продукт: Все три.
- Примечание: Не подтверждено поведение плитки выбора и резервного маршрута на клиенте при изменении состава пула и отказе узла.

> Пул; состав; статистика; алгоритмы; настройки плитки; скрытие нод; выбор нод; обновление; ошибки; fallback.

### REQ-QA-0019 — `PASS`

- Источник: Часть I → Screenshot Coverage → Tools (строка 832). Продукт: Все три.
- Платформы: all products.
- Доказательство: `.github/workflows/ci.yml`; `.github/workflows/android-client.yml`; `apps/lucy-admin/web/e2e`.
- Примечание: Playwright (Chromium end-to-end), эмулятор Android (UI-тесты, VPN на эмуляторе), XCTest (iOS UI-тесты) — в CI каждого PR.

> Playwright; Android Emulator; XCTest и доступные инструменты автоматизации.

### REQ-QA-0020 — `PARTIAL`

- Источник: Часть I → Screenshot Coverage → Rules (строка 836). Продукт: Все три.
- Платформы: Lucy Admin Web и веб-кабинет.
- Доказательство: `docs/screenshots/README.md`; `apps/lucy-admin/web/e2e/support-attachments.spec.ts`; `scripts/audit/check_screenshots.py`.
- Примечание: В галерее есть кадры работающего приложения на 1280 × 720 и 390 × 844 с версией, коммитом и воспроизводимыми сценариями. Проверены блокировка отправки и сообщение об ошибке. Ещё нужны состояния загрузки и успеха и платформы из полного перечня.

> Скриншоты настоящие, из запущенного приложения, актуальные и привязанные к версии. Не генерировать фальшивые скриншоты и не использовать макеты как доказательство. Проверять desktop/mobile, адаптивность, loading, ошибки, успешные операции, доступность элементов, отсутствие чёрных и пустых экранов.

### REQ-QA-0021 — `PASS`

- Источник: Часть I → Screenshot Coverage → Document (строка 840). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `docs/SCREENSHOT_COVERAGE.md` — есть (`docs/SCREENSHOT_COVERAGE.md`).
- Доказательство: `docs/SCREENSHOT_COVERAGE.md`; `scripts/audit/check_screenshots.py`; `tests/test_screenshots.py`; `scripts/audit/run_full_audit.py`.
- Примечание: Реестр сопоставляет сохранённые изображения с продуктами и сценариями, сверяет размеры и SHA-256, перечисляет побайтные дубликаты и ограничения. Самостоятельные требования к визуальным сценариям и метаданным каждой съёмки оцениваются отдельно.

> docs/SCREENSHOT_COVERAGE.md

### REQ-QA-0022 — `PARTIAL`

- Источник: Часть I → Screenshot Coverage → Metadata (строка 844). Продукт: Все три.
- Платформы: Lucy Admin Web и веб-кабинет.
- Доказательство: `docs/screenshots/README.md`; `apps/lucy-admin/web/e2e/support-attachments.spec.ts`; `scripts/audit/check_screenshots.py`.
- Примечание: Для пяти кадров кабинета и веб-панели опубликованы маршрут, размер, дата, версия и SHA, проверяемое действие, наблюдаемый результат и контрольная сумма. Полнота этих данных для остального каталога изображений ещё не подтверждена.

> Приложение; модуль; маршрут; версия; дата; сценарий; ожидаемый/фактический результат; путь к скриншоту; статус.

### REQ-QA-0023 — `PASS`

- Источник: Часть I → Audit Automation → Directory (строка 881). Продукт: Все три.
- Платформы: all products.
- Доказательство: `scripts/audit/run_full_audit.py`; `.github/workflows/autonomous-audit.yml`; `tests/test_full_audit.py`; `docs/AUTONOMOUS_AUDIT.md`; `tests/test_full_audit.py::test_green_consistency_keeps_unfinished_products_and_strict_release_gate`.
- Примечание: В scripts/audit/ работает единая точка запуска. На проверочном слиянии 8368d949 для #676 выполнены 12 команд, включая сверку всех 657 требований, архитектуры, карты и матриц. Полный перечень отдельных скриптов учитывается в REQ-QA-0024.

> scripts/audit/

### REQ-QA-0024 — `PARTIAL`

- Источник: Часть I → Audit Automation → Scripts (строка 885). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `check_admin_parity.py` — нет; `check_android_client.py` — нет; `check_api_contracts.py` — нет; `check_auto_selection.py` — нет; `check_backup_restore.py` — нет; `check_balanced_development.py` — нет; `check_dependencies.py` — нет; `check_doc_links.py` — есть (`scripts/check-doc-links.py`); `check_docker.py` — нет; `check_documentation.py` — нет; `check_installation.py` — нет; `check_ios_client.py` — нет; `check_licenses.py` — нет; `check_masque_support.py` — нет; `check_migration_integrity.py` — нет; `check_mobile_builds.py` — нет; `check_mobile_ui.py` — нет; `check_node_maintenance.py` — нет; `check_node_provisioning.py` — нет; `check_payments.py` — нет; `check_products_separation.py` — нет; `check_protocol_repair.py` — нет; `check_release_artifacts.py` — нет; `check_remnawave.py` — нет; `check_repository_monorepo.py` — нет; `check_requirements.py` — нет; `check_runtime_placeholders.py` — есть (`scripts/check-runtime-placeholders.py`); `check_screenshots.py` — есть (`scripts/audit/check_screenshots.py`); `check_secrets.py` — нет; `check_server_security.py` — нет; `check_status_page.py` — нет; `check_tests.py` — нет; `check_vpn_protocols.py` — нет; `generate_audit_report.py` — нет; `generate_checklist.py` — нет; `generate_project_map.py` — есть (`scripts/generate-project-map.py`); `run_full_audit.py` — есть (`scripts/audit/run_full_audit.py`).
- Доказательство: `scripts/audit/run_full_audit.py`; `.github/workflows/autonomous-audit.yml`; `tests/test_full_audit.py`; `docs/AUTONOMOUS_AUDIT.md`.
- Примечание: Добавлен run_full_audit.py: выполняет семь существующих проверок реальных условий и собирает полный перечень требований. Остальные специализированные проверки исходного списка не подменены; полный продуктовый аудит не завершён.

> run_full_audit.py; check_requirements.py; check_documentation.py; check_doc_links.py; check_screenshots.py; check_admin_parity.py; check_products_separation.py; check_api_contracts.py; check_runtime_placeholders.py; check_secrets.py; check_dependencies.py; check_licenses.py; check_docker.py; check_installation.py; check_mobile_builds.py; check_release_artifacts.py; check_tests.py; check_masque_support.py; check_vpn_protocols.py; check_node_provisioning.py; check_balanced_development.py; check_payments.py; check_remnawave.py; check_android_client.py; check_ios_client.py; generate_project_map.py; generate_audit_report.py; generate_checklist.py; check_auto_selection.py; check_node_maintenance.py; check_backup_restore.py; check_server_security.py; check_protocol_repair.py; check_status_page.py; check_mobile_ui.py; check_repository_monorepo.py; check_migration_integrity.py.

### REQ-QA-0025 — `PASS`

- Источник: Часть I → Audit Automation → Workflow (строка 889). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `.github/workflows/autonomous-audit.yml` — есть (`.github/workflows/autonomous-audit.yml`).
- Доказательство: `scripts/audit/run_full_audit.py`; `.github/workflows/autonomous-audit.yml`; `tests/test_full_audit.py`; `docs/AUTONOMOUS_AUDIT.md`; `tests/test_workflows_parse.py::test_autonomous_audit_checks_its_own_outputs_and_retains_failures`.
- Примечание: Workflow autonomous-audit.yml с правами чтения выполнил аудит, проверил ссылки мобильного выпуска и выгрузил результат. Подтверждены запуск PR № 49330420599 и запуск main на 923e5ab. Ошибки команд не маскируются. Охват продуктовых сценариев отслеживается отдельно.

> .github/workflows/autonomous-audit.yml

### REQ-QA-0026 — `PASS`

- Источник: Часть I → Audit Automation → Artifacts (строка 893). Продукт: Все три.
- Платформы: all products.
- Названные файлы: `artifacts/audit/FULL_AUDIT_REPORT.md` — формируется при запуске аудита; `artifacts/audit/checklist-results.json` — формируется при запуске аудита.
- Доказательство: `scripts/audit/run_full_audit.py`; `.github/workflows/autonomous-audit.yml`; `tests/test_full_audit.py`; `docs/AUTONOMOUS_AUDIT.md`; `tests/test_full_audit.py::test_saved_audit_detects_damage_without_replacing_evidence`.
- Примечание: В архиве 16777396869 из запуска 49330420599 сверены SHA-256, 657 исходных записей, статусы и 12 журналов. Markdown совпал с отчётом из JSON. Повторная проверка --verify-results выявляет подмену коммита, данных и журналов. При сбое диагностика сохраняется.

> artifacts/audit/checklist-results.json; artifacts/audit/FULL_AUDIT_REPORT.md.

### REQ-QA-0027 — `PARTIAL`

- Источник: Часть I → Audit Automation → Rule (строка 897). Продукт: Все три.
- Платформы: all products.
- Доказательство: `scripts/audit/run_full_audit.py`; `.github/workflows/autonomous-audit.yml`; `tests/test_full_audit.py`; `docs/AUTONOMOUS_AUDIT.md`.
- Примечание: Аудит выполняет канонические проверки, валидаторы ссылок, заглушек и секретов; фиксирует ненулевые коды и тайм-ауты. Это реальные условия, но они не охватывают все обязательные сценарии из исходного промпта.

> Скрипты проверяют реальные условия, а не только наличие файлов.

### REQ-QA-0028 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Product And Service Reliability → Task (строка 1473). Продукт: Все три.
- Доказательство: `services/backend/app/main.py`; `tests/test_requirement_batch_shop_ops.py`; `docker-compose.yml`; `docs/OBSERVABILITY.md`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: Основной Compose опрашивает /health/ready. Отказ подключения к тестовой БД при доступном Redis проверен с ответом 503; доступная БД даёт готовность. Для полного критерия остаются пользовательские HTTP-сценарии остальных контейнеров.

> Проверить, что сервисы backend, admin, cabinet и bot, даже если Docker показывает UP, действительно отвечают по HTTP/API и выполняют пользовательские сценарии.

### REQ-QA-0029 — `PASS`

- Источник: Часть I → Completeness Supplement → Product And Service Reliability → Task (строка 1477). Продукт: Все три.
- Доказательство: `apps/lucy-admin/web/e2e/all-sections.spec.ts`; `apps/lucy-admin/web/e2e/cabinet-design.spec.ts`; `apps/lucy-admin/web/e2e/content-publishing.spec.ts`; `apps/lucy-admin/web/src/sections.ts`; `apps/user-cabinet/src/main.tsx`; `tests/passkey_browser_server.py`.
- Примечание: Chromium, 1440×900 и 390×844. Проверены 86 пунктов меню админки, 8 прямых ссылок и 22 раздела кабинета, включая условные пункты. Проверки охватывают адрес, содержимое, ошибки страницы и горизонтальную прокрутку. Отдельно проверены восстановление после 503 и переход из списка публикаций к статье. Изолированный API и тестовые данные. Работа внешних сервисов и физических устройств не проверялась.

> Проверить все страницы админки и кабинета: проблема «чёрных страниц» и недоступных модулей ранее уже сообщалась.

### REQ-QA-0030 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Product And Service Reliability → Task (строка 1481). Продукт: Все три.
- Доказательство: `services/backend/app/auth_api.py`; `tests/test_requirement_batch_shop_ops.py`; `tests/live/test_telegram_live.py`; `tests/test_telegram_bot.py`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: На тестовом боте Telegram в workflow 48042619000, job 147395555522, проверены getMe, polling, смена меню и чтение команд трёх языков: 1 passed. Локально прогнаны очередь и остановка сессии. Сквозная оплата через интерфейс Telegram остаётся открытой.

> Проверить Telegram Bot отдельно от статуса контейнера: webhook/polling, токен в окружении без его вывода, команды, callback, платежные сценарии и доступность Telegram API.

### REQ-QA-0031 — `PASS`

- Источник: Часть I → Completeness Supplement → Product And Service Reliability → Task (строка 1485). Продукт: Все три.
- Платформы: documentation, Android, iOS, CI/CD.
- Доказательство: `README.md`; `README.en.md`; `README.uk.md`; `docs/wiki/en/Mobile.md`; `docs/wiki/ru/Mobile.md`; `docs/wiki/uk/Mobile.md`; `scripts/audit/check-mobile-release-links.py`; `tests/test_download_links.py`; `.github/workflows/autonomous-audit.yml`.
- Примечание: 17.12.2026. Ссылки в трёх README и трёх статьях Wiki ведут к опубликованному мобильному тегу mobile-v3.9.5-3950-client-v1.10.6-1106. Проверены три APK, две неподписанные IPA и два ZIP для симулятора, ссылки на SHA-256, три манифеста обновления и сведения о подписи в mobile-channel.json. Проверка загрузок запускается в Autonomous audit. В предыдущей проверке от 27.11.2026 ссылки releases/latest/download относились к v28.161.0.

> Проверить, что все ссылки на мобильные приложения в README ведут на реальные релизы/артефакты, а не на несуществующие файлы.

### REQ-QA-0032 — `PASS`

- Источник: Часть I → Completeness Supplement → Product And Service Reliability → Task (строка 1489). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/INSTALLATION.md`; `docs/ru/new/TERMUX_GUIDE.md`.
- Примечание: Установка на VDS и управление с Android через Termux.

> Подготовить пошаговые инструкции для установки на тестовый VDS и управления с Android через Termux.

### REQ-QA-0033 — `PASS`

- Источник: Часть I → Completeness Supplement → Product And Service Reliability → Task (строка 1493). Продукт: Все три.
- Платформы: all products.
- Доказательство: `docs/ru/new/TERMUX_GUIDE.md`.
- Примечание: Раздел 9: задать и проверить git config user.name / user.email, в том числе в Termux; про приватную почту GitHub.

> Подготовить пошаговую инструкцию, как проверить git config user.name и user.email, в том числе с Android/Termux; не публиковать личный email без необходимости.

### REQ-QA-0034 — `PASS`

- Источник: Часть I → Completeness Supplement → Product And Service Reliability → Task (строка 1497). Продукт: Все три.
- Платформы: ['GitHub Wiki', 'documentation'].
- Доказательство: `docs/wiki/README.md`; `scripts/export_wiki.py`; `tests/test_wiki_export.py`.
- Примечание: Инструкция описывает включение Wikis, сохранение первой страницы, отдельный Git-адрес, сверку опубликованной версии и диагностику редиректа, 404 и отказов записи. Экспорт из исходников сохраняет 36 языковых страниц, общую Home и боковое меню. Регрессия проверяет переходы внутри каждого языка, смену языка, ссылки в основной репозиторий, отсутствие записи поверх существующего каталога и отказ при битой ссылке. Статус относится к инструкции и воспроизводимой подготовке страниц. Публикация на github.com учитывается отдельно.

> Подготовить подробную инструкцию создания/включения GitHub Wiki и диагностики, если Wiki не открывается.

### REQ-QA-0035 — `PASS`

- Источник: Часть I → Completeness Supplement → Product And Service Reliability → Task (строка 1501). Продукт: Все три.
- Платформы: documentation, Android, iOS, installation and recovery.
- Доказательство: `README.md`; `README.en.md`; `README.uk.md`; `docs/wiki/ru/Backup.md`; `docs/wiki/en/Backup.md`; `docs/wiki/uk/Backup.md`; `docs/ru/BACKUP_CURRENT.md`; `scripts/backup.sh`; `scripts/ci/restore-drill.sh`; `tests/test_current_documentation.py`; `tests/test_download_links.py`.
- Примечание: 27.11.2026. Во всех трёх README доступны установка из тега выпуска, обновление, восстановление .vpb и загрузка приложений. Имена Android APK проверяются для каждого языка и сверяются с опубликованным выпуском. Описаны неподписанные iOS IPA и пакеты симулятора. Регламент проверяет контрольную сумму до расшифровки и использует pg_restore для дампов магазина и Support Pro. Регрессия на прежних инструкциях обнаружила шесть ошибочных или неполных точек входа. Приёмка относится к документации. Реальная установка на VPS и подпись iOS учитываются отдельно.

> Обновить README с мобильными ссылками, установкой, обновлением и восстановлением.

### REQ-QA-0036 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Expanded Test Matrix → Payments (строка 1508). Продукт: Все три.
- Доказательство: `services/backend/app/payments.py`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: Подпись RollyPay отвергает чужое тело и просроченную метку. Не у каждой кассы в этом тесте прогнаны дубль, таймаут и возврат.

> Автоматические sandbox-сценарии для каждого доступного провайдера; positive/negative; duplicate webhook; invalid signature; wrong amount/currency/order; timeout; provider unavailable; retry; refund simulation; reconciliation; recurring renewal; notification retry; expired invoice; transaction replay; provider failover. Production tests только с разрешённым тестовым контуром и без несанкционированного списания.

### REQ-QA-0037 — `NOT_TESTED`

- Источник: Часть I → Completeness Supplement → Expanded Test Matrix → Remnawave (строка 1512). Продукт: Все три.
- Примечание: Контракт API проверяется отдельно. Нужен сквозной протокол изменения лимитов, повторной выдачи и восстановления после рассинхронизации с панелью.

> Создание/изменение/удаление тестового пользователя; выдача и продление подписки; смена тарифа; лимит устройств; лимит трафика; expiry; отключённая нода; API timeout; повтор запроса; рассинхронизация; backup/restore; журнал.

### REQ-QA-0038 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Expanded Test Matrix → Node Ops (строка 1516). Продукт: Все три.
- Доказательство: `services/backend/app/rw_plan.py`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: Диагностика планирует только preflight с report_only и не останавливает контейнеры. Не каждая ошибка диска, SSH и ACME прогнана.

> Для каждой серверной операции: dry-run; совместимость; порт занят/свободен; SSH недоступен; sudo отсутствует; диск заполнен; DNS ошибка; ACME failure; частичная установка; повторный запуск; rollback; удаление только компонента; восстановление.

### REQ-QA-0039 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Expanded Test Matrix → Auto Select (строка 1520). Продукт: Все три.
- Платформы: all products.
- Доказательство: `tests/test_rw_autoselect.py`.
- Примечание: Для четырёх алгоритмов проверены конфигурации Xray и поведение плитки на модели панели. При равных счётчиках сохраняется порядок пула. Устаревший счётчик отключённой ноды не влияет на выбор адреса. Проверены смена состава, скрытие, возврат, отказ всех нод и повтор после ошибки. Остались замеры самого ядра Xray при равных и устаревших метриках и проверка подписок в реальных клиентах.

> Проверить алгоритмы leastPing/leastLoad/roundRobin/random на детерминированных тестовых данных; равные метрики; устаревшие метрики; нода offline; все ноды offline; смена состава; скрытие; возвращение; подписка; разные клиентские форматы.

### REQ-QA-0040 — `NOT_TESTED`

- Источник: Часть I → Completeness Supplement → Expanded Test Matrix → Mobile (строка 1524). Продукт: Все три.
- Примечание: Нет полного протокола на физических мобильных устройствах со сменой сетей, энергосбережением, блокировкой и отменой биометрии.

> Android lifecycle; разрешения; VPNService; сеть Wi-Fi/mobile switching; reconnect; sleep/wake; low battery; PIN; biometric unavailable; biometric cancelled; lock/unlock; обновление подписки; импорт повреждённого профиля; несколько профилей; split tunneling; app crash recovery.

### REQ-QA-0041 — `PARTIAL`

- Источник: Часть I → Completeness Supplement → Expanded Test Matrix → Ui (строка 1528). Продукт: Все три.
- Доказательство: `apps/user-cabinet/src/giveaways.test.tsx`; `apps/user-cabinet/src/surveys.test.tsx`; `docs/ACCESSIBILITY_AUDIT.md`.
- Примечание: Для кабинета проверены состояния списка и карточки розыгрыша, пагинация, локализованные результаты и фокус при валидации опроса. Остаются полная матрица маршрутов и ролей всех трёх продуктов, браузеры и устройства.

> Каждый экран desktop/mobile; все кнопки; формы; empty state; loading; error; success; permissions; RBAC; pagination; filters; dialogs; keyboard; safe areas; accessibility.

### REQ-QA-0042 — `PASS`

- Источник: Часть II → II.1. Дополнительные технические ошибки и проверки (строка 1564). Продукт: Все три.
- Платформы: services/backend/API.
- Доказательство: `services/backend/app/db.py`; `docs/MASTER_EXECUTION_REPORTS.md`.

> - Проверить ранее упомянутую ошибку Python `ImportError: cannot import AsyncSessionLocal from app.db`; сообщение предлагало `SessionLocal`, но сначала изучить реальный session factory и импорты.

### REQ-QA-0043 — `PASS`

- Источник: Часть II → II.1. Дополнительные технические ошибки и проверки (строка 1565). Продукт: Все три.
- Платформы: Web.
- Доказательство: `apps/lucy-admin/web/src/safe.ts`; `tests/admin-safe.test.mjs`; `tests/test_mobile_layout.py`.
- Примечание: То же, что REQ-QA-0005.

> - Исправить JavaScript `Cannot read properties of undefined (reading 'trim')`.

### REQ-QA-0044 — `PASS`

- Источник: Часть II → II.1. Дополнительные технические ошибки и проверки (строка 1566). Продукт: Все три.
- Платформы: Web.
- Доказательство: `apps/lucy-admin/web/src/safe.ts`; `tests/admin-safe.test.mjs`.
- Примечание: То же, что REQ-QA-0006.

> - Исправить `(s || []).map is not a function`.

### REQ-QA-0045 — `PASS`

- Источник: Часть II → II.1. Дополнительные технические ошибки и проверки (строка 1567). Продукт: Все три.
- Платформы: server.
- Доказательство: `tests/test_v313.py`.

> - Проверить ошибку установщика `ERROR: installation failed at line 427`.

### REQ-QA-0046 — `PARTIAL`

- Источник: Часть II → II.1. Дополнительные технические ошибки и проверки (строка 1568). Продукт: Все три.
- Доказательство: `docker-compose.yml`; `services/backend/app/main.py`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: Healthcheck backend бьёт в /health, а не только смотрит состояние контейнера. Пользовательские сценарии в поднятом Compose не выполнялись.

> - Проверить `docker compose config`, volumes, networks, ports, healthchecks, статусы backend/admin/cabinet/bot и реальные пользовательские сценарии, а не только состояние контейнеров.

### REQ-QA-0047 — `NOT_TESTED`

- Источник: Часть II → II.1. Дополнительные технические ошибки и проверки (строка 1569). Продукт: Все три.
- Примечание: Проверки разделов в Chromium не покрывают путь пользователя в Telegram. Нужны совместный прогон с тестовым ботом и проверка недоступных маршрутов.

> - Проверить недоступные страницы и чёрные экраны админки и кабинета; проверить Telegram Bot end-to-end.

### REQ-QA-0048 — `PASS`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.1. Уровни тестов (строка 2377). Продукт: Все три.
- Платформы: all products.
- Доказательство: `.github/workflows/ci.yml`; `tests`.
- Примечание: Unit-тесты доменной логики — Backend (2 части) в CI каждого PR.

> - Unit tests для доменной логики и edge cases.

### REQ-QA-0049 — `PASS`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.1. Уровни тестов (строка 2378). Продукт: Все три.
- Доказательство: `services/backend/app/payments.py`; `tests/test_payment_contract.py`; `tests/test_requirement_batch_client_ops.py`; `tests/test_incident_workflow.py`; `tests/test_provider_contract_20260928.py`; `tests/test_remnawave_contract.py`; `tests/live/test_remnawave_live.py`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: Выполнены контрактные проверки HTTP API, webhook, десяти шлюзов общего реестра, адаптеров и клиента Remnawave. Внешние провайдеры в локальных тестах заменены тестовыми транспортами. Отдельный живой контракт панели на main 5b2d519 дал 12 passed. Это приёмка уровня тестирования, не аттестация каждого merchant account.

> - Contract tests для API, webhook, Remnawave и payment adapters.

### REQ-QA-0050 — `PASS`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.1. Уровни тестов (строка 2379). Продукт: Все три.
- Доказательство: `services/backend/app/bot.py`; `tests/test_telegram_bot.py`; `tests/test_incident_workflow.py`; `tests/test_payment_contract.py`; `.github/workflows/ci.yml`; `docs/prompts/PROMPT_VPN_SHOP_2026-12-10_STAGE_3.md`.
- Примечание: Временная PostgreSQL 16.2 и SQLite. Работник рассылок обработал очередь. Две независимые PostgreSQL-сессии распределили задания без ожидания и вернули отменённое задание в очередь. Административный HTTP API совместно с БД проверен на конкурентное изменение карточки. Команда и результат приведены в промежуточном отчёте.

> - Integration tests для БД, очередей, фоновых задач и сервисных взаимодействий.

### REQ-QA-0051 — `PASS`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.1. Уровни тестов (строка 2380). Продукт: Все три.
- Платформы: all products.
- Доказательство: `apps/lucy-admin/web/e2e`; `.github/workflows/ci.yml`.
- Примечание: E2E Playwright по админке и кабинету в CI каждого PR.

> - E2E tests для критических пользовательских и административных сценариев.

### REQ-QA-0052 — `PARTIAL`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.1. Уровни тестов (строка 2381). Продукт: Все три.
- Доказательство: `services/backend/app/payments.py`; `.github/workflows/ci.yml`; `tests/test_requirement_batch_client_ops.py`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/ApkCheck.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/ApkCheckTest.kt`; `packages/android-update/src/main/java/shop/corgi/update/ApkCache.kt`; `packages/android-update/src/test/java/shop/corgi/update/ApkCacheTest.kt`.
- Примечание: Неверная подпись и чужой адрес FreeKassa отклоняются, CI запускает hunspell. Полный разбор всех известных регрессий этим тестом не заменяется. Для исходников Android-клиента добавлены регрессии загрузки APK: параллельные запросы одной версии, обрыв связи, неверная SHA-256, ошибка перемещения проверенного пакета и сохранение более нового проверенного файла. Общий кэш подключён к исходникам VPN Shop, Lucy Admin и «Корги Люси Клиента». Тесты Kotlin/JVM охватывают обрыв загрузки, неверную SHA-256, ошибку перемещения, сохранение прежней версии и одновременные запросы. Для установки на устройстве требуется отдельная проверка.

> - Security tests и regression tests для известных ошибок.

### REQ-QA-0053 — `PARTIAL`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.1. Уровни тестов (строка 2382). Продукт: Все три.
- Платформы: all products.
- Доказательство: `.github/workflows/load-security.yml`; `tests/test_payment_load.py`.
- Примечание: Нагрузочный базовый прогон и тест нагрузки платежей; соак-тесты и нагрузка на живых нодах — только на VPS.

> - Load/soak tests для критичных API, платежей, очередей и VPN-node orchestration.

### REQ-QA-0054 — `PASS`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.1. Уровни тестов (строка 2383). Продукт: Все три.
- Платформы: all products.
- Доказательство: `.github/workflows/ci.yml`; `.github/workflows/android-client.yml`.
- Примечание: UI/instrumentation-тесты Android (эмулятор) и iOS (симулятор) в CI.

> - Mobile UI/instrumentation tests на Android и доступные iOS simulator tests.

### REQ-QA-0055 — `PARTIAL`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.1. Уровни тестов (строка 2384). Продукт: Все три.
- Доказательство: `scripts/upgrade-postgres19.sh`; `tests/test_postgres19_migration.py`; `tests/test_requirement_batch_client_ops.py`.
- Примечание: Скрипт переноса в PostgreSQL 19 не удаляет том и при сбое восстановления пишет, что том 18 не тронут. Чистый и обновляемый VDS не поднимались.

> - Installer/upgrade/restore tests на чистых и обновляемых окружениях.

### REQ-QA-0056 — `PARTIAL`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.1. Уровни тестов (строка 2385). Продукт: Все три.
- Доказательство: `services/backend/app/gateway_ops.py`; `tests/test_requirement_batch_shop_ops.py`.
- Примечание: Сухой пересчёт очереди касс не пишет приоритеты и не делает commit. Отдельного chaos-модуля в services нет. Боевой контур не задевался.

> - Chaos/failure injection только на изолированном тестовом контуре.

### REQ-QA-0057 — `PASS`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.2. Обязательные проверки регрессии (строка 2389). Продукт: Все три.
- Платформы: all products.
- Доказательство: `tests/test_subscription_commerce.py`.
- Примечание: test_purchase_retries_after_quote_expiry_do_not_debit_twice, test_postgres_parallel_different_quotes_cannot_reserve_twice.

> - Покупка/продление не создаёт дубли.

### REQ-QA-0058 — `PASS`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.2. Обязательные проверки регрессии (строка 2390). Продукт: Все три.
- Платформы: all products.
- Доказательство: `tests/test_v2014_security.py`; `tests/test_growth.py`.
- Примечание: test_duplicate_events_never_enter_payment_processing (по провайдерам), webhook Remnawave проверяется и не дублируется.

> - Повтор webhook безопасен.

### REQ-QA-0059 — `PASS`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.2. Обязательные проверки регрессии (строка 2391). Продукт: Все три.
- Платформы: all products.
- Доказательство: `tests/test_admin_coverage_ops.py`.
- Примечание: Неудачная выдача после оплаты остаётся ProvisioningOperation «failed» и выполняется повтором; платёж не теряется.

> - Ошибка Remnawave не теряет подтверждённый платёж.

### REQ-QA-0060 — `PARTIAL`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.2. Обязательные проверки регрессии (строка 2392). Продукт: Все три.
- Доказательство: `services/backend/app/node_health.py`; `tests/test_requirement_batch_client_ops.py`.
- Примечание: Сбой перезапуска одной ноды не останавливает обработку остальных. Ошибка снимка панели прерывает весь проход. Живые ноды не проверялись.

> - Недоступность одной ноды не ломает остальные.

### REQ-QA-0061 — `PASS`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.2. Обязательные проверки регрессии (строка 2393). Продукт: Все три.
- Платформы: ['Android client'].
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Backup.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/data/Store.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/ProxyBackupSchemeTest.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/data/VaultFailureTest.kt`; `apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/data/VaultTest.kt`; `docs/ru/new/ANDROID_CLIENT_APP.md`.
- Примечание: Неудачный импорт и восстановление не заменяют сохранённые профили. Две воспроизведённые ошибки исправлены. JVM проверяет ссылки, JSON, список серверов, повторяющиеся ID, ошибку шифрования и поздний ответ. После отказа сверены все значения хранилища и ручной выбор при повторном открытии. Реальный сетевой доступ к импортированным узлам не проверяется. Регрессия в VaultFailureTest — rejectedImportsKeepAllSavedBytesAndTheManualServerAfterReopening.

> - Неудачный импорт не повреждает действующий профиль.

### REQ-QA-0062 — `PARTIAL`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.2. Обязательные проверки регрессии (строка 2394). Продукт: Все три.
- Доказательство: `apps/vpn-client/android/app/src/main/java/shop/corgi/client/ui/MainActivity.kt`; `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/AppLock.kt`; `apps/vpn-client/android/app/src/test/java/shop/corgi/client/core/AppLockTest.kt`; `tests/test_requirement_batch_client_ops.py`.
- Примечание: Успех, отмена и уход с экрана меняют только блокировку интерфейса и не останавливают VPNService. На телефоне не проверялось.

> - PIN/биометрия не останавливают VPNService.

### REQ-QA-0063 — `PASS`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.2. Обязательные проверки регрессии (строка 2395). Продукт: Все три.
- Платформы: all products.
- Доказательство: `tests/test_rw_protocol_switch.py`.
- Примечание: test_rollback_returns_the_previous_transport_and_only_the_latest_run_can_be_rolled_back.

> - Изменение протокола имеет rollback.

### REQ-QA-0064 — `PASS`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.2. Обязательные проверки регрессии (строка 2396). Продукт: Все три.
- Платформы: services/backend/API, server.
- Доказательство: `scripts/ci/restore-drill.sh`; `scripts/backup.sh`.

> - Backup восстанавливается.

### REQ-QA-0065 — `PARTIAL`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.2. Обязательные проверки регрессии (строка 2397). Продукт: Все три.
- Доказательство: `services/backend/app/rw_plan.py`; `tests/test_requirement_batch_client_ops.py`.
- Примечание: План удаления называет один компонент и останавливает только его контейнеры. На сервере план не выполнялся.

> - Удаление одного компонента не затрагивает соседние сервисы.

### REQ-QA-0066 — `PARTIAL`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.2. Обязательные проверки регрессии (строка 2398). Продукт: Все три.
- Доказательство: `packages/localization/user.json`; `packages/localization/admin.json`; `tests/test_requirement_batch_client_ops.py`; `apps/lucy-admin/web/e2e/preferences-help.spec.ts`; `apps/lucy-admin/web/e2e/cabinet-design.spec.ts`; `docs/screenshots/README.md`.
- Примечание: Ключи ru/en/uk в user.json и admin.json совпадают. Chromium проверяет форму входа Lucy Admin Web на русском и английском: клавиатурную валидацию email, перевод трёх ошибок, сохранение полей при смене языка и расположение ошибки на ширинах 390 и 1280. Также проверены подписи кнопки подключения кабинета VPN Shop на трёх языках и трёх ширинах. Остальные формы и поверхности ещё требуют проверки.

> - Изменение локали не ломает layout и валидацию.

### REQ-QA-0067 — `PASS`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.2. Обязательные проверки регрессии (строка 2399). Продукт: Все три.
- Платформы: all products.
- Доказательство: `tests/test_integrity_report.py`; `tests/test_v2_0_0_product_and_critical_audit.py`; `tests/test_admin_customer_operations.py`.
- Примечание: Маршруты проверяют право роли; без права — 403.

> - Пользователь без нужных прав не может выполнить операцию через прямой API.

### REQ-QA-0068 — `PASS`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.2. Обязательные проверки регрессии (строка 2400). Продукт: Все три.
- Доказательство: `services/backend/app/rw_api.py`; `tests/test_requirement_batch_client_ops.py`; `apps/lucy-admin/web/src/rw-installer.tsx`; `apps/lucy-admin/web/e2e/rw-installer.spec.ts`; `tests/test_rw_installer.py`.
- Примечание: Регрессия опасного действия в мастере установки Lucy Admin. До исправления двойной щелчок отправлял две отмены. Chromium проверяет один запрос на отмену и один на запуск, взаимную блокировку кнопок и сохранение плана после отказа. На SQLite и PostgreSQL повторное подтверждение того же плана возвращает 409 без новых шагов. В браузере ответы установщика имитируются, API проверен отдельно.

> - Повторное нажатие опасной кнопки не запускает дублирующую операцию.

### REQ-QA-0069 — `PARTIAL`

- Источник: Часть IV → 34. Полная стратегия тестирования → 34.3. Test evidence (строка 2404). Продукт: Все три.
- Платформы: iOS shop demo simulator.
- Доказательство: `.github/workflows/ci.yml`; `scripts/ci/verify_xcuitest_results.py`; `tests/test_xcuitest_results.py`; `docs/IOS_UI_VERIFICATION.md`.
- Примечание: 18.11.2026: iOS UI сохраняет отдельный xcresult каждой разрешённой попытки, извлекает summary и принимает только четыре passed-теста без failed/skipped/expected failures. JSON verdict содержит commit/head SHA, branch и run ID/attempt; summary и логи сохраняются как artifact на 14 дней. Счётчики проверяются как целые числа верхнего уровня; неполный отчёт и прежний success proof не принимаются. Реальное выполнение новой проверки требует CI точной головы. Полный контракт evidence всех остальных отчётов, screenshots и внешних сценариев не подтверждён; статус PARTIAL.

> Каждый отчёт содержит commit SHA, branch, environment, tool versions, commands, exit codes, test counts, skipped tests, logs, screenshots, artifact links и known limitations. Redact secrets. Не заявлять coverage или pass rate без отчёта инструмента.


## Безопасность

### REQ-SEC-0001 — `PASS`

- Источник: Часть I → Git Security → Allowed (строка 938). Продукт: Все три.
- Доказательство: `.github/workflows/ci.yml`; `tests/test_workflows_parse.py`; `.github/workflows/publish-release.yml`; `docs/VERSIONING.md`.

> Feature branches; fix branches; pull requests; проверка изменений; CI; code review; безопасные релизы.

### REQ-SEC-0002 — `PASS`

- Источник: Часть I → Git Security → Forbidden (строка 942). Продукт: Все три.
- Доказательство: `.github/workflows/ci.yml`; `tests/test_workflows_parse.py`; `docs/prompts/MASTER_PROMPT_V6.md`; `docs/SECURITY_FINDINGS.md`.
- Примечание: Запреты соблюдаются: работа идёт через PR и squash-слияние; Trivy в CI ищет секреты в репозитории; настоящих платежей и действий на production не было.

> Force push; обход branch protection; переписывание чужой истории; удаление чужих изменений; удаление веток без разрешения; секреты в репозитории; публикация токенов; обход CAPTCHA/KYC/2FA; реальные платежи и возвраты без разрешения; удаление production-данных без разрешения; обновление production без проверок и разрешений.

### REQ-SEC-0003 — `PASS`

- Источник: Часть I → Git Security → External Blockers (строка 946). Продукт: Все три.
- Доказательство: `docs/requirements/status.json`; `scripts/audit/requirements_register.py`; `docs/ru/new/BACKLOG.md`; `docs/PAYMENT_PROVIDER_INVENTORY.md`.

> При отсутствии доступа/секретов отметить BLOCKED_EXTERNAL или BLOCKED_SECRETS, подготовить безопасную конфигурацию, выполнить sandbox-тесты и продолжить независимые задачи.

### REQ-SEC-0004 — `PARTIAL`

- Источник: Часть I → Git Security → Production Safety (строка 950). Продукт: Все три.
- Доказательство: `scripts/auto_update.py`; `tests/test_auto_update_agent.py`; `tests/test_admin_stepup.py`; `services/backend/app/rw_protocol_switch.py`; `tests/test_stage15_install.py`.
- Примечание: Опасные действия в панели требуют подтверждения, обновление делает копию и откат, наружу открыты только нужные порты. На настоящем сервере не проверено: нет VPS.

> Перед опасными действиями определить среду, сервер и права; сделать backup; подготовить rollback; показать последствия; получить разрешение. Не отключать защиту; не открывать лишние порты; не раскрывать токены, пароли, ключи, конфигурации пользователей, персональные данные и платёжные реквизиты. Вести audit log.

### REQ-SEC-0005 — `PASS`

- Источник: Часть IV → 32. Безопасность и privacy — расширение (строка 2351). Продукт: Все три.
- Доказательство: `docs/THREAT_MODEL.md`; `docs/SECURITY_MODEL_RU.md`.

> - Создать threat model для трёх продуктов и отдельно для payment, admin, node provisioning и mobile VPN client.

### REQ-SEC-0006 — `PASS`

- Источник: Часть IV → 32. Безопасность и privacy — расширение (строка 2352). Продукт: Все три.
- Доказательство: `docs/THREAT_MODEL.md`.

> - Провести STRIDE или эквивалентный threat analysis для доверительных границ.

### REQ-SEC-0007 — `PARTIAL`

- Источник: Часть IV → 32. Безопасность и privacy — расширение (строка 2353). Продукт: Все три.
- Доказательство: `docs/ru/new/SECURITY_AUDIT.md`; `docs/THREAT_MODEL.md`; `.github/workflows/load-security.yml`.
- Примечание: Аудиты этапов 3 и 16 прошли по основным классам OWASP; построчной сверки с ASVS, API Top 10 и MASVS с отметкой по каждому пункту нет.

> - Проверять OWASP ASVS/API/MASVS применительно к фактическому стеку.

### REQ-SEC-0008 — `PARTIAL`

- Источник: Часть IV → 32. Безопасность и privacy — расширение (строка 2354). Продукт: Все три.
- Доказательство: `docs/ru/new/SECURITY_AUDIT.md`; `tests/test_behaviour_csrf.py`; `tests/test_v2_1_0_ssrf_hardening.py`; `tests/test_admin_route_permissions.py`; `tests/test_rw_ssh.py`; `.github/workflows/load-security.yml`.
- Примечание: CSRF, SSRF, права, внедрение команд покрыты тестами; SQLi, XSS, обход путей проверены аудитом кода. Автоматического теста «чужой идентификатор» на все клиентские маршруты и теста гонок нет.

> - Проверять IDOR/BOLA, SSRF, SQLi, XSS, CSRF, path traversal, command injection, template injection, deserialization, open redirect, privilege escalation, race conditions и insecure direct object access.

### REQ-SEC-0009 — `PARTIAL`

- Источник: Часть IV → 32. Безопасность и privacy — расширение (строка 2355). Продукт: Все три.
- Доказательство: `docs/ru/new/SECURITY_AUDIT.md`; `tests/test_behaviour_csrf.py`; `tests/test_code_entry_rate_limits.py`; `tests/test_login_fallback_reset.py`; `tests/test_app_login.py`; `tests/test_stage15_install.py`.
- Примечание: CORS, CSRF, ограничения частоты, защита от перебора, сброс пароля и ключи входа проверены. Отдельных тестов на флаги cookie, CSP и ротацию refresh-токена в этом разделе не собрано.

> - Проверять CORS, CSP, cookie flags, session rotation, refresh token rotation, password reset, MFA support, rate limits и brute force protection.

### REQ-SEC-0010 — `PASS`

- Источник: Часть IV → 32. Безопасность и privacy — расширение (строка 2356). Продукт: Все три.
- Доказательство: `.github/workflows/ci.yml`; `tests/test_workflows_parse.py`; `.github/workflows/load-security.yml`; `scripts/ci/zap-summary.py`; `.trivyignore`; `docs/SECURITY_FINDINGS.md`.

> - Использовать secret scanning, dependency scanning, SAST, DAST и container scanning там, где доступны инструменты.

### REQ-SEC-0011 — `PASS`

- Источник: Часть IV → 32. Безопасность и privacy — расширение (строка 2357). Продукт: Все три.
- Доказательство: `.github/workflows/ci.yml`; `scripts/ci/check-licenses.py`; `tests/test_license_check.py`; `.github/workflows/publish-release.yml`; `tests/test_workflows_parse.py`.

> - Проверять SBOM, лицензии, уязвимые зависимости и происхождение бинарных артефактов.

### REQ-SEC-0012 — `PARTIAL`

- Источник: Часть IV → 32. Безопасность и privacy — расширение (строка 2358). Продукт: Все три.
- Доказательство: `services/backend/app/log_redact.py`; `services/backend/app/config.py`; `services/backend/app/error_log.py`; `tests/test_log_redact.py`; `tests/test_behaviour_plans_privacy.py`; `tests/test_runtime_settings.py`; `docs/ru/new/SECURITY_AUDIT.md`; `services/backend/app/support_ai.py`; `tests/test_support_ai.py`.
- Примечание: Секреты зашифрованы в базе и не отдаются интерфейсу. С v28.159.0 каждый процесс магазина (API, worker, бот, CLI) при импорте app.config ставит фабрику записей журнала: значения всех секретных настроек (токены, пароли, ключи, пароли внутри DATABASE_URL/REDIS_URL) и шаблоны token=/password:/Bearer/токен бота маскируются до того, как запись увидит любой обработчик — консоль, JSON-формат, журнал ошибок в базе. Тест tests/test_log_redact.py проверяет консоль, исключения, JSON-формат, строки доступа uvicorn и то, что обычные строки не меняются. Секреты, которые хранятся только в базе (ключи касс из панели), маскируются только шаблонами. Проверка PR выявила утечки повторно сформированного traceback в JSON и журнале ошибок и немаскированный stack_info: исправлены и добавлены регрессионные тесты. Полный PASS пока не доказан: произвольные значения ключей, хранящихся только в базе, короткие секреты и полные персональные данные не покрыты единой защитой всех каналов; остаются аудит и отрицательные тесты всех источников секретов/персональных данных. Изолированное воспроизведение подтверждает исправление трёх найденных выходов, но не заменяет полный CI и живую проверку. 17.11.2026: decrypt_secret регистрирует открытый текст секрета из базы (платёжные ключи, VPN/SSH и остальные значения вне .env) в той же фабрике журнала. Значения длиной 4–5 знаков маскируются только как отдельный токен, более длинные — в любом месте строки. PEM private key и URI vless/vmess/trojan/ss/hysteria2/tuic/wireguard маскируются шаблоном, в том числе в хвосте установщика. tests/test_log_redact.py проверяет секрет без подписи поля после расшифровки (консоль и traceback), короткий токен, который не съедает соседнее слово, незарегистрированное значение, которое остаётся видимым, и PEM/vless. Короче 4 знаков, change-me, полные персональные данные, print и журналы чужих программ по-прежнему не покрыты. Статус остаётся PARTIAL. 17.11.2026: AI-черновик поддержки фильтрует известные секреты и шаблоны credential/VPN через log_redact.mask, а также адреса email, на границе отправки обеим моделям (OpenAI-compatible/Anthropic): системный контекст, FAQ, тему и все сообщения. Ответ модели и текст ошибки фильтруются тем же способом. Исходная переписка в БД не меняется. Добавлены проверки HTTP JSON обеих схем, контекста из БД и безопасной ошибки; выполнение нового CI ещё требуется. Фильтр не гарантирует обезличивание имён, телефонов, адресов, неизвестных/неподписанных секретов и остальных PII; статус PARTIAL.

> - Не логировать токены, пароли, private keys, VPN credentials, payment secrets и полные персональные данные.

### REQ-SEC-0013 — `PARTIAL`

- Источник: Часть IV → 32. Безопасность и privacy — расширение (строка 2359). Продукт: Все три.
- Доказательство: `services/backend/app/operations_api.py`; `tests/test_requirement_batch_client_ops.py`.
- Примечание: Экспорт личных данных требует токен пользователя и не выбирает секрет сессии. Ссылка на вложение — путь сессии, а не подписанный URL со сроком. Импорт не проверен.

> - Проверять экспорт/импорт данных, права на скачивание, временные ссылки и срок действия.

### REQ-SEC-0014 — `PARTIAL`

- Источник: Часть IV → 32. Безопасность и privacy — расширение (строка 2360). Продукт: Все три.
- Доказательство: `apps/vpn-client/android/app/src/main/AndroidManifest.xml`; `apps/vpn-shop/android/app/src/main/AndroidManifest.xml`; `apps/lucy-admin/android/app/src/main/AndroidManifest.xml`; `apps/vpn-client/android/app/src/main/res/xml/network_security.xml`; `docs/THREAT_MODEL.md`.
- Примечание: Резервное копирование данных выключено, открытый HTTP запрещён, проверка сертификатов системная; про root сказано без гарантий. Экспортированные компоненты и deep links построчно не сверены; iOS и MASVS не проверены.

> - Для мобильных приложений проверить secure storage, deep links, exported components, backup rules, network security config, certificate validation и jailbreak/root limitations без ложных гарантий.

### REQ-SEC-0015 — `PASS`

- Источник: Часть IV → 32. Безопасность и privacy — расширение (строка 2361). Продукт: Все три.
- Доказательство: `docs/SECURITY_FINDINGS.md`.

> - Security findings классифицировать по severity, exploitability, impact, affected version, remediation и retest evidence.


## Архитектура

### REQ-ARCH-0001 — `PARTIAL`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов (строка 2128). Продукт: Все три.
- Доказательство: `docs/architecture/SYSTEM_OVERVIEW.md`; `docs/architecture/CONTEXT_MAP.md`.
- Примечание: Три продукта описаны как самостоятельные; клиент VPN отделён полностью. Магазин и панель администратора делят один процесс API и одну базу.

> Все три продукта имеют равную продуктовую значимость. При этом единый монорепозиторий не означает общую неразделённую бизнес-модель.

### REQ-ARCH-0002 — `PARTIAL`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.1. Общие доменные принципы (строка 2132). Продукт: Все три.
- Доказательство: `docs/architecture/CONTEXT_MAP.md`; `docs/architecture/DOMAIN_BOUNDARIES.md`.
- Примечание: Двенадцать областей сопоставлены с группами модулей. Это группы модулей одного процесса, а не отдельные контексты с контрактами.

> - Разделить bounded contexts: `vpn_client`, `shop`, `identity`, `billing`, `subscriptions`, `remnawave`, `nodes`, `admin`, `support`, `notifications`, `analytics`, `infrastructure`.

### REQ-ARCH-0003 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.1. Общие доменные принципы (строка 2133). Продукт: Все три.
- Доказательство: `docs/architecture/DOMAIN_BOUNDARIES.md`; `services/backend/app/security.py`; `services/backend/app/remnawave.py`; `apps/lucy-admin/web/src/components/ui/button.tsx`; `packages/localization/user.json`.

> - Общими могут быть UI primitives, дизайн-токены, API-клиенты, схемы DTO, localization utilities, telemetry abstractions, test helpers и security utilities.

### REQ-ARCH-0004 — `PARTIAL`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.1. Общие доменные принципы (строка 2134). Продукт: Все три.
- Доказательство: `docs/architecture/DOMAIN_BOUNDARIES.md`; `tests/test_admin_route_permissions.py`.
- Примечание: Права клиента и администратора, Support Pro и клиент VPN разделены. Данные областей магазина лежат в одной базе с общими моделями.

> - Разделить данные, права, бизнес-процессы и жизненные циклы самостоятельных продуктов.

### REQ-ARCH-0005 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.1. Общие доменные принципы (строка 2135). Продукт: Все три.
- Доказательство: `docs/architecture/CONTEXT_MAP.md`; `docs/architecture/API_CATALOG.md`; `docs/architecture/EVENT_CATALOG.md`; `docs/architecture/DOMAIN_OWNERSHIP.md`; `tests/test_architecture_docs.py::test_domain_contracts_cover_every_context_route_and_table`.
- Примечание: Определены владелец, ответственность, контракты, события и разрешённые вызовы 12 областей. Проверены 11 HTTP-маршрутов и импорт профиля Android. Все 162 таблицы моделей магазина и 29 таблиц Support Pro закреплены за областями с учётом службы. Фактические ограничения доступа проверяются отдельно по REQ-ARCH-0006.

> - Определить владельца каждого домена, публичные контракты, события, таблицы БД и разрешённые зависимости.

### REQ-ARCH-0006 — `PARTIAL`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.1. Общие доменные принципы (строка 2136). Продукт: Все три.
- Доказательство: `scripts/audit/check_architecture.py`; `tests/test_architecture_boundaries.py`; `docs/architecture/DOMAIN_BOUNDARIES.md`; `services/support-pro/tests/test_router_registration.py`.
- Примечание: Аудит разрешает только известные взаимные импорты app.main и модулей регистрации. В Support Pro устранены пять пар взаимных импортов. Строгий режим обнаружил 16 пар в магазине. Новые циклические связи запрещены. Доступ областей магазина к общим моделям пока не ограничен. Для PASS предстоит разделить регистрацию и создание приложений, устранить циклы и проверить доступ к таблицам.

> - Не допускать циклических зависимостей и прямого доступа одного сервиса к внутренним таблицам другого домена.

### REQ-ARCH-0007 — `PARTIAL`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.1. Общие доменные принципы (строка 2137). Продукт: Все три.
- Доказательство: `docs/architecture/CONTEXT_MAP.md`; `services/backend/app/remnawave.py`; `tests/test_remnawave_contract.py`.
- Примечание: С панелью, провайдерами, нодами и Support Pro магазин связан через API и webhook. Внутри магазина области вызывают функции друг друга напрямую.

> - Интеграции должны идти через API, события или документированные application services.

### REQ-ARCH-0008 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.1. Общие доменные принципы (строка 2138). Продукт: Все три.
- Доказательство: `docs/architecture/SERVICE_CONTRACTS.md`; `docs/architecture/CONTAINER_DIAGRAM.md`; `tests/test_architecture_docs.py`; `scripts/generate-architecture-docs.py`.
- Примечание: Составлены 36 карточек служб по четырём Compose-файлам. Для каждой зафиксированы роль и интерфейсы, зависимости и готовность, конфигурация и секреты, миграции и копии, наблюдаемость, развёртывание и откат. Тест сверяет полный состав и заполненность полей. Проверены наследование readiness и томов резервного API и отсутствие сети у volume_init. Это проверка контрактов по конфигурации и коду.

> - Для каждого сервиса определить: назначение, входы/выходы, зависимости, health/readiness, конфигурацию, секреты, миграции, логирование, метрики, backup, deploy и rollback.

### REQ-ARCH-0009 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.2. Архитектурные документы (строка 2142). Продукт: Все три.
- Доказательство: `docs/architecture/README.md`; `tests/test_architecture_docs.py`; `scripts/generate-architecture-docs.py`; `.github/workflows/ci.yml`.

> Создать и поддерживать:

### REQ-ARCH-0010 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.2. Архитектурные документы (строка 2143). Продукт: Все три.
- Названные файлы: `docs/architecture/SYSTEM_OVERVIEW.md` — есть (`docs/architecture/SYSTEM_OVERVIEW.md`).
- Доказательство: `docs/architecture/SYSTEM_OVERVIEW.md`; `tests/test_architecture_docs.py`.

> - `docs/architecture/SYSTEM_OVERVIEW.md`

### REQ-ARCH-0011 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.2. Архитектурные документы (строка 2144). Продукт: Все три.
- Названные файлы: `docs/architecture/CONTEXT_MAP.md` — есть (`docs/architecture/CONTEXT_MAP.md`).
- Доказательство: `docs/architecture/CONTEXT_MAP.md`; `tests/test_architecture_docs.py`.

> - `docs/architecture/CONTEXT_MAP.md`

### REQ-ARCH-0012 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.2. Архитектурные документы (строка 2145). Продукт: Все три.
- Названные файлы: `docs/architecture/CONTAINER_DIAGRAM.md` — есть (`docs/architecture/CONTAINER_DIAGRAM.md`).
- Доказательство: `docs/architecture/CONTAINER_DIAGRAM.md`; `tests/test_architecture_docs.py`.

> - `docs/architecture/CONTAINER_DIAGRAM.md`

### REQ-ARCH-0013 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.2. Архитектурные документы (строка 2146). Продукт: Все три.
- Названные файлы: `docs/architecture/DATA_FLOW.md` — есть (`docs/architecture/DATA_FLOW.md`).
- Доказательство: `docs/architecture/DATA_FLOW.md`; `tests/test_architecture_docs.py`.

> - `docs/architecture/DATA_FLOW.md`

### REQ-ARCH-0014 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.2. Архитектурные документы (строка 2147). Продукт: Все три.
- Названные файлы: `docs/architecture/DOMAIN_BOUNDARIES.md` — есть (`docs/architecture/DOMAIN_BOUNDARIES.md`).
- Доказательство: `docs/architecture/DOMAIN_BOUNDARIES.md`; `tests/test_architecture_docs.py`.

> - `docs/architecture/DOMAIN_BOUNDARIES.md`

### REQ-ARCH-0015 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.2. Архитектурные документы (строка 2148). Продукт: Все три.
- Названные файлы: `docs/architecture/API_CATALOG.md` — есть (`docs/architecture/API_CATALOG.md`).
- Доказательство: `docs/architecture/API_CATALOG.md`; `tests/test_architecture_docs.py`.

> - `docs/architecture/API_CATALOG.md`

### REQ-ARCH-0016 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.2. Архитектурные документы (строка 2149). Продукт: Все три.
- Названные файлы: `docs/architecture/EVENT_CATALOG.md` — есть (`docs/architecture/EVENT_CATALOG.md`).
- Доказательство: `docs/architecture/EVENT_CATALOG.md`; `tests/test_architecture_docs.py`.

> - `docs/architecture/EVENT_CATALOG.md`

### REQ-ARCH-0017 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.2. Архитектурные документы (строка 2150). Продукт: Все три.
- Доказательство: `docs/architecture/ADR/README.md`; `docs/architecture/ADR/0000-template.md`; `docs/architecture/ADR/0001-audit-seals-in-settings.md`; `tests/test_architecture_docs.py`.

> - `docs/architecture/ADR/`

### REQ-ARCH-0018 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.2. Архитектурные документы (строка 2151). Продукт: Все три.
- Названные файлы: `docs/architecture/THREAT_MODEL.md` — есть (`docs/architecture/THREAT_MODEL.md`).
- Доказательство: `docs/architecture/THREAT_MODEL.md`; `tests/test_architecture_docs.py`; `docs/THREAT_MODEL.md`.

> - `docs/architecture/THREAT_MODEL.md`

### REQ-ARCH-0019 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.2. Архитектурные документы (строка 2152). Продукт: Все три.
- Названные файлы: `docs/architecture/DEPLOYMENT_TOPOLOGY.md` — есть (`docs/architecture/DEPLOYMENT_TOPOLOGY.md`).
- Доказательство: `docs/architecture/DEPLOYMENT_TOPOLOGY.md`; `tests/test_architecture_docs.py`.

> - `docs/architecture/DEPLOYMENT_TOPOLOGY.md`

### REQ-ARCH-0020 — `PASS`

- Источник: Часть IV → 24. Продуктовая архитектура и границы доменов → 24.2. Архитектурные документы (строка 2154). Продукт: Все три.
- Доказательство: `docs/architecture/ADR/README.md`; `docs/architecture/ADR/0000-template.md`; `docs/architecture/ADR/0001-audit-seals-in-settings.md`; `docs/architecture/ADR/0002-drift-check-is-read-only.md`; `docs/architecture/ADR/0003-pin-actions-and-scanner-by-digest.md`; `docs/architecture/ADR/0004-apps-self-update-from-github.md`; `docs/architecture/ADR/0005-runtime-images-without-packaging-tools.md`; `docs/architecture/ADR/0006-folder-layout-in-stages-with-shims.md`; `docs/architecture/ADR/0007-foreign-sources-ideas-only.md`; `docs/architecture/ADR/0008-hourly-backups-rpo-rto.md`; `docs/architecture/ADR/0009-installer-resumes-from-the-failed-stage.md`; `docs/architecture/ADR/0010-client-secrets-in-android-keystore.md`; `docs/architecture/ADR/0011-log-records-masked-at-creation.md`; `tests/test_architecture_docs.py`; `docs/architecture/ADR/0012-distribution-readiness-and-progress.md`; `docs/architecture/ADR/0013-remnawave-update-opt-in.md`; `docs/architecture/ADR/0014-shop-entrypoint.md`; `docs/architecture/ADR/0015-sandbox-payment-acceptance.md`; `docs/architecture/ADR/0016-support-pro-routers.md`; `docs/architecture/ADR/0017-accept-interim-tree.md`; `docs/OWNER_DECISIONS.md`; `tests/test_architecture_docs.py::test_every_decision_record_has_the_required_parts`; `tests/test_rw_autoupdate.py::test_new_installation_needs_opt_in_even_during_update_window`; `tests/test_main_split.py`; `tests/test_sandbox_without_gateways.py`; `services/support-pro/tests/test_router_registration.py`; `tests/test_release_readiness.py`.
- Примечание: В реестре 17 архитектурных решений. Оформлены прежние ограничения автообновления Remnawave, размера точки входа и реальных платежей, а также решения о маршрутах Support Pro и приёмке состава файлов. Тест сверяет даты, статусы, порядковые номера, заголовки, шесть обязательных разделов, наличие двух вариантов и локальные ссылки. Решения со временем пересматриваются в новых записях.

> Для значимых решений оформлять ADR: контекст, варианты, решение, последствия, риски, обратимость, дата и статус.


## Производительность и стоимость

### REQ-PERF-0001 — `PARTIAL`

- Источник: Часть IV → 36. Управление производительностью и стоимостью (строка 2421). Продукт: Все три.
- Доказательство: `docs/ru/new/PERFORMANCE_AUDIT.md`; `tests/test_payment_load.py`.
- Примечание: Проверены индексы, конкурентные оплаты и пул соединений. Время ответа API, память, процессор, время сборки, размеры образов и приложений не измерены: стенда нет.

> - Измерить baseline API latency, DB query performance, memory, CPU, startup, build times, image sizes и mobile app size.

### REQ-PERF-0002 — `PARTIAL`

- Источник: Часть IV → 36. Управление производительностью и стоимостью (строка 2422). Продукт: Все три.
- Доказательство: `docs/ru/new/PERFORMANCE_AUDIT.md`.
- Примечание: Найдены лишние индексы, внешние ключи без индекса, выборка без ограничения и 57 списков без limit (PERF-01…04). N+1 и размеры ответов на настоящих данных не проверялись.

> - Найти N+1 queries, неоптимальные индексы, неограниченные выборки, большие payloads и ненужные polling loops.

### REQ-PERF-0003 — `PARTIAL`

- Источник: Часть IV → 36. Управление производительностью и стоимостью (строка 2423). Продукт: Все три.
- Доказательство: `tests/test_pagination.py`; `docs/ru/new/PERFORMANCE_AUDIT.md`.
- Примечание: Постраничная выдача есть у больших списков и покрыта тестом; 57 справочных списков отдаются целиком.

> - Добавить pagination и bounded queries.

### REQ-PERF-0004 — `PASS`

- Источник: Часть IV → 36. Управление производительностью и стоимостью (строка 2424). Продукт: Все три.
- Доказательство: `docs/ru/new/PERFORMANCE_AUDIT.md`; `tests/test_code_entry_rate_limits.py`; `services/backend/app/remnawave_shop_api.py`; `tests/test_subscription_refresh_limits.py`; `tests/test_v300_realise.py`; `tests/test_support_attachments.py`; `tests/test_payment_load.py`; `tests/test_rw_installer.py`; `tests/test_admin_customer_operations.py`; `services/backend/app/main.py`; `services/backend/app/runtime_security.py`; `services/backend/app/rw_jobs.py`; `tests/test_webhook_capacity.py::test_payment_webhooks_share_capacity_before_db_and_recover`; `tests/test_webhook_capacity.py::test_default_burst_handles_eight_now_and_eight_after_release`; `tests/test_webhook_capacity.py::test_chunked_webhook_still_obeys_body_limit`; `tests/test_admin_customer_operations.py::test_bulk_action_size_boundaries`; `tests/test_support_attachments.py::test_decoded_attachment_size_boundary`; `tests/test_rw_installer.py::test_cancel_and_stale_runs`.
- Примечание: Определены и проверены лимиты загрузок, тел запросов, обновления подписки, обработки вебхуков, установок через SSH и массовых операций. Один процесс API допускает 8 активных вебхуков и ещё 8 ожидающих до секунды. Проверены переполнение, тайм-аут, отмена и повтор после освобождения места. Пропускная способность production не измерялась.

> - Определить лимиты на uploads, request bodies, subscription refresh, webhook concurrency, SSH jobs и bulk actions.

### REQ-PERF-0005 — `PASS`

- Источник: Часть IV → 36. Управление производительностью и стоимостью (строка 2425). Продукт: Все три.
- Доказательство: `services/backend/app/pnl.py`; `apps/lucy-admin/web/src/reconciliation.tsx`; `docs/EXTERNAL_DEPENDENCIES.md`; `tests/test_admin_coverage_finance.py::test_external_costs_are_separate_from_variable_provider_fees`; `tests/test_admin_coverage_finance.py::test_year_end_cost_report_excludes_adjacent_months_and_unpaid_orders`; `apps/lucy-admin/web/e2e/pnl-costs.spec.ts`.
- Примечание: Lucy Admin показывает помесячные расходы на API, SMS, почту, кассы, хранилище, мониторинг и CI. Процентные комиссии отделены от фиксированных. Проверены пропущенные ставки, смена года, возвраты и добавление с удалением в браузере на двух ширинах. Счета вводятся вручную в рублях. Автоматического импорта счетов и отключения услуг нет.

> - Контролировать стоимость внешних API, SMS/email, платежных провайдеров, storage, monitoring и CI.

### REQ-PERF-0006 — `PASS`

- Источник: Часть IV → 36. Управление производительностью и стоимостью (строка 2426). Продукт: Все три.
- Доказательство: `docs/EXTERNAL_DEPENDENCIES.md`; `docs/THIRD_PARTY_NOTICES.md`.
- Примечание: Платных сервисов и регулярных расходов работа не добавляла: все внешние зависимости перечислены, обязательных платных среди них нет.

> - Не вводить платные сервисы и recurring расходы без согласования владельца.

### REQ-PERF-0007 — `PARTIAL`

- Источник: Часть IV → 36. Управление производительностью и стоимостью (строка 2427). Продукт: Все три.
- Доказательство: `docs/PERFORMANCE_BASELINE.md`; `tests/load/bench_survey_page.py`; `tests/test_surveys.py`; `tests/load/bench_giveaway_page.py`; `tests/test_support_attachments.py::test_conversation_and_draft_lists_only_read_attachment_metadata`.
- Примечание: На PostgreSQL 19.0 измерены медиана и p95 до и после изменений для списков опросов, розыгрышей, сообщений поддержки и черновых вложений. Сверены ответы обработчиков. Для остальных оптимизаций нужны собственные сравнительные замеры.

> - Оптимизации подтверждать benchmark до/после.
