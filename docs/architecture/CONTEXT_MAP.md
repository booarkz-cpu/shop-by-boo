# Карта предметных областей

Мастер-промпт называет двенадцать областей. В таблице — где каждая из них находится в коде сегодня.
Области — это группы модулей одного процесса `backend`, кроме поддержки (отдельная служба) и клиента VPN (отдельное приложение).

| Область | Где в коде | Свои таблицы | С кем связана |
| --- | --- | --- | --- |
| `identity` — вход и учётные записи | `services/backend/app/account_*.py`, `security.py`, `passkeys.py` | Клиенты, администраторы, сессии | Все |
| `billing` — платежи | `services/backend/app/payment*.py`, `payments*.py`, модули провайдеров | Платежи, события провайдеров, финансовый журнал | `subscriptions`, `identity` |
| `subscriptions` — подписки и тарифы | `services/backend/app/subscription*.py`, `subscriptions.py`, `customer_*.py` | Тарифы, подписки, устройства | `billing`, `remnawave` |
| `shop` — витрина и клиентские интерфейсы | `services/backend/app/bot*.py`, `telegram_bot.py`, `cabinet_*.py`, `mobile_*.py`; `apps/user-cabinet/`, `apps/telegram-mini-app/` | Содержимое, меню, баннеры | `identity`, `subscriptions`, `billing` |
| `remnawave` — панель | `services/backend/app/remnawave*.py`, `rw_extensions.py`, `rw_autoselect.py`, `rw_drift.py` | События панели | `subscriptions`, `nodes` |
| `nodes` — серверы | `services/backend/app/rw_*.py` (установка, модули, SSH), `node_*.py` | Установки, серверы, задачи установки | `remnawave`, `infrastructure` |
| `admin` — панель администратора | `services/backend/app/admin_*.py`; `apps/lucy-admin/web/` | Журнал действий, настройки | Все |
| `support` — поддержка | `services/support-pro/`; мост `services/backend/app/support_*.py` | Отдельная база Support Pro | `identity` |
| `notifications` — уведомления | `services/backend/app/push_*.py`, `mail_*.py`, `ops_alerts.py`, `automation.py` | Очередь писем, шаблоны | `shop`, `remnawave` |
| `analytics` — аналитика | `services/backend/app/app_*.py` (события приложений), отчёты панели | События приложений | `shop`, `billing` |
| `infrastructure` — установка, копии, обновления | `scripts/`, `infrastructure/`, `services/backend/app/auto_update_api.py`, `rw_autoupdate.py`, `backups_api.py`, `backup_verify.py` | Настройки, снимки | `nodes`, `admin` |
| `vpn_client` — клиент VPN | `apps/vpn-client/android/` | Нет: данные на устройстве | Только выпуски на GitHub |

Для проектирования изменений используйте [перечень ответственных областей, разрешённых вызовов и таблиц](DOMAIN_OWNERSHIP.md). В таблице выше показаны фактические связи, включая косвенные.

## Как области связаны

```mermaid
flowchart LR
  shop --> identity
  shop --> subscriptions
  shop --> billing
  billing --> subscriptions
  subscriptions --> remnawave
  remnawave --> nodes
  nodes --> infrastructure
  admin --> billing
  admin --> subscriptions
  admin --> remnawave
  admin --> nodes
  notifications --> shop
  remnawave --> notifications
  support --> identity
  vpn_client -. подписка по ссылке .-> remnawave
```

## Способы связи

| Связь | Способ |
| --- | --- |
| Клиентские интерфейсы → магазин | HTTP API |
| Магазин → панель Remnawave | REST API панели через один клиент `services/backend/app/remnawave.py` |
| Панель → магазин | Webhook с подписью |
| Провайдер → магазин | Webhook с подписью и повторной сверкой у провайдера |
| Магазин → нода | SSH с проверкой отпечатка ключа сервера |
| Магазин ↔ Support Pro | HTTP по служебному секрету |
| Области внутри `backend` | Вызовы функций модулей и общая база |

Последняя строка — главное отличие от требований промпта. Подробно: [DOMAIN_BOUNDARIES.md](DOMAIN_BOUNDARIES.md).
