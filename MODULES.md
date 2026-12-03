> Актуальный дистрибутив: `v29.1.0`; runtime/API: `21.5.1`. Точные границы готовности указаны в текущей матрице покрытия.

> Актуальная инструкция v21.5.1. head магазина `0094_store_subscriptions`, Support Pro `0009`.

# Компоненты проекта

| Каталог / сервис | Назначение |
| --- | --- |
| `services/backend/app`, `services/backend/worker.py` | API магазина, checkout, выдача, финансовый журнал, задачи и бот |
| `services/backend/alembic` | Миграции PostgreSQL; текущий head `0094_store_subscriptions` |
| `admin` | Административная React-панель, поиск, таблицы и операторские действия |
| `cabinet` | Общий пользовательский React-интерфейс |
| `miniapp` | Telegram-поверхность, импортирующая общий кабинет |
| `support-pro` | Отдельная поддержка и защищённый мост; ревизия `0009` расширяет поле для зашифрованных секретов двухфакторной аутентификации |
| `apps/vpn-shop/android`, `apps/lucy-admin/android` | Исходники Android клиента и администратора |
| `apps/vpn-shop/ios`, `apps/lucy-admin/ios` | Исходники iOS клиента и администратора |
| `desktop`, `browser-extension`, `corgi-cli` | Дополнительные клиентские инструменты; проверяйте отдельные README |
| `deploy`, `scripts` | Установка, backup/update/recovery, диагностика и упаковка |
| `tests`, `.github/workflows` | Регрессии, CI, сборки и публикация |

[Архитектура](docs/ru/WORKSPACE_ARCHITECTURE.md), [точная функциональная матрица](docs/ru/WORKSPACE_COVERAGE.md), [эксплуатация](OPERATIONS_RUNBOOK_RU.md).

Текущие дополнения: [настройки без перезапуска](docs/ru/RUNTIME_SETTINGS_CURRENT.md), [объединение аккаунтов](docs/ru/ACCOUNT_MERGE_CURRENT.md), [ключи доступа администратора](docs/ru/ADMIN_PASSKEYS.md), [метрики, dashboard и alerts](docs/ru/OPERATIONS_MONITORING.md). Мобильный workflow использует версию текущего манифеста; без owner signing secrets APK/IPA не объявляются подписанными production assets.
