# Lucy Admin · карта модулей

Сверка REQ-ADMIN-0003 от 14 декабря 2026 года. Названия и порядок взяты из [мастер-промпта](prompts/MASTER_PROMPT_V6.md). Идентификаторы соответствуют [разделам веб-панели](../apps/lucy-admin/web/src/sections.ts). Прочерк означает, что отдельный экран пока не подтверждён. Ссылки ведут к коду, тестам и документам для следующей проверки.

В таблице 54 пункта. Она помогает найти нужный раздел и показывает, что ещё предстоит проверить. Для функциональной приёмки нужны результаты выполнения операций, проверки прав и отдельная сверка мобильных клиентов.

| № | Модуль | Раздел веб-панели | Что доступно или требует проверки |
| --- | --- | --- | --- |
| 1 | Dashboard | `dashboard` | Сводка работы магазина |
| 2 | Users | `crm`, `users` | Поиск клиентов и пользователей VPN |
| 3 | Roles | `admins` | Администраторы и назначенные права |
| 4 | Tariffs | `plans`, `constructor` | Готовые тарифы и конструктор |
| 5 | Subscriptions | `subscriptionOperations` | Изменение действующих подписок |
| 6 | Payments | `payments` | Журнал платежей |
| 7 | Payment Providers | `providers` | Подключение платёжных агентов |
| 8 | Remnawave | `remnawave` | Управление панелью и профилями |
| 9 | VPN Nodes | `nodes` | Состояние и нагрузка узлов |
| 10 | Node Provisioning | `rwInstaller` | Мастер установки ноды |
| 11 | MASQUE | `protocolSwitch` | Встроенные панели MASQUE и подписки. [Источник](../apps/lucy-admin/web/e2e/masque-panel.spec.ts) |
| 12 | VLESS/REALITY | `rwExtensions` | Конструктор профиля VLESS с REALITY |
| 13 | Hysteria 2 | `install` | Карточка «Все протоколы на одной ноде». Hysteria 2 входит в общий план. Отдельное включение здесь не проверено. [Источник](../apps/lucy-admin/web/e2e/install-hub.spec.ts) |
| 14 | Server Monitoring | `monitoring`, `health` | Проверки компонентов и фоновых процессов |
| 15 | Network Monitoring | `availability`, `networkIntel` | Доступность сети и сведения об узлах |
| 16 | Telegram Bot | `telegramBot` | Настройка бота |
| 17 | Telegram Mini App | `content`, `appConfig` | Меню и конфигурация Mini App |
| 18 | User Cabinet | `cabinet` | Вкладки кабинета и страницы |
| 19 | VPN Client Management | `apps` | Проверить отдельное управление самостоятельным клиентом. Раздел описывает приложения магазина. [Источник](../.github/workflows/android-client.yml) |
| 20 | Commercial App Management | `apps`, `mobileLayout` | Версии и экраны приложений магазина |
| 21 | Android Builds | `apps` | Есть загрузки и версии. Запуск сборки из панели не подтверждён. [Источник](../.github/workflows/build-mobile.yml) |
| 22 | iOS Builds | `apps` | Есть загрузки и версии. Подписание и запуск сборки из панели не подтверждены. [Источник](../.github/workflows/build-mobile.yml) |
| 23 | GitHub | `releases` | Обновления из GitHub. Управление репозиторием целиком не подтверждено. [Источник](../apps/lucy-admin/web/src/ecosystem-updates.tsx) |
| 24 | CI/CD | `deployments` | Постепенное развёртывание. Управление заданиями CI из панели не подтверждено. [Источник](../.github/workflows/ci.yml) |
| 25 | Pull Requests | — | Отдельный интерфейс просмотра и согласования PR не подтверждён. [Источник](../.github/workflows/ci.yml) |
| 26 | Releases | `releases` | Просмотр версий и обновлений. Выпуск публичного релиза проверяется отдельно. [Источник](../.github/workflows/publish-release.yml) |
| 27 | Docker | `monitoring` | Проверить доступные операции с контейнерами. Сборка образов выполняется вне панели. [Источник](../.github/workflows/docker.yml) |
| 28 | Installer | `rwInstaller`, `install` | Мастер и каталог операций с серверами |
| 29 | Database | `health`, `backups` | Состояние базы и копии. Управление миграциями не подтверждено. [Источник](../docs/POSTGRES19_MIGRATION_PREFLIGHT.md) |
| 30 | Backup/Restore/Rollback | `backups`, `recovery` | Проверить восстановление и откат из одной версии на изолированной копии |
| 31 | Updates | `releases` | Обновление компонентов магазина |
| 32 | Security Center | `security`, `sessions` | Вход, защита панели и активные сеансы |
| 33 | Audit Logs | `audit` | Журнал действий администраторов |
| 34 | API Management | `controlCenter` | Есть перечень маршрутов. Управление ключами и лимитами отдельно не подтверждено. [Источник](../docs/ru/new/ADMIN_CONTROL_MATRIX.md) |
| 35 | Notifications | `notifications` | Отправка уведомлений |
| 36 | Support | `support`, `supportPro` | Обращения клиентов и состояние Support Pro |
| 37 | Localization | `content` | Проверить полноту перевода команд и интерфейсов. [Источник](../apps/lucy-admin/web/src/i18n.tsx) |
| 38 | Documentation | `documents` | Документы и ответы клиентам. Справка оператора проверяется отдельно. [Источник](../docs/ru/new/ADMIN_MODULES.md) |
| 39 | System Settings | `runtimeSettings` | Настройки без перезапуска |
| 40 | Automation Center | `automationCenter` | Центр автоматизации |
| 41 | Autonomous Audit | — | Аудит есть в репозитории. Экран в панели не подтверждён. [Источник](../scripts/audit/run_full_audit.py) |
| 42 | Checklist Dashboard | `opsReadiness` | Есть проверка готовности продаж. Сводка всего реестра в панели не подтверждена. [Источник](../docs/AUTONOMOUS_ACCEPTANCE_CHECKLIST.md) |
| 43 | Screenshot Coverage | — | Есть отчёт по снимкам. Экран в панели не подтверждён. [Источник](../docs/SCREENSHOT_COVERAGE.md) |
| 44 | Admin Feature Parity | — | Есть матрица функций. Экран в панели не подтверждён. [Источник](../docs/ADMIN_FEATURE_PARITY_MATRIX.md) |
| 45 | Payment Testing | `staging` | Проверка платежей в тестовом режиме. [Источник](../docs/ru/new/PAYMENT_TESTING.md) |
| 46 | Protocol Compatibility | `protocolSwitch`, `install` | Проверить совместимость по клиентам. Выбор транспорта не доказывает совместимость. [Источник](../tests/test_rw_transports.py) |
| 47 | Infrastructure Diagnostics | `operations`, `health` | Диагностика инфраструктуры и состояния компонентов |
| 48 | Node Installation and Maintenance | `rwInstaller`, `install` | План установки и обслуживание узлов |
| 49 | Auto-selection Management | `autoselect` | Пул и алгоритм автоматического выбора |
| 50 | Subscription Status Page | `subscriptionPortal` | Страница подписки на домене оператора |
| 51 | Server Protection | `install` | Каталог операций защиты сервера |
| 52 | Dangerous Operations | `install` | Подтверждение опасных операций. Проверить отмену и отсутствие побочных эффектов. [Источник](../apps/lucy-admin/web/e2e/install-hub.spec.ts) |
| 53 | Repair and Recovery | `recovery` | Восстановление. Сквозная проверка ремонта требует изолированного стенда |
| 54 | Migration Tools | `customerOperations` | Импорт клиентов. Перенос всей установки отдельно не подтверждён. [Источник](../docs/MIGRATION_MAPPING.md) |
