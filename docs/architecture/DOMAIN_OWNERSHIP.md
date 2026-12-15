# Ответственность за данные и контракты

Владелец всех двенадцати областей — владелец проекта Corgi Lusi. Он отвечает за совместимость публичных интерфейсов, правила хранения и согласованность миграций. Столбец «Ответственность» определяет, к какой области относится решение. Например, возвратом занимается `billing`, пересчётом срока доступа занимается `subscriptions`, а доставкой письма занимается `notifications`.

## Контракты и разрешённые вызовы

Таблица задаёт разрешённые прямые зависимости внутри проекта. Строка указывает вызывающую область, последний столбец перечисляет допустимые цели. Обратный вызов требует отдельной записи. Любую новую связь сначала добавляют в эту таблицу и проверяют её контракт. Разрешение на вызов не даёт прав на изменение чужих таблиц.

У каждой области указан один проверяемый вход. Полный перечень HTTP-операций и прав приведён в [каталоге API](../API_ENDPOINTS.md). Входящие события, внутренние записи и каналы доставки перечислены в [каталоге событий](EVENT_CATALOG.md). Обращения к внешним системам описаны в [карте областей](CONTEXT_MAP.md). Клиент VPN принимает профиль по выбору пользователя и не требует учётной записи магазина.

| Область | Ответственность | Реализация входа | Контракт | Событие или результат | Разрешённые вызовы |
| --- | --- | --- | --- | --- | --- |
| `identity` | Проверка личности и отзыв сессий | `services/backend/app/cabinet_api.py` | `POST /api/auth/login` | При входе создаётся сессия. Подозрительная попытка поступает в журнал безопасности. | `notifications` |
| `billing` | Приём денег, возвраты и сверка | `services/backend/app/payments_api.py` | `POST /api/payments/create` | Провайдер присылает результат оплаты. После сверки магазин отражает операцию в журнале. | `identity`, `subscriptions`, `notifications` |
| `subscriptions` | Тариф, срок и право доступа | `services/backend/app/subscriptions.py` | `GET /api/me/subscriptions` | При выдаче доступа меняется состояние операции. По окончании срока клиент получает уведомление. | `identity`, `billing`, `remnawave`, `notifications` |
| `shop` | Витрина, корзина и заказы | `services/backend/app/main.py` | `GET /api/plans` | Команда Telegram или действие в кабинете запускает выбор тарифа и создание заказа. | `identity`, `subscriptions`, `billing`, `support`, `notifications`, `analytics` |
| `remnawave` | Обмен с внешней панелью | `services/backend/app/remnawave_events.py` | `POST /api/webhooks/remnawave` | Панель сообщает об исчерпании трафика или окончании срока. Обработчик сохраняет событие и передаёт его автоматизации. | `subscriptions`, `nodes`, `notifications` |
| `nodes` | Состояние и обслуживание серверов | `services/backend/app/platform_api.py` | `POST /api/agent/heartbeat` | Агент передаёт сигнал доступности. При потере связи оператор получает оповещение. | `remnawave`, `infrastructure`, `notifications` |
| `admin` | Права операторов, настройки и аудит | `services/backend/app/admin_api.py` | `GET /api/admin/audit` | Изменения оператора записываются в журнал действий. Просмотр требует права чтения. | `identity`, `billing`, `subscriptions`, `shop`, `remnawave`, `nodes`, `support`, `notifications`, `analytics`, `infrastructure` |
| `support` | Обращения, вложения и ответы | `services/backend/app/customer_ops_api.py` | `POST /api/me/support/tickets` | Создание обращения открывает переписку. Для обмена между службами используется HTTP-мост. | `identity`, `notifications` |
| `notifications` | Доставка писем, push и сообщений | `services/backend/app/notifications_status_api.py` | `GET /api/me/notifications` | Правило выбирает адресатов. Результат отправки push сохраняется отдельно для каждого устройства. | `identity`, `shop`, `remnawave` |
| `analytics` | Агрегация выручки и затрат | `services/backend/app/pnl.py` | `GET /api/admin/pnl` | Отчёт читает платежи и расходы за выбранный период. Чтение не создаёт финансовых операций. | `billing`, `shop`, `subscriptions` |
| `infrastructure` | Выпуски, мониторинг и восстановление | `services/backend/app/backups_api.py` | `GET /api/admin/backups` | Завершение копирования и проверка восстановления дают отдельные результаты. Сбой передаётся оператору. | `admin`, `nodes`, `notifications` |
| `vpn_client` | Локальный профиль и подключение | `apps/vpn-client/android/app/src/main/java/shop/corgi/client/core/Profiles.kt` | `Profile.fromText` | Пользователь импортирует текст профиля. Результат остаётся на устройстве. Серверное событие магазина не требуется. | Нет |

## Таблицы по областям

Ключ таблицы состоит из имени службы и имени таблицы. Например, у магазина и Support Pro разные журналы `audit_logs`. За изменение схемы отвечает указанная область. У клиента VPN серверных таблиц нет. Служебные записи системы миграций и таблицы внешней панели в эту опись моделей приложений не входят.

| Область | Служба | Таблицы |
| --- | --- | --- |
| `identity` | backend | `users`, `customer_import_jobs`, `customer_import_identities`, `admin_users`, `auth_exchange_codes`, `admin_sessions`, `user_sessions`, `security_incidents`, `security_incident_events`, `webauthn_credentials`, `device_blacklist`, `account_actions`, `account_merge_aliases`, `account_merge_authorizations`, `account_merge_operations`, `webauthn_challenges`, `customer_passkeys`, `customer_passkey_challenges`, `user_consents` |
| `billing` | backend | `history_import_jobs`, `imported_payments`, `payments`, `financial_ledger`, `promo_redemptions`, `promo_reservations`, `referral_rewards`, `referral_level_rewards`, `payment_provider_events`, `referral_ledger`, `auto_renew_methods`, `refund_requests`, `withdrawal_requests`, `fraud_signals`, `payout_transactions`, `payment_provider_health`, `payment_tax_profiles`, `payment_invoices`, `payment_chargebacks`, `payment_risk_assessments`, `payment_provider_metrics`, `gift_cards`, `corporate_invoices`, `payment_price_experiments`, `partner_commissions`, `partner_withdrawals`, `stars_subscriptions`, `fiscal_receipts`, `store_subscriptions` |
| `subscriptions` | backend | `imported_subscription_links`, `plans`, `subscriptions`, `traffic_packages`, `entitlement_quotes`, `entitlement_operations`, `tariff_constructors`, `tariff_constructor_options`, `provisioning_operations`, `user_devices`, `trial_grants`, `family_groups`, `family_members`, `cancellation_feedback`, `subscription_freezes`, `grace_squads` |
| `shop` | backend | `bot_menu_items`, `cabinet_menu_items`, `custom_fields`, `menu_images`, `promotions`, `promo_codes`, `gift_codes`, `gift_redemptions`, `advertisements`, `campaigns`, `resellers`, `corporate_accounts`, `corporate_members`, `surveys`, `survey_responses`, `giveaways`, `giveaway_entries`, `content_pages`, `content_revisions`, `promo_groups`, `promo_group_members`, `promo_audiences`, `shop_carts`, `referral_contests`, `loyalty_members`, `feedback_ratings`, `feedback_callback_receipts`, `telegram_bot_state` |
| `remnawave` | backend | `remnawave_events`, `sub_requests`, `panel_user_changes`, `panel_api_stats`, `vpn_sessions`, `wg_configs`, `first_connect_waits`, `remnawave_servers`, `remnawave_installations`, `remnawave_deployment_steps`, `remnawave_domains` |
| `nodes` | backend | `node_agents`, `agent_actions`, `network_intel`, `network_intel_sources`, `terminal_sessions`, `terminal_chunks`, `terminal_snippets`, `torrent_detections`, `connection_observations`, `abuse_violations`, `connection_reports`, `speed_tests` |
| `admin` | backend | `customer_batch_operations`, `audit_logs`, `app_settings`, `runtime_setting_state`, `runtime_setting_changes`, `feature_flags`, `incident_activity`, `shop_api_keys`, `outbound_webhooks`, `platform_plugins`, `plugin_publishers`, `plugin_packages`, `plugin_installs`, `plugin_deliveries`, `plugin_event_cursors` |
| `support` | backend | `support_tickets`, `support_messages`, `support_attachments`, `support_import_links`, `support_topology_operations` |
| `notifications` | backend | `broadcasts`, `notifications`, `push_devices`, `push_deliveries`, `automation_rules`, `account_mail`, `dmarc_reports`, `dmarc_records`, `dmarc_intake_state`, `automation_executions`, `push_campaigns`, `push_campaign_recipients`, `status_subscribers` |
| `analytics` | backend | `app_events`, `user_activity`, `infra_costs` |
| `infrastructure` | backend | `backup_jobs`, `worker_states`, `release_records`, `jobs`, `status_components`, `deployments`, `backup_verifications`, `monitoring_checks`, `e2e_runs`, `e2e_cases`, `e2e_webhook_captures`, `system_errors` |
| `support` | support-pro | `teams`, `operators`, `categories`, `macros`, `clients`, `tickets`, `messages`, `attachments`, `ticket_reads`, `notifications`, `audit_logs`, `settings`, `knowledge_articles`, `holidays`, `automation_rules`, `webhook_endpoints`, `call_requests`, `channel_identities`, `work_items`, `saved_views`, `login_sessions`, `portal_access`, `incidents`, `incident_tickets`, `shop_sync_state`, `email_channel_state`, `email_links`, `helpdesk_state`, `helpdesk_links` |

## Проверка при изменениях

Запустите `python -m pytest -q tests/test_architecture_docs.py -k domain_contracts`. Тест сравнит список областей с исходным заданием, каждую точку входа с исходным кодом, HTTP-методы с каталогом и таблицы с моделями двух приложений. При добавлении модели укажите её ровно один раз для соответствующей службы.

[Границы областей](DOMAIN_BOUNDARIES.md) описывают фактические ограничения. В частности, доступ к общим моделям внутри магазина ещё не ограничен по областям. Приведённый перечень определяет порядок проектирования и проверки изменений.
