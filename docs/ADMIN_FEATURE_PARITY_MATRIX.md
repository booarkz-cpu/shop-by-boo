# Соответствие функций Lucy Admin

Число административных операций — **706**. Метод HTTP и путь взяты из [каталога OpenAPI](API_ENDPOINTS.md). Для каждого интерфейса ссылка указывает на исходник вызова. Права проверяет сервер. В последнем столбце приведено условие доступа из каталога.

Число в столбце «Статус» показывает, у скольких из трёх интерфейсов найден вызов. «—» означает, что прямой вызов с этим методом и шаблоном пути не сопоставлен. Часть веб-компонентов собирает запросы во время работы. Возможность открыть веб-панель с одноразовым билетом указана отдельной операцией.

«Карточка» означает, что сервер присылает действие и его параметры. Кнопка доступна, когда пользователь видит эту карточку, данные удовлетворяют её условиям и роль допускает действие. Приёмку на устройствах, совпадение параметров и результат операций проверяют отдельно.

В столбце «Тест» дана ссылка на тест с HTTP-запросом, вызовом соответствующего обработчика или объявленным сценарием Playwright. Пустая ячейка оставляет покрытие открытым для ручной сверки. Результат запуска тестов в эту матрицу не входит.

## Операции API

| Функция | Метод и путь API | Web | Android | iOS | Статус | Тест | Доступ и ограничения |
| --- | --- | --- | --- | --- | --- | --- | --- |
| List Admins | `GET /api/admin/admins` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_admins` |
| Create Admin | `POST /api/admin/admins` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_security.py) | право `manage_admins` |
| Delete Admin | `DELETE /api/admin/admins/{admin_id}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_security.py) | право `manage_admins` |
| Update Admin | `PUT /api/admin/admins/{admin_id}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_security.py) | право `manage_admins` |
| Get Postbacks | `GET /api/admin/ads/postbacks` | — | — | — | 0/3 | — | право `analytics.read` |
| Put Postbacks | `PUT /api/admin/ads/postbacks` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | — | право `settings.runtime.write` |
| Create Ad | `POST /api/admin/advertisements` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_marketing` |
| Delete Ad | `DELETE /api/admin/advertisements/{item_id}` | — | — | — | 0/3 | — | право `manage_marketing` |
| Update Ad | `PUT /api/admin/advertisements/{item_id}` | — | — | — | 0/3 | — | право `manage_marketing` |
| Admin Analytics | `GET /api/admin/analytics` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `analytics.read` |
| Economics | `GET /api/admin/analytics/economics` | [Вызов](../apps/lucy-admin/web/src/economics.tsx) | — | — | 1/3 | — | право `analytics.read` |
| Put Spend | `PUT /api/admin/analytics/economics/spend` | [Вызов](../apps/lucy-admin/web/src/economics.tsx) | — | — | 1/3 | [Тест](../tests/test_economics.py) | право `settings.runtime.write` |
| Retention | `GET /api/admin/analytics/retention` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_growth.py) | право `read` |
| Traffic | `GET /api/admin/analytics/traffic` | — | — | — | 0/3 | — | право `analytics.read` |
| Get Anti Sharing | `GET /api/admin/anti-sharing` | [Вызов](../apps/lucy-admin/web/src/growthTools.tsx) | — | — | 1/3 | — | право `security.manage` |
| Put Anti Sharing | `PUT /api/admin/anti-sharing` | [Вызов](../apps/lucy-admin/web/src/growthTools.tsx) | — | — | 1/3 | [Тест](../tests/test_anti_sharing.py) | право `security.manage` |
| Admin Analytics | `GET /api/admin/app-analytics` | [Вызов](../apps/lucy-admin/web/src/appGrowth.tsx) | — | — | 1/3 | — | право `analytics.read` |
| Admin App Config Reset | `DELETE /api/admin/app-config` | [Вызов](../apps/lucy-admin/web/src/appConfig.tsx) | — | — | 1/3 | [Тест](../tests/test_app_config.py) | право `manage_content` |
| Admin App Config | `GET /api/admin/app-config` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_app_config.py) | право `read` |
| Admin App Config Save | `PUT /api/admin/app-config` | [Вызов](../apps/lucy-admin/web/src/appConfig.tsx) | — | — | 1/3 | [Тест](../tests/test_app_config.py) | право `manage_content` |
| Themes | `GET /api/admin/app-config/themes` | — | — | — | 0/3 | — | право `read` |
| Admin Apps | `GET /api/admin/apps` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | [Тест](../tests/test_cabinet_apps_block.py) | право `read` |
| Save Apps | `PUT /api/admin/apps` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_cabinet_apps_block.py) | право `manage_content` |
| Delete Client Logo | `DELETE /api/admin/apps/logo` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Upload Client Logo | `POST /api/admin/apps/logo` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin App Download | `GET /api/admin/apps/{app_id}/download` | — | — | — | 0/3 | — | право `read` |
| Delete App File | `DELETE /api/admin/apps/{app_id}/file` | — | — | — | 0/3 | — | право `manage_content` |
| Upload App File | `POST /api/admin/apps/{app_id}/file` | — | — | — | 0/3 | — | право `manage_content` |
| Admin Audit | `GET /api/admin/audit` | [Вызов](../apps/lucy-admin/web/src/control-center.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_center.py) | право `read` |
| Get State | `GET /api/admin/audit-seal` | — | — | — | 0/3 | — | право `read` |
| Post Verify | `POST /api/admin/audit-seal/verify` | — | — | — | 0/3 | — | право `read` |
| Admin Login | `POST /api/admin/auth/login` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | [Тест](../tests/test_behaviour_auth.py) | вход администратора |
| Admin Logout | `POST /api/admin/auth/logout` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | вход администратора |
| Mfa Disable | `POST /api/admin/auth/mfa/disable` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_behaviour_auth.py) | право `manage_own_mfa` |
| Mfa Enable | `POST /api/admin/auth/mfa/enable` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_own_mfa` |
| Mfa Setup | `POST /api/admin/auth/mfa/setup` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_own_mfa` |
| Mfa Status | `GET /api/admin/auth/mfa/status` | — | — | — | 0/3 | — | право `read` |
| Login Options | `POST /api/admin/auth/passkeys/login/options` | [Вызов](../apps/lucy-admin/web/src/passkeys.tsx) | — | — | 1/3 | — | вход администратора |
| Login Verify | `POST /api/admin/auth/passkeys/login/verify` | [Вызов](../apps/lucy-admin/web/src/passkeys.tsx) | — | — | 1/3 | — | вход администратора |
| Registration Options | `POST /api/admin/auth/passkeys/registration/options` | [Вызов](../apps/lucy-admin/web/src/passkeys.tsx) | — | — | 1/3 | — | право `security.passkeys` |
| Registration Verify | `POST /api/admin/auth/passkeys/registration/verify` | [Вызов](../apps/lucy-admin/web/src/passkeys.tsx) | — | — | 1/3 | — | право `security.passkeys` |
| Admin Telegram Login | `POST /api/admin/auth/telegram` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | вход администратора |
| Redeem Web Ticket | `POST /api/admin/auth/ticket` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_web_ticket.py) | вход администратора |
| Issue Web Ticket | `POST /api/admin/auth/web-ticket` | — | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 2/3 | [Тест](../tests/test_admin_web_ticket.py) | вход администратора |
| Get Auto Update | `GET /api/admin/auto-update` | [Вызов](../apps/lucy-admin/web/src/autoUpdate.tsx) | — | — | 1/3 | — | право `ops.releases` |
| Put Auto Update | `PUT /api/admin/auto-update` | [Вызов](../apps/lucy-admin/web/src/autoUpdate.tsx) | — | — | 1/3 | [Тест](../tests/test_auto_update_api.py) | право `settings.runtime.write` |
| Run Auto Update | `POST /api/admin/auto-update/run` | [Вызов](../apps/lucy-admin/web/src/autoUpdate.tsx) | — | — | 1/3 | [Тест](../tests/test_auto_update_api.py) | право `settings.runtime.write` |
| Automation Center | `GET /api/admin/automation-center` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Delete Campaign | `DELETE /api/admin/automation/campaigns/{campaign_id}` | [Вызов](../apps/lucy-admin/web/src/automation.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_security.py) | право `manage_marketing` |
| Catalog | `GET /api/admin/automation/catalog` | [Вызов](../apps/lucy-admin/web/src/automation.tsx) | — | — | 1/3 | [Тест](../tests/test_growth.py) | право `read` |
| Create Preset | `POST /api/admin/automation/presets/{preset_id}` | [Вызов](../apps/lucy-admin/web/src/automation.tsx) | — | — | 1/3 | [Тест](../tests/test_growth.py) | право `feature_flags.manage` |
| Delete Rule | `DELETE /api/admin/automation/rules/{rule_id}` | [Вызов](../apps/lucy-admin/web/src/automation.tsx) | — | — | 1/3 | — | право `feature_flags.manage` |
| Preview | `GET /api/admin/automation/rules/{rule_id}/preview` | [Вызов](../apps/lucy-admin/web/src/automation.tsx) | — | — | 1/3 | — | право `read` |
| List Backups | `GET /api/admin/backups` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Backup Config | `GET /api/admin/backups/config` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Update Backup Config | `PUT /api/admin/backups/config` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `manage_admins` |
| Run Backup | `POST /api/admin/backups/run` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `manage_admins` |
| Get Telegram Backup | `GET /api/admin/backups/telegram` | [Вызов](../apps/lucy-admin/web/src/growthTools.tsx) | — | — | 1/3 | — | право `backups.read` |
| Put Telegram Backup | `PUT /api/admin/backups/telegram` | [Вызов](../apps/lucy-admin/web/src/growthTools.tsx) | — | — | 1/3 | [Тест](../tests/test_promo_generator_and_tg_backup.py) | право `backups.write` |
| Send Now | `POST /api/admin/backups/telegram/send-now` | [Вызов](../apps/lucy-admin/web/src/growthTools.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `backups.write` |
| Delete Backup | `DELETE /api/admin/backups/{backup_id}` | — | — | — | 0/3 | — | право `manage_admins` |
| Download Backup | `GET /api/admin/backups/{backup_id}/download` | — | — | — | 0/3 | — | право `manage_admins` |
| Restore Backup | `POST /api/admin/backups/{backup_id}/restore` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `backups.restore` |
| Approve Restore | `POST /api/admin/backups/{backup_id}/restore/approve` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `backups.restore` |
| Request Restore | `POST /api/admin/backups/{backup_id}/restore/request` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `backups.restore` |
| Validate Backup Archive | `POST /api/admin/backups/{backup_id}/validate` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `backups.write` |
| Verify Backup | `POST /api/admin/backups/{backup_id}/verify` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `backups.write` |
| Get Monitor | `GET /api/admin/block-monitor` | [Вызов](../apps/lucy-admin/web/src/blockMonitor.tsx) | — | — | 1/3 | [Тест](../tests/test_block_monitor.py) | право `ops.diagnostics` |
| Put Monitor | `PUT /api/admin/block-monitor` | [Вызов](../apps/lucy-admin/web/src/blockMonitor.tsx) | — | — | 1/3 | [Тест](../tests/test_block_monitor.py) | право `settings.runtime.write` |
| Add Probe | `POST /api/admin/block-monitor/probes` | [Вызов](../apps/lucy-admin/web/src/blockMonitor.tsx) | — | — | 1/3 | [Тест](../tests/test_block_monitor.py) | право `settings.runtime.write` |
| Delete Probe | `DELETE /api/admin/block-monitor/probes/{probe_id}` | [Вызов](../apps/lucy-admin/web/src/blockMonitor.tsx) | — | — | 1/3 | [Тест](../tests/test_block_monitor.py) | право `settings.runtime.write` |
| List Banners | `GET /api/admin/bot/banners` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_bot_banners.py) | право `read` |
| Banners Enabled | `PUT /api/admin/bot/banners-enabled` | [Вызов](../apps/lucy-admin/web/src/botBanners.tsx) | — | — | 1/3 | [Тест](../tests/test_bot_banners.py) | право `manage_content` |
| Reset Banner | `DELETE /api/admin/bot/banners/{key}` | [Вызов](../apps/lucy-admin/web/src/botBanners.tsx) | — | — | 1/3 | [Тест](../tests/test_bot_banners.py) | право `manage_content` |
| Upload Banner | `POST /api/admin/bot/banners/{key}` | [Вызов](../apps/lucy-admin/web/src/botBanners.tsx) | — | — | 1/3 | [Тест](../tests/test_bot_banners.py) | право `manage_content` |
| Banner Visibility | `PUT /api/admin/bot/banners/{key}/visibility` | [Вызов](../apps/lucy-admin/web/src/botBanners.tsx) | — | — | 1/3 | [Тест](../tests/test_bot_banners.py) | право `manage_content` |
| Admin Bot Start Image Delete | `DELETE /api/admin/bot/start-image` | — | — | — | 0/3 | — | право `manage_content` |
| Admin Bot Start Image | `POST /api/admin/bot/start-image` | — | — | — | 0/3 | — | право `manage_content` |
| Admin Branding Favicon | `POST /api/admin/branding/favicon` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Branding Logo | `POST /api/admin/branding/logo` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Branding Delete | `DELETE /api/admin/branding/{kind}` | — | — | — | 0/3 | — | право `manage_content` |
| Create Broadcast | `POST /api/admin/broadcasts` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | право `manage_broadcasts` |
| Retry Broadcast | `POST /api/admin/broadcasts/{broadcast_id}/retry` | — | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 2/3 | — | право `manage_broadcasts` |
| Admin Texts | `GET /api/admin/cabinet-texts` | [Вызов](../apps/lucy-admin/web/src/cabinet-texts.tsx) | — | — | 1/3 | [Тест](../tests/test_cabinet_texts.py) | право `read` |
| Put Texts | `PUT /api/admin/cabinet-texts` | [Вызов](../apps/lucy-admin/web/src/cabinet-texts.tsx) | — | — | 1/3 | [Тест](../tests/test_cabinet_texts.py) | право `manage_content` |
| Admin Cabinet Guides | `GET /api/admin/cabinet/guides` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Cabinet Guide | `PUT /api/admin/cabinet/guides/{platform}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Cabinet Menu | `GET /api/admin/cabinet/menu` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Cabinet Menu Create | `POST /api/admin/cabinet/menu` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Cabinet Menu Delete | `DELETE /api/admin/cabinet/menu/{item_id}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Cabinet Menu Update | `PUT /api/admin/cabinet/menu/{item_id}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Get Gate | `GET /api/admin/channels` | — | — | — | 0/3 | — | право `marketing.read` |
| Put Gate | `PUT /api/admin/channels` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | — | право `manage_marketing` |
| Churn | `GET /api/admin/churn` | — | — | — | 0/3 | — | право `analytics.read` |
| Put Churn | `PUT /api/admin/churn` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | — | право `manage_marketing` |
| Offer | `POST /api/admin/churn/{user_id}/offer` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `manage_marketing` |
| Admin Cohorts | `GET /api/admin/cohorts` | [Вызов](../apps/lucy-admin/web/src/insightsV52.tsx) | — | — | 1/3 | — | право `analytics.read` |
| Admin Quality | `GET /api/admin/connection-quality` | — | — | — | 0/3 | — | право `ops.diagnostics` |
| Admin Content | `GET /api/admin/content` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_behaviour_plans_privacy.py) | право `read` |
| Control Center | `GET /api/admin/control-center` | [Вызов](../apps/lucy-admin/web/src/control-center.tsx) | — | — | 1/3 | — | право `read` |
| Admin List | `GET /api/admin/corporate` | [Вызов](../apps/lucy-admin/web/src/corporate.tsx) | — | — | 1/3 | — | право `read` |
| Admin Create | `POST /api/admin/corporate` | — | — | — | 0/3 | — | право `manage_users` |
| List Corporate | `GET /api/admin/corporate-accounts` | — | — | — | 0/3 | [Тест](../tests/test_pagination.py) | право `read` |
| Create Corporate | `POST /api/admin/corporate-accounts` | — | — | — | 0/3 | — | право `payments.reconcile` |
| Admin Seller | `PUT /api/admin/corporate-seller` | [Вызов](../apps/lucy-admin/web/src/corporate.tsx) | — | — | 1/3 | — | право `manage_users` |
| Admin Invoice Html | `GET /api/admin/corporate/invoices/{invoice_id}.html` | — | — | — | 0/3 | [Тест](../tests/test_corporate.py) | право `read` |
| Admin Invoice Cancel | `POST /api/admin/corporate/invoices/{invoice_id}/cancel` | [Вызов](../apps/lucy-admin/web/src/corporate.tsx) | — | — | 1/3 | — | право `payments.reconcile` |
| Admin Invoice Paid | `POST /api/admin/corporate/invoices/{invoice_id}/paid` | [Вызов](../apps/lucy-admin/web/src/corporate.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_corporate.py) | право `payments.reconcile` |
| Admin Update | `PUT /api/admin/corporate/{company_id}` | — | — | — | 0/3 | — | право `manage_users` |
| Admin Invoice | `POST /api/admin/corporate/{company_id}/invoices` | [Вызов](../apps/lucy-admin/web/src/corporate.tsx) | — | — | 1/3 | [Тест](../tests/test_corporate.py) | право `payments.reconcile` |
| Bulk Apply | `POST /api/admin/customer-operations/bulk/apply` | — | — | — | 0/3 | — | право `users.bulk` |
| Bulk Preview | `POST /api/admin/customer-operations/bulk/preview` | — | — | — | 0/3 | [Тест](../tests/test_admin_customer_operations.py) | право `users.bulk` |
| History Jobs | `GET /api/admin/customer-operations/history` | [Вызов](../apps/lucy-admin/web/src/history-import.tsx) | — | — | 1/3 | — | право `users.import` |
| Inspect | `POST /api/admin/customer-operations/history/inspect` | — | — | — | 0/3 | — | право `users.import` |
| Preview | `POST /api/admin/customer-operations/history/preview` | — | — | — | 0/3 | — | право `users.import` |
| Apply | `POST /api/admin/customer-operations/history/{job_id}/apply` | [Вызов](../apps/lucy-admin/web/src/history-import.tsx) | — | — | 1/3 | — | право `users.import` |
| Cancel | `POST /api/admin/customer-operations/history/{job_id}/cancel` | [Вызов](../apps/lucy-admin/web/src/history-import.tsx) | — | — | 1/3 | — | право `users.import` |
| Rollback | `POST /api/admin/customer-operations/history/{job_id}/rollback` | [Вызов](../apps/lucy-admin/web/src/history-import.tsx) | — | — | 1/3 | — | право `users.import` |
| Import History | `GET /api/admin/customer-operations/import/history` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_customer_operations.py) | право `users.import` |
| Inspect | `POST /api/admin/customer-operations/import/inspect` | — | — | — | 0/3 | — | право `users.import` |
| Import Preview | `POST /api/admin/customer-operations/import/preview` | — | — | — | 0/3 | — | право `users.import` |
| Import Apply | `POST /api/admin/customer-operations/import/{job_id}/apply` | — | — | — | 0/3 | — | право `users.import` |
| Cancel Import | `POST /api/admin/customer-operations/import/{job_id}/cancel` | — | — | — | 0/3 | — | право `users.import` |
| Customer 360 | `GET /api/admin/customers/{user_id}/360` | [Вызов](../apps/lucy-admin/web/src/customer-desk.tsx) | — | — | 1/3 | — | право `users.read` |
| Get Daily | `GET /api/admin/daily-billing` | — | — | — | 0/3 | — | право `read` |
| Put Daily | `PUT /api/admin/daily-billing` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `manage_plans` |
| Deployment List | `GET /api/admin/deployments` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `ops.releases` |
| Deployment Create | `POST /api/admin/deployments` | — | — | — | 0/3 | — | право `ops.releases` |
| Deployment Promote | `POST /api/admin/deployments/{deployment_id}/promote` | — | — | — | 0/3 | — | право `ops.releases` |
| Deployment Rollback | `POST /api/admin/deployments/{deployment_id}/rollback` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `ops.releases` |
| Get Digest | `GET /api/admin/digest` | [Вызов](../apps/lucy-admin/web/src/insightsV52.tsx) | — | — | 1/3 | — | право `analytics.read` |
| Put Digest | `PUT /api/admin/digest` | [Вызов](../apps/lucy-admin/web/src/insightsV52.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_feedback_digest_cohorts.py) | право `analytics.read` |
| Send Digest | `POST /api/admin/digest/send` | [Вызов](../apps/lucy-admin/web/src/insightsV52.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `analytics.read` |
| Admin Filter | `GET /api/admin/dns-filter` | [Вызов](../apps/lucy-admin/web/src/networkV54.tsx) | — | — | 1/3 | — | право `read` |
| Admin Filter Config | `PUT /api/admin/dns-filter` | [Вызов](../apps/lucy-admin/web/src/networkV54.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_filter_geo_ripe.py) | право `manage_plans` |
| Get Dunning | `GET /api/admin/dunning` | [Вызов](../apps/lucy-admin/web/src/freezeDunning.tsx) | — | — | 1/3 | [Тест](../tests/test_freeze_dunning.py) | право `read` |
| Put Dunning | `PUT /api/admin/dunning` | [Вызов](../apps/lucy-admin/web/src/freezeDunning.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_freeze_dunning.py) | право `manage_plans` |
| Accept Attestation | `POST /api/admin/e2e-v2/admission/attestation` | [Вызов](../apps/lucy-admin/web/src/payment-admission.tsx) | — | — | 1/3 | [Тест](../tests/test_e2e_v2.py) | право `staging_e2e.manage` |
| Save Admission Config | `PUT /api/admin/e2e-v2/admission/config` | [Вызов](../apps/lucy-admin/web/src/payment-admission.tsx) | — | — | 1/3 | [Тест](../tests/test_e2e_v2.py) | право `staging_e2e.manage` |
| Issue Nonce | `POST /api/admin/e2e-v2/admission/nonce` | [Вызов](../apps/lucy-admin/web/src/payment-admission.tsx) | — | — | 1/3 | [Тест](../tests/test_e2e_v2.py) | право `staging_e2e.manage` |
| Overview | `GET /api/admin/e2e-v2/overview` | [Вызов](../apps/lucy-admin/web/src/payment-admission.tsx) | — | — | 1/3 | — | право `staging_e2e.manage` |
| Start Run | `POST /api/admin/e2e-v2/runs` | [Вызов](../apps/lucy-admin/web/src/payment-admission.tsx) | — | — | 1/3 | [Тест](../tests/test_e2e_v2.py) | право `staging_e2e.manage` |
| Cancel Run | `POST /api/admin/e2e-v2/runs/{run_id}/cancel` | [Вызов](../apps/lucy-admin/web/src/payment-admission.tsx) | — | — | 1/3 | [Тест](../tests/test_e2e_v2.py) | право `staging_e2e.manage` |
| Get Ecosystem | `GET /api/admin/ecosystem-updates` | [Вызов](../apps/lucy-admin/web/src/ecosystem-updates.tsx) | — | — | 1/3 | — | право `ops.releases` |
| Get Templates | `GET /api/admin/email-templates` | — | — | — | 0/3 | — | право `manage_content` |
| Reset Template | `DELETE /api/admin/email-templates/{purpose}` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | — | право `manage_content` |
| Put Template | `PUT /api/admin/email-templates/{purpose}` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | — | право `manage_content` |
| Enterprise Campaigns | `GET /api/admin/enterprise/campaigns` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_pagination.py) | право `marketing.read` |
| Enterprise Campaign Create | `POST /api/admin/enterprise/campaigns` | [Вызов](../apps/lucy-admin/web/src/automation.tsx) | — | — | 1/3 | — | право `manage_marketing` |
| Enterprise Campaign Update | `PUT /api/admin/enterprise/campaigns/{campaign_id}` | [Вызов](../apps/lucy-admin/web/src/automation.tsx) | — | — | 1/3 | — | право `manage_marketing` |
| Enterprise Monitoring | `GET /api/admin/enterprise/monitoring` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Enterprise Monitoring Create | `POST /api/admin/enterprise/monitoring` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Enterprise Monitoring Delete | `DELETE /api/admin/enterprise/monitoring/{check_id}` | — | — | — | 0/3 | — | право `ops.diagnostics` |
| Enterprise Rules | `GET /api/admin/enterprise/rules` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Enterprise Rule Create | `POST /api/admin/enterprise/rules` | [Вызов](../apps/lucy-admin/web/src/automation.tsx) | — | — | 1/3 | — | право `feature_flags.manage` |
| Enterprise Rule Update | `PUT /api/admin/enterprise/rules/{rule_id}` | — | — | — | 0/3 | — | право `feature_flags.manage` |
| Enterprise Summary | `GET /api/admin/enterprise/summary` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| List Errors | `GET /api/admin/errors` | — | — | — | 0/3 | — | право `ops.diagnostics` |
| Resolve All | `POST /api/admin/errors/resolve-all` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `ops.diagnostics` |
| Resolve Error | `POST /api/admin/errors/{error_id}/resolve` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_security.py) | право `ops.diagnostics` |
| Admin Family | `GET /api/admin/family` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Admin Feedback | `GET /api/admin/feedback` | [Вызов](../apps/lucy-admin/web/src/insightsV52.tsx) | — | — | 1/3 | — | право `support.read` |
| Admin Feedback Config | `PUT /api/admin/feedback` | [Вызов](../apps/lucy-admin/web/src/insightsV52.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_feedback_digest_cohorts.py) | право `support.write` |
| Admin Field | `POST /api/admin/fields` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Field Delete | `DELETE /api/admin/fields/{field_id}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Field Update | `PUT /api/admin/fields/{field_id}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Financial Ledger | `GET /api/admin/financial-ledger` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `payments.read` |
| Get Cfg | `GET /api/admin/first-connect` | — | — | — | 0/3 | — | право `manage_plans` |
| Put Cfg | `PUT /api/admin/first-connect` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | — | право `manage_plans` |
| Admin Fiscal | `GET /api/admin/fiscal` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `payments.read` |
| Admin Fiscal Save | `PUT /api/admin/fiscal` | [Вызов](../apps/lucy-admin/web/src/fiscal.tsx) | — | — | 1/3 | [Тест](../tests/test_fiscal.py) | право `payments.write` |
| Admin Fiscal Retry | `POST /api/admin/fiscal/receipts/{receipt_id}/retry` | [Вызов](../apps/lucy-admin/web/src/fiscal.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_finance.py) | право `payments.write` |
| Admin Fiscal Test | `POST /api/admin/fiscal/test` | [Вызов](../apps/lucy-admin/web/src/fiscal.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_finance.py) | право `payments.write` |
| Admin Fraud | `GET /api/admin/fraud` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `security.manage` |
| Reviews | `GET /api/admin/fraud/payment-reviews` | [Вызов](../apps/lucy-admin/web/src/paymentFraud.tsx) | — | — | 1/3 | — | право `read` |
| Get Rules | `GET /api/admin/fraud/payment-rules` | [Вызов](../apps/lucy-admin/web/src/paymentFraud.tsx) | — | — | 1/3 | — | право `read` |
| Put Rules | `PUT /api/admin/fraud/payment-rules` | [Вызов](../apps/lucy-admin/web/src/paymentFraud.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_admin_coverage_security.py) | право `security.manage` |
| Fraud Scan | `POST /api/admin/fraud/scan` | [Вызов](../apps/lucy-admin/web/src/fraud.tsx) | — | — | 1/3 | — | право `security.manage` |
| Fraud Decision | `POST /api/admin/fraud/{signal_id}` | [Вызов](../apps/lucy-admin/web/src/fraud.tsx) | — | — | 1/3 | — | право `security.manage` |
| Admin Freeze | `GET /api/admin/freeze` | [Вызов](../apps/lucy-admin/web/src/freezeDunning.tsx) | — | — | 1/3 | [Тест](../tests/test_freeze_dunning.py) | право `read` |
| Admin Freeze Config | `PUT /api/admin/freeze` | [Вызов](../apps/lucy-admin/web/src/freezeDunning.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_freeze_dunning.py) | право `manage_plans` |
| Admin Thaw | `POST /api/admin/freeze/{subscription_id}/thaw` | [Вызов](../apps/lucy-admin/web/src/freezeDunning.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_freeze_dunning.py) | право `users.write` |
| Gateways Table | `GET /api/admin/gateways` | [Вызов](../apps/lucy-admin/web/src/gatewayHealth.tsx) | — | — | 1/3 | — | право `payments.read` |
| Auto Priority Now | `POST /api/admin/gateways/auto-priority` | [Вызов](../apps/lucy-admin/web/src/gatewayHealth.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_payments.py) | право `ops.providers` |
| Put Config | `PUT /api/admin/gateways/config` | [Вызов](../apps/lucy-admin/web/src/gatewayHealth.tsx) | — | — | 1/3 | — | право `ops.providers` |
| Notifications | `GET /api/admin/gateways/notifications` | [Вызов](../apps/lucy-admin/web/src/gatewayHealth.tsx) | — | — | 1/3 | — | право `payments.read` |
| Probe Now | `POST /api/admin/gateways/probe` | [Вызов](../apps/lucy-admin/web/src/gatewayHealth.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_admin_coverage_payments.py) | право `ops.providers` |
| Get Geoip | `GET /api/admin/geoip` | [Вызов](../apps/lucy-admin/web/src/networkV54.tsx) | — | — | 1/3 | [Тест](../tests/test_filter_geo_ripe.py) | право `analytics.read` |
| Put Geoip | `PUT /api/admin/geoip` | [Вызов](../apps/lucy-admin/web/src/networkV54.tsx) | — | — | 1/3 | [Тест](../tests/test_filter_geo_ripe.py) | право `settings.runtime.write` |
| Update Geoip | `POST /api/admin/geoip/update` | [Вызов](../apps/lucy-admin/web/src/networkV54.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `settings.runtime.write` |
| List Batches | `GET /api/admin/gift-batches` | — | — | — | 0/3 | — | право `marketing.read` |
| Create Batch | `POST /api/admin/gift-batches` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | — | право `manage_marketing` |
| Disable Batch | `DELETE /api/admin/gift-batches/{tag}` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | — | право `manage_marketing` |
| Export Batch | `GET /api/admin/gift-batches/{tag}.csv` | — | — | — | 0/3 | [Тест](../tests/test_csv_exports.py) | право `marketing.read` |
| Admin Gifts | `GET /api/admin/gifts` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `marketing.read` |
| Admin Gift Create | `POST /api/admin/gifts` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_marketing` |
| Admin Github Update | `GET /api/admin/github-update` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `ops.releases` |
| Admin List | `GET /api/admin/giveaways` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `marketing.read` |
| Create | `POST /api/admin/giveaways` | — | — | — | 0/3 | — | право `manage_marketing` |
| Delete Draft | `DELETE /api/admin/giveaways/{giveaway_id}` | — | — | — | 0/3 | [Тест](../tests/test_giveaways.py) | право `manage_marketing` |
| Close | `POST /api/admin/giveaways/{giveaway_id}/close` | — | — | — | 0/3 | [Тест](../tests/test_giveaways.py) | право `manage_marketing` |
| Draw | `POST /api/admin/giveaways/{giveaway_id}/draw` | — | — | — | 0/3 | [Тест](../tests/test_giveaways.py) | право `manage_marketing` |
| Entries | `GET /api/admin/giveaways/{giveaway_id}/entries` | [Вызов](../apps/lucy-admin/web/src/giveaways.tsx) | — | — | 1/3 | — | право `manage_marketing` |
| Publish | `POST /api/admin/giveaways/{giveaway_id}/publish` | — | — | — | 0/3 | [Тест](../tests/test_giveaways.py) | право `manage_marketing` |
| Get Grace | `GET /api/admin/grace` | — | — | — | 0/3 | — | право `read` |
| Put Grace | `PUT /api/admin/grace` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `manage_plans` |
| Restore | `POST /api/admin/grace/{subscription_id}/restore-squads` | — | — | — | 0/3 | — | право `users.write` |
| Get Guest | `GET /api/admin/guest-checkout` | — | — | — | 0/3 | — | право `read` |
| Put Guest | `PUT /api/admin/guest-checkout` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `settings.runtime.write` |
| Health Summary | `GET /api/admin/health/summary` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Admin Image | `POST /api/admin/images` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Image Delete | `DELETE /api/admin/images/{image_id}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Incident Mode Status | `GET /api/admin/incident-mode` | — | — | — | 0/3 | — | право `read` |
| Incident Mode | `POST /api/admin/incident-mode` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_admins` |
| Admin List | `GET /api/admin/info-pages` | [Вызов](../apps/lucy-admin/web/src/documents.tsx) | — | — | 1/3 | [Тест](../tests/test_info_pages.py) | право `read` |
| Admin Save | `PUT /api/admin/info-pages/{kind}` | [Вызов](../apps/lucy-admin/web/src/documents.tsx) | — | — | 1/3 | [Тест](../tests/test_info_pages.py) | право `legal.write` |
| Anti Censorship | `GET /api/admin/install/anti-censorship` | [Вызов](../apps/lucy-admin/web/src/install-hub.tsx) | — | — | 1/3 | — | право `read` |
| Get Catalogue | `GET /api/admin/install/catalogue` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Mtproto Links | `GET /api/admin/install/mtproto` | [Вызов](../apps/lucy-admin/web/src/install-hub.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Psiphon Servers | `GET /api/admin/install/psiphon` | [Вызов](../apps/lucy-admin/web/src/install-hub.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Snapshots | `GET /api/admin/install/snapshots` | [Вызов](../apps/lucy-admin/web/src/install-hub.tsx) | — | — | 1/3 | — | право `backups.read` |
| Get Schedule | `GET /api/admin/install/snapshots-schedule` | [Вызов](../apps/lucy-admin/web/src/install-hub.tsx) | — | — | 1/3 | — | право `backups.read` |
| Put Schedule | `PUT /api/admin/install/snapshots-schedule` | [Вызов](../apps/lucy-admin/web/src/install-hub.tsx) | — | — | 1/3 | — | право `backups.write` |
| Download Snapshot | `GET /api/admin/install/snapshots/{name}` | — | — | — | 0/3 | — | право `backups.write` |
| Integrity | `GET /api/admin/integrity` | [Вызов](../apps/lucy-admin/web/src/ops.tsx) | — | — | 1/3 | [Тест](../tests/test_integrity_report.py) | право `ops.diagnostics` |
| Admin Jobs | `GET /api/admin/jobs` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Retry Job | `POST /api/admin/jobs/{job_id}/retry` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_security.py) | право `payments.retry` |
| Get Legal | `GET /api/admin/legal` | [Вызов](../apps/lucy-admin/web/src/legalDocs.tsx) | — | — | 1/3 | [Тест](../tests/test_legal_docs.py) | право `read` |
| Put Legal | `PUT /api/admin/legal` | [Вызов](../apps/lucy-admin/web/src/legalDocs.tsx) | — | — | 1/3 | [Тест](../tests/test_legal_docs.py) | право `legal.write` |
| Apply Legal | `POST /api/admin/legal/apply` | [Вызов](../apps/lucy-admin/web/src/legalDocs.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_legal_docs.py) | право `legal.write` |
| Request Logs | `POST /api/admin/logs/request` | [Вызов](../apps/lucy-admin/web/src/containerLogs.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Get Logs | `GET /api/admin/logs/{service}` | [Вызов](../apps/lucy-admin/web/src/containerLogs.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Admin Loyalty | `GET /api/admin/loyalty` | [Вызов](../apps/lucy-admin/web/src/loyalty.tsx) | — | — | 1/3 | [Тест](../tests/test_loyalty.py) | право `read` |
| Admin Loyalty Config | `PUT /api/admin/loyalty` | [Вызов](../apps/lucy-admin/web/src/loyalty.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_loyalty.py) | право `manage_plans` |
| Lucy State | `GET /api/admin/lucy-plans` | [Вызов](../apps/lucy-admin/web/src/lucy-plans.tsx) | — | — | 1/3 | — | право `read` |
| Lucy Apply | `POST /api/admin/lucy-plans` | [Вызов](../apps/lucy-admin/web/src/lucy-plans.tsx) | — | — | 1/3 | [Тест](../tests/test_cabinet_stage8.py) | право `manage_plans` |
| Lucy Trial Off | `DELETE /api/admin/lucy-plans/trial` | [Вызов](../apps/lucy-admin/web/src/lucy-plans.tsx) | — | — | 1/3 | [Тест](../tests/test_cabinet_stage8.py) | право `manage_plans` |
| Admin Dmarc Erase | `POST /api/admin/mail/dmarc/erase` | [Вызов](../apps/lucy-admin/web/src/mail-domain.tsx) | — | — | 1/3 | [Тест](../tests/test_mail_domain.py) | право `security.manage` |
| Admin Dmarc Report | `GET /api/admin/mail/dmarc/reports/{report_id}` | [Вызов](../apps/lucy-admin/web/src/mail-domain.tsx) | — | — | 1/3 | [Тест](../tests/test_mail_domain.py) | право `ops.diagnostics` |
| Admin Dmarc Sync | `POST /api/admin/mail/dmarc/sync` | [Вызов](../apps/lucy-admin/web/src/mail-domain.tsx) | — | — | 1/3 | [Тест](../tests/test_mail_domain.py) | право `ops.diagnostics` |
| Admin Dmarc Upload | `POST /api/admin/mail/dmarc/upload` | [Вызов](../apps/lucy-admin/web/src/mail-domain.tsx) | — | — | 1/3 | [Тест](../tests/test_mail_domain.py) | право `ops.diagnostics` |
| Admin Mail Domain | `GET /api/admin/mail/domain` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_mail_domain.py) | право `ops.diagnostics` |
| Admin Mail Check | `POST /api/admin/mail/domain/check` | [Вызов](../apps/lucy-admin/web/src/mail-domain.tsx) | — | — | 1/3 | [Тест](../tests/test_mail_domain.py) | право `ops.diagnostics` |
| Admin Marketing | `GET /api/admin/marketing` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | право `read` |
| List Resellers | `GET /api/admin/marketplace/resellers` | [Вызов](../apps/lucy-admin/web/src/partners.tsx) | — | — | 1/3 | — | право `referrals.read` |
| Create Reseller | `POST /api/admin/marketplace/resellers` | — | — | — | 0/3 | — | право `referrals.reconcile` |
| Update Reseller | `PATCH /api/admin/marketplace/resellers/{reseller_id}` | — | — | — | 0/3 | — | право `referrals.reconcile` |
| Deposit | `POST /api/admin/marketplace/resellers/{reseller_id}/deposit` | — | — | — | 0/3 | — | право `referrals.reconcile` |
| Rotate Reseller Key | `POST /api/admin/marketplace/resellers/{reseller_id}/rotate-key` | — | — | — | 0/3 | — | право `referrals.reconcile` |
| Withdrawals | `GET /api/admin/marketplace/withdrawals` | [Вызов](../apps/lucy-admin/web/src/partners.tsx) | — | — | 1/3 | — | право `referrals.withdrawals.read` |
| Decide | `POST /api/admin/marketplace/withdrawals/{withdrawal_id}/decision` | — | — | — | 0/3 | [Тест](../tests/test_partners.py) | право `referrals.withdrawals.approve` |
| State | `GET /api/admin/masque` | [Вызов](../apps/lucy-admin/web/src/masque.tsx) | — | — | 1/3 | — | право `read` |
| Panel | `GET /api/admin/masque/panel` | [Вызов](../apps/lucy-admin/web/src/masque-panel.tsx) | — | — | 1/3 | — | право `read` |
| Install | `POST /api/admin/masque/panel/nodes/{server_id}/install` | [Вызов](../apps/lucy-admin/web/src/masque-panel.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Probe | `POST /api/admin/masque/panel/nodes/{server_id}/probe` | [Вызов](../apps/lucy-admin/web/src/masque-panel.tsx) | — | — | 1/3 | [Тест](../tests/test_masque_panel.py) | право `read` |
| Remove | `POST /api/admin/masque/panel/nodes/{server_id}/remove` | [Вызов](../apps/lucy-admin/web/src/masque-panel.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Status | `POST /api/admin/masque/panel/nodes/{server_id}/status` | [Вызов](../apps/lucy-admin/web/src/masque-panel.tsx) | — | — | 1/3 | — | право `read` |
| Save Settings | `PUT /api/admin/masque/panel/settings` | [Вызов](../apps/lucy-admin/web/src/masque-panel.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Sync | `POST /api/admin/masque/panel/sync` | [Вызов](../apps/lucy-admin/web/src/masque-panel.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Users | `GET /api/admin/masque/panel/users` | [Вызов](../apps/lucy-admin/web/src/masque-panel.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Reissue | `POST /api/admin/masque/panel/users/{subscription}/reissue` | [Вызов](../apps/lucy-admin/web/src/masque-panel.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Admin Menu | `POST /api/admin/menu` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Menu Delete | `DELETE /api/admin/menu/{item_id}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Menu Update | `PUT /api/admin/menu/{item_id}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Miniapp Background Delete | `DELETE /api/admin/miniapp/background` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Miniapp Background | `POST /api/admin/miniapp/background` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Miniapp Config | `PUT /api/admin/miniapp/config` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Miniapp Image Delete | `DELETE /api/admin/miniapp/image` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Miniapp Image | `POST /api/admin/miniapp/image` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Save Mini Tree | `PUT /api/admin/miniapp/menu` | [Вызов](../apps/lucy-admin/web/src/menu-tree.tsx) | — | — | 1/3 | [Тест](../tests/test_menu_hierarchy.py) | право `manage_content` |
| Admin Mobile Layout Reset | `DELETE /api/admin/mobile-layout` | [Вызов](../apps/lucy-admin/web/src/mobileLayout.tsx) | — | — | 1/3 | [Тест](../tests/test_mobile_layout.py) | право `manage_content` |
| Admin Mobile Layout | `GET /api/admin/mobile-layout` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_mobile_layout.py) | право `read` |
| Admin Mobile Layout Save | `PUT /api/admin/mobile-layout` | [Вызов](../apps/lucy-admin/web/src/mobileLayout.tsx) | — | — | 1/3 | [Тест](../tests/test_mobile_layout.py) | право `manage_content` |
| Get Mirrors | `GET /api/admin/mobile/mirrors` | [Вызов](../apps/lucy-admin/web/src/growthTools.tsx) | — | — | 1/3 | [Тест](../tests/test_mobile_mirrors.py) | право `settings.runtime.read` |
| Put Mirrors | `PUT /api/admin/mobile/mirrors` | [Вызов](../apps/lucy-admin/web/src/growthTools.tsx) | — | — | 1/3 | [Тест](../tests/test_mobile_mirrors.py) | право `settings.runtime.write` |
| Publish Now | `POST /api/admin/mobile/mirrors/publish` | [Вызов](../apps/lucy-admin/web/src/growthTools.tsx) | — | — | 1/3 | — | право `settings.runtime.write` |
| Admin Mobile Ops | `GET /api/admin/mobile/ops` | — | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 2/3 | — | право `read` |
| Mobile Panels | `GET /api/admin/mobile/panels` | — | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 2/3 | [Тест](../tests/test_payment_methods.py) | право `ops.diagnostics` |
| Get Moderation | `GET /api/admin/moderation` | — | — | — | 0/3 | — | право `users.read` |
| Put Moderation | `PUT /api/admin/moderation` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `users.write` |
| Bulk Ban | `POST /api/admin/moderation/ban` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | — | право `users.write` |
| Put Blacklist | `PUT /api/admin/moderation/blacklist` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | — | право `users.write` |
| Blocked Cleanup | `POST /api/admin/moderation/blocked-cleanup` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `users.write` |
| Start Scan | `POST /api/admin/moderation/blocked-scan` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `users.write` |
| Create Invite | `POST /api/admin/moderation/invites` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | — | право `users.write` |
| Disable Invite | `DELETE /api/admin/moderation/invites/{invite_id}` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | — | право `users.write` |
| Admin Monitoring | `GET /api/admin/monitoring` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Admin Network Intel | `GET /api/admin/network/intel` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_network_intel.py) | право `ops.diagnostics` |
| Admin Network Refresh | `POST /api/admin/network/intel/refresh` | [Вызов](../apps/lucy-admin/web/src/network-intel.tsx) | — | — | 1/3 | [Тест](../tests/test_network_intel.py) | право `ops.diagnostics` |
| Get Autoscale | `GET /api/admin/nodes/autoscale` | [Вызов](../apps/lucy-admin/web/src/nodeAutoscale.tsx) | — | — | 1/3 | [Тест](../tests/test_node_autoscale.py) | право `ops.diagnostics` |
| Put Autoscale | `PUT /api/admin/nodes/autoscale` | [Вызов](../apps/lucy-admin/web/src/nodeAutoscale.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_node_autoscale.py) | право `provision_nodes` |
| Get Forecast | `GET /api/admin/nodes/forecast` | [Вызов](../apps/lucy-admin/web/src/nodesV53.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Put Forecast | `PUT /api/admin/nodes/forecast` | [Вызов](../apps/lucy-admin/web/src/nodesV53.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_speed_forecast.py) | право `provision_nodes` |
| Nodes Health | `GET /api/admin/nodes/health` | [Вызов](../apps/lucy-admin/web/src/nodeMonitor.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | право `ops.diagnostics` |
| Nodes Health Config | `PUT /api/admin/nodes/health/config` | [Вызов](../apps/lucy-admin/web/src/nodeMonitor.tsx) | — | — | 1/3 | [Тест](../tests/test_node_monitor.py) | право `settings.runtime.write` |
| Update Nodes | `POST /api/admin/nodes/update` | [Вызов](../apps/lucy-admin/web/src/nodeMonitor.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Node Patch | `PATCH /api/admin/nodes/{node_uuid}` | [Вызов](../apps/lucy-admin/web/src/nodeMonitor.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Restart Node | `POST /api/admin/nodes/{node_uuid}/restart` | [Вызов](../apps/lucy-admin/web/src/nodeMonitor.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | право `provision_nodes` |
| Node Switch | `POST /api/admin/nodes/{node_uuid}/{action}` | [Вызов](../apps/lucy-admin/web/src/nodeMonitor.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Admin Notifications | `GET /api/admin/notifications` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Admin Notification Create | `POST /api/admin/notifications` | — | — | — | 0/3 | — | право `manage_content` |
| Admin Openapi | `GET /api/admin/openapi.json` | — | — | — | 0/3 | — | право `read` |
| Alerts Status | `GET /api/admin/ops/alerts` | [Вызов](../apps/lucy-admin/web/src/incidents.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | право `ops.diagnostics` |
| Alerts Test | `POST /api/admin/ops/alerts/test` | [Вызов](../apps/lucy-admin/web/src/ops.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | право `ops.diagnostics` |
| Readiness | `GET /api/admin/ops/readiness` | [Вызов](../apps/lucy-admin/web/src/ops.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | [Тест](../tests/test_ops_alerts.py) | право `ops.diagnostics` |
| Summary Preview | `GET /api/admin/ops/summary` | [Вызов](../apps/lucy-admin/web/src/ops.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Summary Send Now | `POST /api/admin/ops/summary/send` | [Вызов](../apps/lucy-admin/web/src/ops.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `ops.diagnostics` |
| Admin Withdrawal Approve | `POST /api/admin/ops/withdrawals/{withdrawal_id}/approve` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `referrals.withdrawals.approve` |
| Admin Withdrawal Paid | `POST /api/admin/ops/withdrawals/{withdrawal_id}/paid` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `referrals.withdrawals.pay` |
| Admin Overview | `GET /api/admin/overview` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | право `read` |
| Pages | `GET /api/admin/pages` | [Вызов](../apps/lucy-admin/web/src/content-publishing.tsx) | — | — | 1/3 | [Тест](../tests/test_content_publishing.py) | право `manage_content` |
| Create | `POST /api/admin/pages` | — | — | — | 0/3 | [Тест](../tests/test_content_publishing.py) | право `manage_content` |
| Get | `GET /api/admin/pages/{page_id}` | [Вызов](../apps/lucy-admin/web/src/content-publishing.tsx) | — | — | 1/3 | — | право `manage_content` |
| Save | `PUT /api/admin/pages/{page_id}` | — | — | — | 0/3 | — | право `manage_content` |
| Archive | `POST /api/admin/pages/{page_id}/archive` | — | — | — | 0/3 | — | право `manage_content` |
| Publish | `POST /api/admin/pages/{page_id}/publish` | — | — | — | 0/3 | [Тест](../tests/test_content_publishing.py) | право `manage_content` |
| Restore | `POST /api/admin/pages/{page_id}/restore` | — | — | — | 0/3 | — | право `manage_content` |
| Revisions | `GET /api/admin/pages/{page_id}/revisions` | [Вызов](../apps/lucy-admin/web/src/content-publishing.tsx) | — | — | 1/3 | [Тест](../tests/test_content_publishing.py) | право `manage_content` |
| Get Stats | `GET /api/admin/panel-api-stats` | — | — | — | 0/3 | — | право `ops.diagnostics` |
| Changes | `GET /api/admin/panel-changes` | — | — | — | 0/3 | — | право `users.read` |
| Changes Csv | `GET /api/admin/panel-changes.csv` | — | — | — | 0/3 | [Тест](../tests/test_csv_exports.py) | право `users.read` |
| Get Guard | `GET /api/admin/panel-guard` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Put Guard | `PUT /api/admin/panel-guard` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `settings.runtime.write` |
| Host Create | `POST /api/admin/panel/hosts` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `provision_nodes` |
| Host Delete | `DELETE /api/admin/panel/hosts/{host_uuid}` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `provision_nodes` |
| Host Update | `PATCH /api/admin/panel/hosts/{host_uuid}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `provision_nodes` |
| Set Host | `PUT /api/admin/panel/hosts/{host_uuid}` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `provision_nodes` |
| Panel Overview | `GET /api/admin/panel/overview` | — | — | — | 0/3 | — | право `ops.diagnostics` |
| Squad Create | `POST /api/admin/panel/squads` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `provision_nodes` |
| Squad Delete | `DELETE /api/admin/panel/squads/{squad_uuid}` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `provision_nodes` |
| Squad Update | `PATCH /api/admin/panel/squads/{squad_uuid}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `provision_nodes` |
| Squad Bulk | `POST /api/admin/panel/squads/{squad_uuid}/{action}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `provision_nodes` |
| Create Gift Card | `POST /api/admin/payment/gift-cards` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_payments.py) | право `payments.reconcile` |
| Admin Payments | `GET /api/admin/payments` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | право `read` |
| Payment Analytics | `GET /api/admin/payments/analytics` | — | — | — | 0/3 | [Тест](../tests/test_pagination.py) | право `read` |
| Admin Chargebacks | `GET /api/admin/payments/chargebacks` | — | — | — | 0/3 | — | право `read` |
| Update Chargeback | `PATCH /api/admin/payments/chargebacks/{chargeback_id}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_payments.py) | право `payments.reconcile` |
| Payment Events | `GET /api/admin/payments/events` | [Вызов](../apps/lucy-admin/web/src/paymentJournal.tsx) | — | — | 1/3 | [Тест](../tests/test_payment_contract.py) | право `payments.read` |
| List Gift Cards | `GET /api/admin/payments/gift-cards` | — | — | — | 0/3 | — | право `read` |
| Get Routing | `GET /api/admin/payments/methods` | [Вызов](../apps/lucy-admin/web/src/paymentMethods.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Put Routing | `PUT /api/admin/payments/methods` | [Вызов](../apps/lucy-admin/web/src/paymentMethods.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_payment_methods.py) | право `settings.runtime.write` |
| Admin Payment Platform Capabilities | `GET /api/admin/payments/platform/capabilities` | — | — | — | 0/3 | — | право `read` |
| List Price Experiments | `GET /api/admin/payments/pricing/experiments` | — | — | — | 0/3 | — | право `read` |
| Upsert Price Experiment | `PUT /api/admin/payments/pricing/experiments/{key}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_payments.py) | право `payments.reconcile` |
| Production Payment Gate | `POST /api/admin/payments/production-gate` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `security.manage` |
| Providers Report | `GET /api/admin/payments/providers-report` | [Вызов](../apps/lucy-admin/web/src/paymentQueue.tsx) | — | — | 1/3 | — | право `payments.read` |
| Reconcile Payments | `POST /api/admin/payments/reconcile` | [Вызов](../apps/lucy-admin/web/src/dashboard.tsx) | — | — | 1/3 | — | право `payments.reconcile` |
| Admin Payment Detail | `GET /api/admin/payments/{payment_id}` | — | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 2/3 | — | право `read` |
| Request Refund | `POST /api/admin/payments/{payment_id}/refund-request` | — | — | — | 0/3 | — | право `payments.reconcile` |
| Retry Payment | `POST /api/admin/payments/{payment_id}/retry` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `payments.retry` |
| Payment Risk Recheck | `POST /api/admin/payments/{payment_id}/risk/recheck` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_payments.py) | право `payments.reconcile` |
| Admin Payouts | `GET /api/admin/payouts` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `referrals.withdrawals.read` |
| Create Offer | `POST /api/admin/personal-offers` | — | — | — | 0/3 | [Тест](../tests/test_personal_offers.py) | право `manage_marketing` |
| Remove | `DELETE /api/admin/pinned-message` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `manage_broadcasts` |
| Get Pinned | `GET /api/admin/pinned-message` | — | — | — | 0/3 | — | право `marketing.read` |
| Publish | `POST /api/admin/pinned-message` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | — | право `manage_broadcasts` |
| Admin List Plans | `GET /api/admin/plans` | [Вызов](../apps/lucy-admin/web/src/history-import.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | [Тест](../tests/test_behaviour_plans_privacy.py) | право `read` |
| Create Plan | `POST /api/admin/plans` | — | — | — | 0/3 | — | право `manage_plans` |
| Admin Delete Plan | `DELETE /api/admin/plans/{plan_id}` | [Вызов](../apps/lucy-admin/web/src/plans-editor.tsx) | — | — | 1/3 | — | право `manage_plans` |
| Admin Update Plan | `PUT /api/admin/plans/{plan_id}` | — | — | — | 0/3 | [Тест](../tests/test_audit_changes.py) | право `manage_plans` |
| Admin Set Plan Enabled | `POST /api/admin/plans/{plan_id}/enabled` | [Вызов](../apps/lucy-admin/web/src/plans-editor.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | право `manage_plans` |
| Create Agent | `POST /api/admin/platform/agents` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `manage_users` |
| Create Api Key | `POST /api/admin/platform/api-keys` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `security.manage` |
| Disable Api Key | `DELETE /api/admin/platform/api-keys/{key_id}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `security.manage` |
| Add Blacklist | `POST /api/admin/platform/blacklist` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `manage_users` |
| Create Dkim | `POST /api/admin/platform/dkim` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `security.manage` |
| Save Mail | `PUT /api/admin/platform/mail` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `security.manage` |
| Test Mail | `POST /api/admin/platform/mail/test` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `security.manage` |
| Toggle Plugin | `POST /api/admin/platform/plugins/{key}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `manage_users` |
| Save Policy | `PUT /api/admin/platform/policy` | — | — | — | 0/3 | — | право `manage_users` |
| Platform Summary | `GET /api/admin/platform/summary` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | право `read` |
| Admin Torrents | `GET /api/admin/platform/torrents` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_torrent_detection.py) | право `ops.diagnostics` |
| Admin Torrents Notify | `POST /api/admin/platform/torrents/notify` | [Вызов](../apps/lucy-admin/web/src/torrents.tsx) | — | — | 1/3 | [Тест](../tests/test_torrent_detection.py) | право `security.manage` |
| Admin Torrents Threshold | `POST /api/admin/platform/torrents/threshold` | [Вызов](../apps/lucy-admin/web/src/torrents.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `security.manage` |
| Review Violation | `POST /api/admin/platform/violations/{violation_id}/review` | — | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 2/3 | [Тест](../tests/test_abuse_suspension.py) | право `manage_users` |
| Create Webhook | `POST /api/admin/platform/webhooks` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `security.manage` |
| Admin Plugins | `GET /api/admin/plugins` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_plugins.py) | право `ops.diagnostics` |
| Catalog | `GET /api/admin/plugins/catalog` | [Вызов](../apps/lucy-admin/web/src/plugins.tsx) | — | — | 1/3 | [Тест](../tests/test_growth.py) | право `ops.diagnostics` |
| Catalog Install | `POST /api/admin/plugins/catalog/install` | [Вызов](../apps/lucy-admin/web/src/plugins.tsx) | — | — | 1/3 | [Тест](../tests/test_growth.py) | право `security.manage` |
| Catalog Settings | `GET /api/admin/plugins/catalogs` | [Вызов](../apps/lucy-admin/web/src/plugins.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Save Catalogs | `PUT /api/admin/plugins/catalogs` | [Вызов](../apps/lucy-admin/web/src/plugins.tsx) | — | — | 1/3 | [Тест](../tests/test_growth.py) | право `security.manage` |
| Add Publisher | `POST /api/admin/plugins/publishers` | — | — | — | 0/3 | — | право `security.manage` |
| Revoke Publisher | `POST /api/admin/plugins/publishers/{publisher_id}/revoke` | — | — | — | 0/3 | [Тест](../tests/test_plugins.py) | право `security.manage` |
| Upload | `POST /api/admin/plugins/upload` | [Вызов](../apps/lucy-admin/web/src/plugins.tsx) | — | — | 1/3 | [Тест](../tests/test_plugins.py) | право `security.manage` |
| Uninstall | `DELETE /api/admin/plugins/{plugin_id}` | — | — | — | 0/3 | [Тест](../tests/test_plugins.py) | право `security.manage` |
| Disable | `POST /api/admin/plugins/{plugin_id}/disable` | — | — | — | 0/3 | [Тест](../tests/test_plugins.py) | право `security.manage` |
| Enable | `POST /api/admin/plugins/{plugin_id}/enable` | — | — | — | 0/3 | [Тест](../tests/test_plugins.py) | право `security.manage` |
| Rollback | `POST /api/admin/plugins/{plugin_id}/rollback` | — | — | — | 0/3 | [Тест](../tests/test_plugins.py) | право `security.manage` |
| Rotate | `POST /api/admin/plugins/{plugin_id}/rotate` | — | — | — | 0/3 | [Тест](../tests/test_plugins.py) | право `security.manage` |
| Save Settings | `POST /api/admin/plugins/{plugin_id}/settings` | — | — | — | 0/3 | [Тест](../tests/test_plugins.py) | право `security.manage` |
| Pnl | `GET /api/admin/pnl` | — | — | — | 0/3 | — | право `analytics.read` |
| List Costs | `GET /api/admin/pnl/costs` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_finance.py) | право `analytics.read` |
| Add Cost | `POST /api/admin/pnl/costs` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_finance.py) | право `payments.reconcile` |
| Delete Cost | `DELETE /api/admin/pnl/costs/{cost_id}` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_finance.py) | право `payments.reconcile` |
| Put Fees | `PUT /api/admin/pnl/fees` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_finance.py) | право `payments.reconcile` |
| Get Regions | `GET /api/admin/pricing/regions` | [Вызов](../apps/lucy-admin/web/src/statusPricing.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_marketing.py) | право `read` |
| Put Regions | `PUT /api/admin/pricing/regions` | [Вызов](../apps/lucy-admin/web/src/statusPricing.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_marketing.py) | право `manage_plans` |
| Preview | `GET /api/admin/pricing/regions/preview` | [Вызов](../apps/lucy-admin/web/src/statusPricing.tsx) | — | — | 1/3 | — | право `read` |
| Audiences | `GET /api/admin/promo-audiences` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_marketing` |
| Set Audience | `PUT /api/admin/promo-audiences/{promo_id}` | — | — | — | 0/3 | [Тест](../tests/test_personal_offers.py) | право `manage_marketing` |
| Create Promo Code | `POST /api/admin/promo-codes` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_marketing.py) | право `manage_marketing` |
| Export Promo Codes | `GET /api/admin/promo-codes/export.csv` | — | — | — | 0/3 | [Тест](../tests/test_csv_exports.py) | право `marketing.read` |
| Generate Promo Codes | `POST /api/admin/promo-codes/generate` | [Вызов](../apps/lucy-admin/web/src/growthTools.tsx) | — | — | 1/3 | [Тест](../tests/test_behaviour_promo_consume.py) | право `manage_marketing` |
| Delete Promo Code | `DELETE /api/admin/promo-codes/{item_id}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_marketing.py) | право `manage_marketing` |
| Update Promo Code | `PUT /api/admin/promo-codes/{item_id}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_marketing.py) | право `manage_marketing` |
| Groups | `GET /api/admin/promo-groups` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_personal_offers.py) | право `manage_marketing` |
| Create Group | `POST /api/admin/promo-groups` | — | — | — | 0/3 | [Тест](../tests/test_personal_offers.py) | право `manage_marketing` |
| Update Group | `PUT /api/admin/promo-groups/{group_id}` | — | — | — | 0/3 | [Тест](../tests/test_personal_offers.py) | право `manage_marketing` |
| Create Promotion | `POST /api/admin/promotions` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_marketing.py) | право `manage_marketing` |
| Delete Promotion | `DELETE /api/admin/promotions/{item_id}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_marketing.py) | право `manage_marketing` |
| Update Promotion | `PUT /api/admin/promotions/{item_id}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_marketing.py) | право `manage_marketing` |
| Provision Node | `POST /api/admin/provision-node` | — | — | — | 0/3 | — | право `provision_nodes` |
| List Campaigns | `GET /api/admin/push-campaigns` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `marketing.read` |
| Create Campaign | `POST /api/admin/push-campaigns` | [Вызов](../apps/lucy-admin/web/src/appGrowth.tsx) | — | — | 1/3 | — | право `manage_broadcasts` |
| Preview Campaign | `POST /api/admin/push-campaigns/preview` | [Вызов](../apps/lucy-admin/web/src/appGrowth.tsx) | — | — | 1/3 | — | право `marketing.read` |
| Cancel | `POST /api/admin/push-campaigns/{campaign_id}/cancel` | [Вызов](../apps/lucy-admin/web/src/appGrowth.tsx) | — | — | 1/3 | — | право `manage_broadcasts` |
| Results | `GET /api/admin/push-campaigns/{campaign_id}/results` | — | — | — | 0/3 | — | право `marketing.read` |
| Admin Push Style Reset | `DELETE /api/admin/push-style` | [Вызов](../apps/lucy-admin/web/src/pushStyle.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Push Style | `GET /api/admin/push-style` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `marketing.read` |
| Admin Push Style Save | `PUT /api/admin/push-style` | [Вызов](../apps/lucy-admin/web/src/pushStyle.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Push Status | `GET /api/admin/push/status` | [Вызов](../apps/lucy-admin/web/src/push-status.tsx) | — | — | 1/3 | [Тест](../tests/test_push.py) | право `ops.diagnostics` |
| Admin Recovery | `GET /api/admin/recovery` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Recovery Operations | `GET /api/admin/recovery/operations` | — | — | — | 0/3 | — | право `read` |
| Retry Operation | `POST /api/admin/recovery/operations/{operation_id}/retry` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_ops.py) | право `payments.retry` |
| List Contests | `GET /api/admin/referral-contests` | — | — | — | 0/3 | — | право `referrals.read` |
| Create Contest | `POST /api/admin/referral-contests` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_finance.py) | право `referrals.reconcile` |
| Cancel Contest | `DELETE /api/admin/referral-contests/{contest_id}` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_finance.py) | право `referrals.reconcile` |
| Get Bonus | `GET /api/admin/referrals/bonus` | [Вызов](../apps/lucy-admin/web/src/growthTools.tsx) | — | — | 1/3 | [Тест](../tests/test_referral_bonus_days.py) | право `referrals.read` |
| Set Bonus | `PUT /api/admin/referrals/bonus` | [Вызов](../apps/lucy-admin/web/src/growthTools.tsx) | — | — | 1/3 | [Тест](../tests/test_referral_bonus_days.py) | право `referrals.reconcile` |
| Get Program | `GET /api/admin/referrals/program` | [Вызов](../apps/lucy-admin/web/src/referral-program.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_security.py) | право `referrals.reconcile` |
| Set Program | `PUT /api/admin/referrals/program` | [Вызов](../apps/lucy-admin/web/src/referral-program.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_security.py) | право `referrals.reconcile` |
| Reconcile Referrals | `POST /api/admin/referrals/reconcile` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `referrals.reconcile` |
| Admin Withdrawals | `GET /api/admin/referrals/withdrawals` | — | — | — | 0/3 | — | право `referrals.withdrawals.read` |
| Approve Withdrawal | `POST /api/admin/referrals/withdrawals/{withdrawal_id}/approve` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_finance.py) | право `referrals.withdrawals.approve` |
| Paid Withdrawal | `POST /api/admin/referrals/withdrawals/{withdrawal_id}/paid` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_finance.py) | право `referrals.withdrawals.pay` |
| Reject Withdrawal | `POST /api/admin/referrals/withdrawals/{withdrawal_id}/reject` | — | — | — | 0/3 | — | право `referrals.withdrawals.approve` |
| Admin Refunds | `GET /api/admin/refunds` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Approve Refund | `POST /api/admin/refunds/{refund_id}/approve` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_payments.py) | право `payments.reconcile` |
| Refund Dry Run | `GET /api/admin/refunds/{refund_id}/dry-run` | — | — | — | 0/3 | — | право `payments.refund` |
| Execute Refund | `POST /api/admin/refunds/{refund_id}/execute` | — | — | — | 0/3 | — | право `payments.refund` |
| Mark Refunded | `POST /api/admin/refunds/{refund_id}/mark-refunded` | — | — | — | 0/3 | — | право `payments.refund` |
| Reconcile Refund | `POST /api/admin/refunds/{refund_id}/reconcile` | — | — | — | 0/3 | — | право `payments.reconcile` |
| Retry Refund Revoke | `POST /api/admin/refunds/{refund_id}/retry-revoke` | — | — | — | 0/3 | — | право `payments.refund` |
| Admin Releases | `GET /api/admin/releases` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Check Release | `POST /api/admin/releases/check` | — | — | — | 0/3 | — | право `read` |
| Get Auto Update | `GET /api/admin/remnawave/auto-update` | [Вызов](../apps/lucy-admin/web/src/rwAutoUpdate.tsx) | — | — | 1/3 | — | право `ops.releases` |
| Put Auto Update | `PUT /api/admin/remnawave/auto-update` | — | — | — | 0/3 | — | право `provision_nodes` |
| Check Releases | `POST /api/admin/remnawave/auto-update/check` | — | — | — | 0/3 | — | право `ops.releases` |
| Download Panel Copy | `GET /api/admin/remnawave/auto-update/panel-copies/{name}` | — | — | — | 0/3 | — | право `backups.write` |
| Run Now | `POST /api/admin/remnawave/auto-update/run` | — | — | — | 0/3 | — | право `provision_nodes` |
| Remnawave Health | `GET /api/admin/remnawave/health` | — | — | — | 0/3 | — | право `read` |
| Remnawave Internal Squads | `GET /api/admin/remnawave/internal-squads` | [Вызов](../apps/lucy-admin/web/src/plans-editor.tsx) | — | — | 1/3 | — | право `read` |
| Admin Monitoring | `GET /api/admin/remnawave/monitoring` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | право `read` |
| Rw Nodes | `GET /api/admin/remnawave/nodes` | — | — | — | 0/3 | — | право `read` |
| Remnawave Shop Overview | `GET /api/admin/remnawave/shop` | — | — | — | 0/3 | — | право `read` |
| Validate Plan Mapping | `POST /api/admin/remnawave/shop/plan-mapping/validate` | — | — | — | 0/3 | — | право `read` |
| Remnawave Shop Test | `POST /api/admin/remnawave/shop/test` | — | — | — | 0/3 | — | право `read` |
| Rw Users | `GET /api/admin/remnawave/users` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Rw User Stream | `GET /api/admin/remnawave/users/stream` | — | — | — | 0/3 | — | право `read` |
| Rw User | `GET /api/admin/remnawave/users/{user_id}` | — | — | — | 0/3 | — | право `read` |
| Rw Extend | `POST /api/admin/remnawave/users/{user_id}/extend` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `manage_users` |
| Rw Keys | `GET /api/admin/remnawave/users/{user_id}/keys` | — | — | — | 0/3 | — | право `users.keys` |
| Rw Subscription | `GET /api/admin/remnawave/users/{user_id}/subscription` | — | — | — | 0/3 | — | право `users.keys` |
| Get Ripe | `GET /api/admin/ripe-atlas` | [Вызов](../apps/lucy-admin/web/src/networkV54.tsx) | — | — | 1/3 | [Тест](../tests/test_filter_geo_ripe.py) | право `ops.diagnostics` |
| Put Ripe | `PUT /api/admin/ripe-atlas` | [Вызов](../apps/lucy-admin/web/src/networkV54.tsx) | — | — | 1/3 | [Тест](../tests/test_filter_geo_ripe.py) | право `settings.runtime.write` |
| Run Ripe | `POST /api/admin/ripe-atlas/run` | [Вызов](../apps/lucy-admin/web/src/networkV54.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `ops.diagnostics` |
| Roles | `GET /api/admin/roles` | [Вызов](../apps/lucy-admin/web/src/control-center.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_center.py) | право `read` |
| Admin Runtime Settings | `GET /api/admin/runtime-settings` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `settings.runtime.read` |
| Admin Discard Runtime Settings | `DELETE /api/admin/runtime-settings/changes/{change_id}` | [Вызов](../apps/lucy-admin/web/src/runtime-settings.tsx) | — | — | 1/3 | — | право `settings.runtime.write` |
| Admin Apply Runtime Settings | `POST /api/admin/runtime-settings/changes/{change_id}/apply` | [Вызов](../apps/lucy-admin/web/src/runtime-settings.tsx) | — | — | 1/3 | [Тест](../apps/lucy-admin/web/e2e/remna-design.spec.ts) | право `settings.runtime.write` |
| Admin Rollback Runtime Settings | `POST /api/admin/runtime-settings/changes/{change_id}/rollback` | [Вызов](../apps/lucy-admin/web/src/runtime-settings.tsx) | — | — | 1/3 | [Тест](../apps/lucy-admin/web/e2e/remna-design.spec.ts) | право `settings.runtime.write` |
| Admin Stage Runtime Settings | `POST /api/admin/runtime-settings/stage` | [Вызов](../apps/lucy-admin/web/src/runtime-settings.tsx) | — | — | 1/3 | [Тест](../apps/lucy-admin/web/e2e/remna-design.spec.ts) | право `settings.runtime.write` |
| Delete Pool | `DELETE /api/admin/rw/autoselect` | [Вызов](../apps/lucy-admin/web/src/autoselect.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Get Pool | `GET /api/admin/rw/autoselect` | [Вызов](../apps/lucy-admin/web/src/autoselect.tsx) | — | — | 1/3 | — | право `read` |
| Put Pool | `PUT /api/admin/rw/autoselect` | [Вызов](../apps/lucy-admin/web/src/autoselect.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Meta | `GET /api/admin/rw/autoselect/meta` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Refresh Pool | `POST /api/admin/rw/autoselect/refresh` | [Вызов](../apps/lucy-admin/web/src/autoselect.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Reset Template | `POST /api/admin/rw/autoselect/reset-template` | [Вызов](../apps/lucy-admin/web/src/autoselect.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Certificates | `GET /api/admin/rw/certificates` | [Вызов](../apps/lucy-admin/web/src/domains.tsx) | — | — | 1/3 | [Тест](../tests/test_subscription_portal.py) | право `read` |
| Check All | `POST /api/admin/rw/certificates/check` | [Вызов](../apps/lucy-admin/web/src/domains.tsx) | — | — | 1/3 | [Тест](../tests/test_subscription_portal.py) | право `read` |
| List Domains | `GET /api/admin/rw/domains` | [Вызов](../apps/lucy-admin/web/src/domains.tsx) | — | — | 1/3 | — | право `read` |
| Add Domain | `POST /api/admin/rw/domains` | [Вызов](../apps/lucy-admin/web/src/domains.tsx) | — | — | 1/3 | [Тест](../tests/test_subscription_portal.py) | право `settings.runtime.write` |
| Delete Domain | `DELETE /api/admin/rw/domains/{domain_id}` | [Вызов](../apps/lucy-admin/web/src/domains.tsx) | — | — | 1/3 | [Тест](../tests/test_subscription_portal.py) | право `settings.runtime.write` |
| Patch Domain | `PATCH /api/admin/rw/domains/{domain_id}` | [Вызов](../apps/lucy-admin/web/src/domains.tsx) | — | — | 1/3 | [Тест](../tests/test_subscription_portal.py) | право `settings.runtime.write` |
| Check Domain | `POST /api/admin/rw/domains/{domain_id}/check` | [Вызов](../apps/lucy-admin/web/src/domains.tsx) | — | — | 1/3 | [Тест](../tests/test_subscription_portal.py) | право `read` |
| Upsert Dns Record | `POST /api/admin/rw/domains/{domain_id}/dns-record` | [Вызов](../apps/lucy-admin/web/src/domains.tsx) | — | — | 1/3 | [Тест](../tests/test_subscription_portal.py) | право `settings.runtime.write` |
| Make Primary | `POST /api/admin/rw/domains/{domain_id}/primary` | [Вызов](../apps/lucy-admin/web/src/domains.tsx) | — | — | 1/3 | [Тест](../tests/test_subscription_portal.py) | право `settings.runtime.write` |
| Check | `POST /api/admin/rw/drift/check` | — | — | — | 0/3 | — | право `read` |
| Meta | `GET /api/admin/rw/drift/meta` | — | — | — | 0/3 | — | право `read` |
| Overview | `GET /api/admin/rw/extensions` | [Вызов](../apps/lucy-admin/web/src/rw-extensions.tsx) | — | — | 1/3 | — | право `read` |
| Node Plugin | `POST /api/admin/rw/extensions/nodes/{node_uuid}/plugin` | — | — | — | 0/3 | — | право `provision_nodes` |
| Node Profile | `POST /api/admin/rw/extensions/nodes/{node_uuid}/profile` | — | — | — | 0/3 | — | право `provision_nodes` |
| Create Plugin | `POST /api/admin/rw/extensions/plugins` | — | — | — | 0/3 | — | право `provision_nodes` |
| Delete Plugin | `DELETE /api/admin/rw/extensions/plugins/{plugin_uuid}` | — | — | — | 0/3 | — | право `provision_nodes` |
| Patch Plugin | `PATCH /api/admin/rw/extensions/plugins/{plugin_uuid}` | — | — | — | 0/3 | — | право `provision_nodes` |
| Presets | `GET /api/admin/rw/extensions/presets` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Create Profile | `POST /api/admin/rw/extensions/profiles` | — | — | — | 0/3 | — | право `provision_nodes` |
| Create Reality | `POST /api/admin/rw/extensions/profiles/reality` | — | — | — | 0/3 | — | право `provision_nodes` |
| Delete Profile | `DELETE /api/admin/rw/extensions/profiles/{profile_uuid}` | — | — | — | 0/3 | — | право `provision_nodes` |
| Get Profile | `GET /api/admin/rw/extensions/profiles/{profile_uuid}` | [Вызов](../apps/lucy-admin/web/src/rw-extensions.tsx) | — | — | 1/3 | — | право `read` |
| Patch Profile | `PATCH /api/admin/rw/extensions/profiles/{profile_uuid}` | — | — | — | 0/3 | — | право `provision_nodes` |
| Profile Adblock | `POST /api/admin/rw/extensions/profiles/{profile_uuid}/adblock` | — | — | — | 0/3 | — | право `provision_nodes` |
| Profile Host | `POST /api/admin/rw/extensions/profiles/{profile_uuid}/host` | — | — | — | 0/3 | — | право `provision_nodes` |
| Profile Warp | `POST /api/admin/rw/extensions/profiles/{profile_uuid}/warp` | — | — | — | 0/3 | — | право `provision_nodes` |
| List Routing | `GET /api/admin/rw/extensions/routing` | [Вызов](../apps/lucy-admin/web/src/rw-extensions.tsx) | — | — | 1/3 | — | право `read` |
| Create Routing | `POST /api/admin/rw/extensions/routing` | — | — | — | 0/3 | — | право `provision_nodes` |
| Delete Routing | `DELETE /api/admin/rw/extensions/routing/{profile_uuid}` | — | — | — | 0/3 | — | право `provision_nodes` |
| Srr Test | `POST /api/admin/rw/extensions/srr-test` | — | — | — | 0/3 | — | право `read` |
| Subpage Configs | `GET /api/admin/rw/extensions/subpage-configs` | [Вызов](../apps/lucy-admin/web/src/rw-extensions.tsx) | — | — | 1/3 | — | право `read` |
| Create Subpage Config | `POST /api/admin/rw/extensions/subpage-configs` | — | — | — | 0/3 | — | право `settings.runtime.write` |
| Delete Subpage Config | `DELETE /api/admin/rw/extensions/subpage-configs/{config_uuid}` | — | — | — | 0/3 | — | право `settings.runtime.write` |
| Subpage Config | `GET /api/admin/rw/extensions/subpage-configs/{config_uuid}` | — | — | — | 0/3 | — | право `read` |
| Patch Subpage Config | `PATCH /api/admin/rw/extensions/subpage-configs/{config_uuid}` | — | — | — | 0/3 | — | право `settings.runtime.write` |
| Subscription Settings | `GET /api/admin/rw/extensions/subscription-settings` | [Вызов](../apps/lucy-admin/web/src/rw-extensions.tsx) | — | — | 1/3 | — | право `read` |
| Patch Subscription Settings | `PATCH /api/admin/rw/extensions/subscription-settings` | — | — | — | 0/3 | — | право `settings.runtime.write` |
| Templates | `GET /api/admin/rw/extensions/templates` | [Вызов](../apps/lucy-admin/web/src/rw-extensions.tsx) | — | — | 1/3 | — | право `read` |
| Create Template | `POST /api/admin/rw/extensions/templates` | — | — | — | 0/3 | — | право `settings.runtime.write` |
| Delete Template | `DELETE /api/admin/rw/extensions/templates/{template_uuid}` | — | — | — | 0/3 | — | право `settings.runtime.write` |
| Template | `GET /api/admin/rw/extensions/templates/{template_uuid}` | — | — | — | 0/3 | — | право `read` |
| Patch Template | `PATCH /api/admin/rw/extensions/templates/{template_uuid}` | — | — | — | 0/3 | — | право `settings.runtime.write` |
| X25519 | `GET /api/admin/rw/extensions/x25519` | — | — | — | 0/3 | — | право `provision_nodes` |
| List Installations | `GET /api/admin/rw/installations` | [Вызов](../apps/lucy-admin/web/src/rw-installer.tsx) | — | — | 1/3 | — | право `read` |
| Plan Installation | `POST /api/admin/rw/installations/plan` | [Вызов](../apps/lucy-admin/web/src/rw-installer.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Get Installation | `GET /api/admin/rw/installations/{installation_id}` | [Вызов](../apps/lucy-admin/web/src/rw-installer.tsx) | — | — | 1/3 | — | право `read` |
| Action | `POST /api/admin/rw/installations/{installation_id}/actions` | [Вызов](../apps/lucy-admin/web/src/install-hub.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Approve | `POST /api/admin/rw/installations/{installation_id}/approve` | [Вызов](../apps/lucy-admin/web/src/install-hub.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Cancel | `POST /api/admin/rw/installations/{installation_id}/cancel` | [Вызов](../apps/lucy-admin/web/src/rw-installer.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Connect Shop | `POST /api/admin/rw/installations/{installation_id}/connect-shop` | [Вызов](../apps/lucy-admin/web/src/rw-installer.tsx) | — | — | 1/3 | — | право `provision_nodes`, право `settings.runtime.write` |
| Credentials | `POST /api/admin/rw/installations/{installation_id}/credentials` | [Вызов](../apps/lucy-admin/web/src/rw-installer.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Open Panel | `POST /api/admin/rw/installations/{installation_id}/panel-gate` | [Вызов](../apps/lucy-admin/web/src/rw-installer.tsx) | — | — | 1/3 | [Тест](../tests/test_panel_gate.py) | право `provision_nodes` |
| Xray Checker | `GET /api/admin/rw/installations/{installation_id}/xray-checker` | [Вызов](../apps/lucy-admin/web/src/rw-installer.tsx) | — | — | 1/3 | — | право `read` |
| Meta | `GET /api/admin/rw/meta` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Ports | `GET /api/admin/rw/ports/{server_id}` | — | — | — | 0/3 | — | право `read` |
| Close Ports | `POST /api/admin/rw/ports/{server_id}/close` | — | — | — | 0/3 | — | право `provision_nodes` |
| Open Ports | `POST /api/admin/rw/ports/{server_id}/open` | — | — | — | 0/3 | — | право `provision_nodes` |
| Open Required | `POST /api/admin/rw/ports/{server_id}/open-required` | [Вызов](../apps/lucy-admin/web/src/server-ports.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Overview | `GET /api/admin/rw/protocol-switch` | [Вызов](../apps/lucy-admin/web/src/protocol-switch.tsx) | — | — | 1/3 | — | право `read` |
| Start | `POST /api/admin/rw/protocol-switch` | [Вызов](../apps/lucy-admin/web/src/protocol-switch.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Meta | `GET /api/admin/rw/protocol-switch/meta` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Check | `POST /api/admin/rw/protocol-switch/{job_id}/check` | [Вызов](../apps/lucy-admin/web/src/protocol-switch.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Rollback | `POST /api/admin/rw/protocol-switch/{job_id}/rollback` | [Вызов](../apps/lucy-admin/web/src/protocol-switch.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Proxy Routes | `GET /api/admin/rw/proxy-routes` | [Вызов](../apps/lucy-admin/web/src/domains.tsx) | — | — | 1/3 | [Тест](../tests/test_subscription_portal.py) | право `read` |
| Catalogue | `GET /api/admin/rw/selfsteal/catalogue` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Check | `POST /api/admin/rw/selfsteal/check` | [Вызов](../apps/lucy-admin/web/src/selfsteal.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Overview | `GET /api/admin/rw/selfsteal/overview` | [Вызов](../apps/lucy-admin/web/src/selfsteal.tsx) | — | — | 1/3 | — | право `read` |
| Preview | `GET /api/admin/rw/selfsteal/preview/{template}` | — | — | — | 0/3 | — | право `read` |
| List Sites | `GET /api/admin/rw/selfsteal/sites` | [Вызов](../apps/lucy-admin/web/src/selfsteal.tsx) | — | — | 1/3 | — | право `read` |
| Upload Site | `POST /api/admin/rw/selfsteal/sites` | [Вызов](../apps/lucy-admin/web/src/selfsteal.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Delete Site | `DELETE /api/admin/rw/selfsteal/sites/{site_id}` | [Вызов](../apps/lucy-admin/web/src/selfsteal.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| List Servers | `GET /api/admin/rw/servers` | [Вызов](../apps/lucy-admin/web/src/domains.tsx) | — | — | 1/3 | — | право `read` |
| Create Server | `POST /api/admin/rw/servers` | [Вызов](../apps/lucy-admin/web/src/rw-installer.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Scan | `POST /api/admin/rw/servers/scan` | [Вызов](../apps/lucy-admin/web/src/rw-installer.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Delete Server | `DELETE /api/admin/rw/servers/{server_id}` | [Вызов](../apps/lucy-admin/web/src/rw-installer.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Patch Server | `PATCH /api/admin/rw/servers/{server_id}` | — | — | — | 0/3 | — | право `provision_nodes` |
| Check Server | `POST /api/admin/rw/servers/{server_id}/check` | [Вызов](../apps/lucy-admin/web/src/rw-installer.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Rotate Key | `POST /api/admin/rw/servers/{server_id}/rotate-key` | [Вызов](../apps/lucy-admin/web/src/rw-installer.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Get State | `GET /api/admin/rw/torrent-ban` | [Вызов](../apps/lucy-admin/web/src/torrent-ban.tsx) | — | — | 1/3 | — | право `read` |
| Apply | `PUT /api/admin/rw/torrent-ban` | [Вызов](../apps/lucy-admin/web/src/torrent-ban.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Admin Security | `GET /api/admin/security` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Security History | `GET /api/admin/security/history` | [Вызов](../apps/lucy-admin/web/src/adminSecurity.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_stepup.py) | право `sessions.manage` |
| Security Incident | `POST /api/admin/security/incident` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_security.py) | право `manage_admins` |
| Security Incidents | `GET /api/admin/security/incidents` | — | — | — | 0/3 | — | право `read` |
| Risk Summary | `GET /api/admin/security/risk-summary` | — | — | — | 0/3 | — | право `security.manage` |
| Secret Status | `GET /api/admin/security/secrets/status` | — | — | — | 0/3 | — | право `manage_admins` |
| Step Up State | `GET /api/admin/security/step-up` | [Вызов](../apps/lucy-admin/web/src/adminSecurity.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_stepup.py) | право `security.stepup` |
| Step Up | `POST /api/admin/security/step-up` | [Вызов](../apps/lucy-admin/web/src/stepUp.ts) | — | — | 1/3 | [Тест](../tests/test_admin_stepup.py) | право `security.stepup` |
| Admin Sessions | `GET /api/admin/sessions` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `sessions.manage` |
| Get Anomalies | `GET /api/admin/sessions/anomalies` | — | — | — | 0/3 | — | право `users.read` |
| Get Config | `GET /api/admin/sessions/config` | — | — | — | 0/3 | — | право `ops.diagnostics` |
| Put Config | `PUT /api/admin/sessions/config` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `settings.runtime.write` |
| Geography | `GET /api/admin/sessions/geo` | [Вызов](../apps/lucy-admin/web/src/networkV54.tsx) | — | — | 1/3 | — | право `analytics.read` |
| My Sessions | `GET /api/admin/sessions/mine` | [Вызов](../apps/lucy-admin/web/src/adminSecurity.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_stepup.py) | право `sessions.self` |
| Revoke My Session | `DELETE /api/admin/sessions/mine/{session_id}` | [Вызов](../apps/lucy-admin/web/src/adminSecurity.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_stepup.py) | право `sessions.self` |
| Revoke All Sessions | `POST /api/admin/sessions/revoke-all` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `sessions.manage` |
| Revoke Admin Session | `DELETE /api/admin/sessions/{session_id}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `sessions.manage` |
| Admin Setting | `PUT /api/admin/settings/{key}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_content` |
| Admin Speed | `GET /api/admin/speedtest` | [Вызов](../apps/lucy-admin/web/src/nodesV53.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Admin Speed Config | `PUT /api/admin/speedtest` | [Вызов](../apps/lucy-admin/web/src/nodesV53.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_speed_forecast.py) | право `ops.diagnostics` |
| Staging E2E Config | `GET /api/admin/staging-e2e/config` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_behaviour_plans_privacy.py) | право `staging_e2e.manage` |
| Update Staging E2E Config | `PUT /api/admin/staging-e2e/config` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_behaviour_plans_privacy.py) | право `staging_e2e.manage` |
| Run Staging E2E | `POST /api/admin/staging-e2e/run` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `staging_e2e.manage` |
| Staging E2E Status | `GET /api/admin/staging-e2e/status` | — | — | — | 0/3 | — | право `staging_e2e.manage` |
| Get Standby | `GET /api/admin/standby` | [Вызов](../apps/lucy-admin/web/src/hotStandby.tsx) | — | — | 1/3 | [Тест](../tests/test_hot_standby.py) | право `ops.diagnostics` |
| Put Standby | `PUT /api/admin/standby` | [Вызов](../apps/lucy-admin/web/src/hotStandby.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_hot_standby.py) | право `settings.runtime.write` |
| New Token | `POST /api/admin/standby/token` | [Вызов](../apps/lucy-admin/web/src/hotStandby.tsx) | — | — | 1/3 | [Тест](../tests/test_hot_standby.py) | право `settings.runtime.write` |
| Admin View | `GET /api/admin/status-page` | [Вызов](../apps/lucy-admin/web/src/statusPricing.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Admin Config | `PUT /api/admin/status-page/config` | [Вызов](../apps/lucy-admin/web/src/statusPricing.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `ops.incidents` |
| Admin Status Components | `GET /api/admin/status/components` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Admin Status Component Create | `POST /api/admin/status/components` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_security.py) | право `ops.diagnostics` |
| Admin Status Component Update | `PUT /api/admin/status/components/{component_id}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_security.py) | право `ops.diagnostics` |
| Get Proxy | `GET /api/admin/sub-proxy` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Put Proxy | `PUT /api/admin/sub-proxy` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `settings.runtime.write` |
| Apps Seen | `GET /api/admin/sub-proxy/apps` | — | — | — | 0/3 | — | право `ops.diagnostics` |
| Block Device | `POST /api/admin/sub-proxy/blocked` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | — | право `users.write` |
| Unblock Device | `DELETE /api/admin/sub-proxy/blocked/{hwid}` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | — | право `users.write` |
| Get Clients | `GET /api/admin/sub-proxy/clients` | — | — | — | 0/3 | — | право `ops.diagnostics` |
| Put Clients | `PUT /api/admin/sub-proxy/clients` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | — | право `settings.runtime.write` |
| Refresh Clients | `POST /api/admin/sub-proxy/clients/refresh` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `settings.runtime.write` |
| Request Log | `GET /api/admin/sub-proxy/log` | — | — | — | 0/3 | — | право `ops.diagnostics` |
| Portal Preview | `POST /api/admin/sub-proxy/portal-preview` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | [Тест](../tests/test_subscription_portal.py) | право `ops.diagnostics` |
| Portal Texts | `GET /api/admin/sub-proxy/portal-texts` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | [Тест](../tests/test_subscription_portal.py) | право `ops.diagnostics` |
| Reset Link | `POST /api/admin/sub-proxy/reset-link/{subscription_id}` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | [Тест](../tests/test_subscription_portal.py) | право `users.write` |
| Subscription Feed | `GET /api/admin/subscription-feed` | — | — | — | 0/3 | — | право `read` |
| Admin Operations | `GET /api/admin/subscription-operations` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `payments.read` |
| Refund Change | `POST /api/admin/subscription-operations/{operation_id}/refund` | [Вызов](../apps/lucy-admin/web/src/subscription-commerce.tsx) | — | — | 1/3 | [Тест](../tests/test_subscription_commerce.py) | право `payments.refund` |
| Support Pro Sso | `POST /api/admin/support-pro/sso` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `support.read` |
| Support Pro Status | `GET /api/admin/support-pro/status` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `support.read` |
| Support Ai Settings | `GET /api/admin/support/ai` | [Вызов](../apps/lucy-admin/web/src/growthTools.tsx) | — | — | 1/3 | — | право `support.read` |
| Save Support Ai | `PUT /api/admin/support/ai` | [Вызов](../apps/lucy-admin/web/src/growthTools.tsx) | — | — | 1/3 | [Тест](../tests/test_support_ai.py) | право `support.write` |
| Admin Remove | `DELETE /api/admin/support/attachments/{attachment_id}` | — | — | — | 0/3 | — | право `support.write` |
| Admin Download | `GET /api/admin/support/attachments/{attachment_id}` | — | — | — | 0/3 | — | право `support.read` |
| Get Autoreply | `GET /api/admin/support/autoreply` | — | — | — | 0/3 | — | право `support.read` |
| Put Autoreply | `PUT /api/admin/support/autoreply` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | — | право `support.write` |
| Admin Tickets | `GET /api/admin/support/tickets` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | право `support.read` |
| Admin Upload | `POST /api/admin/support/tickets/{ticket_id}/attachments` | — | — | — | 0/3 | — | право `support.write` |
| Admin Drafts | `GET /api/admin/support/tickets/{ticket_id}/attachments/drafts` | — | — | — | 0/3 | [Тест](../tests/test_support_attachments.py) | право `support.write` |
| Support Draft | `POST /api/admin/support/tickets/{ticket_id}/draft` | [Вызов](../apps/lucy-admin/web/src/support-desk.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | [Тест](../tests/test_support_ai.py) | право `support.write` |
| Admin Support Messages | `GET /api/admin/support/tickets/{ticket_id}/messages` | — | — | — | 0/3 | — | право `support.read` |
| Admin Ticket Reply | `POST /api/admin/support/tickets/{ticket_id}/reply` | [Вызов](../apps/lucy-admin/web/src/support-desk.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | — | право `support.write` |
| Apply | `POST /api/admin/support/topology/apply` | [Вызов](../apps/lucy-admin/web/src/support-topology.tsx) | — | — | 1/3 | — | право `support.write` |
| Preview | `POST /api/admin/support/topology/preview` | [Вызов](../apps/lucy-admin/web/src/support-topology.tsx) | — | — | 1/3 | — | право `support.write` |
| Admin List | `GET /api/admin/surveys` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `marketing.read` |
| Create | `POST /api/admin/surveys` | — | — | — | 0/3 | — | право `manage_marketing` |
| Delete Draft | `DELETE /api/admin/surveys/{survey_id}` | — | — | — | 0/3 | [Тест](../tests/test_surveys.py) | право `manage_marketing` |
| Edit | `PUT /api/admin/surveys/{survey_id}` | — | — | — | 0/3 | [Тест](../tests/test_surveys.py) | право `manage_marketing` |
| Close | `POST /api/admin/surveys/{survey_id}/close` | — | — | — | 0/3 | — | право `manage_marketing` |
| Publish | `POST /api/admin/surveys/{survey_id}/publish` | — | — | — | 0/3 | — | право `manage_marketing` |
| Responses | `GET /api/admin/surveys/{survey_id}/responses` | [Вызов](../apps/lucy-admin/web/src/surveys.tsx) | — | — | 1/3 | — | право `manage_marketing` |
| System Health | `GET /api/admin/system/health` | — | — | — | 0/3 | [Тест](../tests/test_behaviour_plans_privacy.py) | право `read` |
| Admin Constructors | `GET /api/admin/tariff-constructors` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_plans` |
| Admin Constructor Create | `POST /api/admin/tariff-constructors` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_marketing.py) | право `manage_plans` |
| Admin Constructor Delete | `DELETE /api/admin/tariff-constructors/{constructor_id}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_marketing.py) | право `manage_plans` |
| Admin Constructor Update | `PUT /api/admin/tariff-constructors/{constructor_id}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_marketing.py) | право `manage_plans` |
| Check | `POST /api/admin/telegram/check` | — | — | — | 0/3 | — | право `settings.runtime.read` |
| Get Commands | `GET /api/admin/telegram/commands` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `settings.runtime.read` |
| Put Commands | `PUT /api/admin/telegram/commands` | — | — | — | 0/3 | — | право `manage_content` |
| Errors | `GET /api/admin/telegram/errors` | [Вызов](../apps/lucy-admin/web/src/telegram-bot.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| Status | `GET /api/admin/telegram/status` | [Вызов](../apps/lucy-admin/web/src/telegram-bot.tsx) | — | — | 1/3 | — | право `settings.runtime.read` |
| Test Message | `POST /api/admin/telegram/test-message` | — | — | — | 0/3 | — | право `manage_broadcasts` |
| Get Texts | `GET /api/admin/telegram/texts` | [Вызов](../apps/lucy-admin/web/src/telegram-bot.tsx) | — | — | 1/3 | — | право `settings.runtime.read` |
| Put Texts | `PUT /api/admin/telegram/texts` | — | — | — | 0/3 | — | право `manage_content` |
| Delete Webhook | `POST /api/admin/telegram/webhook/delete` | — | — | — | 0/3 | — | право `manage_content` |
| Admin Terminal | `GET /api/admin/terminal` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_node_terminal.py) | право `nodes.terminal` |
| Admin Terminal Start | `POST /api/admin/terminal/sessions` | [Вызов](../apps/lucy-admin/web/src/node-terminal.tsx) | — | — | 1/3 | [Тест](../tests/test_node_terminal.py) | право `nodes.terminal` |
| Admin Terminal Close | `POST /api/admin/terminal/sessions/{sid}/close` | [Вызов](../apps/lucy-admin/web/src/node-terminal.tsx) | — | — | 1/3 | [Тест](../tests/test_node_terminal.py) | право `nodes.terminal` |
| Admin Terminal Input | `POST /api/admin/terminal/sessions/{sid}/input` | [Вызов](../apps/lucy-admin/web/src/node-terminal.tsx) | — | — | 1/3 | [Тест](../tests/test_node_terminal.py) | право `nodes.terminal` |
| Admin Terminal Output | `GET /api/admin/terminal/sessions/{sid}/output` | [Вызов](../apps/lucy-admin/web/src/node-terminal.tsx) | — | — | 1/3 | [Тест](../tests/test_node_terminal.py) | право (проверяет обработчик) |
| Admin Terminal Transcript | `GET /api/admin/terminal/sessions/{sid}/transcript` | [Вызов](../apps/lucy-admin/web/src/node-terminal.tsx) | — | — | 1/3 | [Тест](../tests/test_node_terminal.py) | право `nodes.terminal` |
| Admin Snippet Create | `POST /api/admin/terminal/snippets` | [Вызов](../apps/lucy-admin/web/src/node-terminal.tsx) | — | — | 1/3 | [Тест](../tests/test_node_terminal.py) | право `nodes.terminal` |
| Admin Snippet Delete | `POST /api/admin/terminal/snippets/{snippet_id}/delete` | [Вызов](../apps/lucy-admin/web/src/node-terminal.tsx) | — | — | 1/3 | [Тест](../tests/test_node_terminal.py) | право `nodes.terminal` |
| Admin Packages | `GET /api/admin/traffic-packages` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Create Package | `POST /api/admin/traffic-packages` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_marketing.py) | право `manage_plans` |
| Edit Package | `PUT /api/admin/traffic-packages/{package_id}` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_marketing.py) | право `manage_plans` |
| User Activity | `GET /api/admin/users/{user_id}/activity` | [Вызов](../apps/lucy-admin/web/src/reconciliation.tsx) | — | — | 1/3 | — | право `users.read` |
| Drop Connections | `POST /api/admin/users/{user_id}/drop-connections` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | [Карточка](../services/backend/app/mobile_panels.py) | [Карточка](../services/backend/app/mobile_panels.py) | 3/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `users.write` |
| Online Now | `GET /api/admin/users/{user_id}/online` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | — | право `users.read` |
| User Sessions | `GET /api/admin/users/{user_id}/sessions` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | — | право `users.read` |
| Admin Traffic | `GET /api/admin/users/{user_id}/traffic` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | — | право `users.read` |
| Rollback | `POST /api/admin/v15/deployments/{deployment_id}/rollback` | — | — | — | 0/3 | — | право `security.manage` |
| Operations | `GET /api/admin/v15/operations` | — | — | — | 0/3 | — | право `read` |
| Register Node | `POST /api/admin/v16/nodes/register` | — | — | — | 0/3 | — | право `provision_nodes` |
| Node Failover | `POST /api/admin/v16/nodes/{node_name}/failover` | — | — | — | 0/3 | — | право `provision_nodes` |
| Admin Automation | `GET /api/admin/v3/automation` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Toggle Automation | `POST /api/admin/v3/automation/{rule_id}/toggle` | [Вызов](../apps/lucy-admin/web/src/automation.tsx) | — | — | 1/3 | [Тест](../tests/test_automation_engine.py) | право `manage_users` |
| Control Center | `GET /api/admin/v3/control-center` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Admin Devices | `GET /api/admin/v3/devices` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Get Routing | `GET /api/admin/v3/routing` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Put Routing | `PUT /api/admin/v3/routing` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `manage_users` |
| V41 Analytics | `GET /api/admin/v41/analytics` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `analytics.read` |
| V41 Backup Verification List | `GET /api/admin/v41/backups/verification` | — | — | — | 0/3 | — | право `ops.backups.verify` |
| V41 Backup Test Restore | `POST /api/admin/v41/backups/{backup_id}/test-restore` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `ops.backups.verify` |
| V41 Crm Users | `GET /api/admin/v41/crm/users` | [Вызов](../apps/lucy-admin/web/src/customer-desk.tsx) | — | — | 1/3 | — | право `users.read` |
| V41 Diagnostics | `GET /api/admin/v41/diagnostics` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `ops.diagnostics` |
| V41 Features | `GET /api/admin/v41/features` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| V41 Feature Update | `PUT /api/admin/v41/features/{key}` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `feature_flags.manage` |
| V41 Incidents | `GET /api/admin/v41/incidents` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `ops.incidents` |
| V41 Incident Create | `POST /api/admin/v41/incidents` | [Вызов](../apps/lucy-admin/web/src/incidents.tsx) | — | — | 1/3 | [Тест](../apps/lucy-admin/web/e2e/incidents.spec.ts) | право `ops.incidents` |
| V41 Incident Detail | `GET /api/admin/v41/incidents/{incident_id}` | [Вызов](../apps/lucy-admin/web/src/incidents.tsx) | — | — | 1/3 | [Тест](../apps/lucy-admin/web/e2e/incidents.spec.ts) | право `ops.incidents` |
| V41 Incident Update | `PATCH /api/admin/v41/incidents/{incident_id}` | [Вызов](../apps/lucy-admin/web/src/incidents.tsx) | — | — | 1/3 | [Тест](../apps/lucy-admin/web/e2e/incidents.spec.ts) | право `ops.incidents` |
| V41 Incident Resolve | `POST /api/admin/v41/incidents/{incident_id}/resolve` | — | — | — | 0/3 | — | право `ops.incidents` |
| V41 Passkeys | `GET /api/admin/v41/passkeys` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `security.passkeys` |
| V41 Passkey Delete | `DELETE /api/admin/v41/passkeys/{credential_id}` | [Вызов](../apps/lucy-admin/web/src/passkeys.tsx) | — | — | 1/3 | — | право `security.passkeys` |
| V41 Promotions | `GET /api/admin/v41/promotions` | — | — | — | 0/3 | — | право `marketing.read` |
| V41 Providers | `GET /api/admin/v41/providers` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | [Тест](../tests/test_payment_failover_chain.py) | право `ops.providers` |
| V41 Provider Update | `PUT /api/admin/v41/providers/{provider}` | [Вызов](../apps/lucy-admin/web/src/paymentQueue.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | [Тест](../tests/test_payment_failover_chain.py) | право `ops.providers` |
| V41 Provider Reset | `POST /api/admin/v41/providers/{provider}/reset` | [Вызов](../apps/lucy-admin/web/src/paymentQueue.tsx) | [Вызов](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [Вызов](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | 3/3 | [Тест](../tests/test_payment_failover_chain.py) | право `ops.providers` |
| V41 Referrals | `GET /api/admin/v41/referrals` | — | — | — | 0/3 | — | право `referrals.read` |
| Capacity | `GET /api/admin/v6/capacity` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Command Center | `GET /api/admin/v6/command-center` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../apps/lucy-admin/web/e2e/all-sections.spec.ts) | право `read` |
| Commercial | `GET /api/admin/v6/commercial` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Get Config | `GET /api/admin/v6/config/{section}` | — | — | — | 0/3 | — | право `read` |
| Put Config | `PUT /api/admin/v6/config/{section}` | — | — | — | 0/3 | — | право `security.manage` |
| Events | `GET /api/admin/v6/events` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../apps/lucy-admin/web/e2e/all-sections.spec.ts) | право `read` |
| Integrations | `GET /api/admin/v6/integrations` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../apps/lucy-admin/web/e2e/all-sections.spec.ts) | право `read` |
| Intelligence | `GET /api/admin/v6/intelligence` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Orchestrate | `POST /api/admin/v6/orchestrator/evaluate` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `provision_nodes` |
| Provision | `POST /api/admin/v6/provision` | — | — | — | 0/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `provision_nodes` |
| Security Center | `GET /api/admin/v6/security-center` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |
| Get Tee | `GET /api/admin/webhooks/tee` | — | — | — | 0/3 | — | право `ops.diagnostics` |
| Put Tee | `PUT /api/admin/webhooks/tee` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | — | право `settings.runtime.write` |
| Test Tee | `POST /api/admin/webhooks/tee/test` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_platform.py) | право `settings.runtime.write` |
| Get Pool | `GET /api/admin/wg-pool` | — | — | — | 0/3 | — | право `provision_nodes` |
| Put Pool | `PUT /api/admin/wg-pool` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Drop Free | `DELETE /api/admin/wg-pool/free` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | [Тест](../tests/test_admin_coverage_finance.py) | право `provision_nodes` |
| Upload | `POST /api/admin/wg-pool/upload` | [Вызов](../apps/lucy-admin/web/src/subscriptionTools.tsx) | — | — | 1/3 | — | право `provision_nodes` |
| Admin Workers | `GET /api/admin/workers` | [Вызов](../apps/lucy-admin/web/src/main.tsx) | — | — | 1/3 | — | право `read` |

## Серверные карточки на Android и iOS

Операционный центр получает данные через `GET /api/admin/mobile/panels`. Два клиента отрисовывают строки данных и отправляют выбранное действие. Карточки со сведениями доступны для просмотра; перечень действий зависит от данных магазина.

| Карточка | Возможные действия через API |
| --- | --- |
| Способы оплаты | `PUT /api/admin/payments/methods` |
| Горячий резерв | `PUT /api/admin/standby` |
| Автомасштабирование нод | `PUT /api/admin/nodes/autoscale` |
| Монитор блокировок | Просмотр |
| Модерация | `POST /api/admin/moderation/blocked-cleanup`, `POST /api/admin/moderation/blocked-scan`, `PUT /api/admin/moderation` |
| Доступ и защита | `PUT /api/admin/grace`, `PUT /api/admin/panel-guard` |
| Журнал ошибок | `POST /api/admin/errors/resolve-all` |
| Продажи и поддержка | `DELETE /api/admin/pinned-message`, `PUT /api/admin/daily-billing`, `PUT /api/admin/guest-checkout`, `PUT /api/admin/support/autoreply` |
| Качество связи | Просмотр |
| Риск оттока | `POST /api/admin/churn/{}/offer` |
| Прибыль и расходы | Просмотр |
| Прослойка подписки | `PUT /api/admin/sub-proxy` |
| Сессии и аномалии | `POST /api/admin/users/{}/drop-connections`, `PUT /api/admin/sessions/config` |
| Запросы к панели | Просмотр |
| Здоровье касс | `POST /api/admin/gateways/probe` |
| Страница статуса | `PUT /api/admin/status-page/config` |
| Компании | `POST /api/admin/corporate/invoices/{}/paid` |
| Антифрод платежей | `PUT /api/admin/fraud/payment-rules` |
| Заморозка подписки | `POST /api/admin/freeze/{}/thaw`, `PUT /api/admin/freeze` |
| Повторные попытки автопродления | `PUT /api/admin/dunning` |
| Уровни лояльности | `PUT /api/admin/loyalty` |
| Оценки поддержки и NPS | `PUT /api/admin/feedback` |
| Когорты | Просмотр |
| Еженедельная сводка | `POST /api/admin/digest/send`, `PUT /api/admin/digest` |
| Скорость у клиентов | `PUT /api/admin/speedtest` |
| Прогноз нагрузки нод | `PUT /api/admin/nodes/forecast` |
| Фильтр рекламы и детский режим | `PUT /api/admin/dns-filter` |
| Регионы клиентов | `POST /api/admin/geoip/update` |
| RIPE Atlas — доступность из России | `POST /api/admin/ripe-atlas/run` |
| Уведомления касс | Просмотр |
| Юридические документы | `POST /api/admin/legal/apply` |

## Действия вне административного HTTP API

| Функция | Web | Android | iOS | API | Статус | Тест | Ограничения |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Выбор сохранённого профиля магазина | — | [Хранилище профилей](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/AdminProfiles.kt) | [Смена профиля](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | Локальный выбор | 2/3 | — | Следующий сетевой запрос использует выбранный магазин. |
| Разблокировка сохранённой сессии | — | [BiometricPrompt](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) | [deviceOwnerAuthentication](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift) | Проверка ОС | 2/3 | — | Зависит от настроенных средств разблокировки устройства. |
| Экспорт отображаемых данных в CSV | [Сериализация](../apps/lucy-admin/web/src/csvExport.ts) | — | — | Обработка в браузере | 1/3 | [Сценарий скачивания](../apps/lucy-admin/web/e2e/csv-export.spec.ts) | Выгружаются отображаемые данные. |
| Проверка обновления APK панели | — | [Проверка манифеста](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/update/AppUpdate.kt) | — | Манифест мобильного выпуска | 1/3 | [Проверка источника и версии](../apps/lucy-admin/android/app/src/androidTest/java/shop/remnawave/admin/AdminScreensTest.kt) | Проверяется манифест APK администратора. |

## Проверка интерфейсов

Веб-разделы и их назначение перечислены в [каталоге модулей](ru/new/ADMIN_MODULES.md). Проверки изменяющих обработчиков и наличие снимков разделов сведены в [отчёте панели](ru/new/ADMIN_VERIFICATION.md).

Экраны мобильного обзора, платежей, мониторинга и готовности на фиксированных данных проверяет [тест интерфейса Android](../apps/lucy-admin/android/app/src/androidTest/java/shop/remnawave/admin/AdminScreensTest.kt). Сценарии подтверждения и отправки серверных действий доступны в [Android](../apps/lucy-admin/android/app/src/main/java/shop/remnawave/admin/MainActivity.kt) и [iOS](../apps/lucy-admin/ios/VpnShopAdmin/ContentView.swift). [Проверка серверных карточек](../tests/test_payment_methods.py).

Обновить документ после изменения API или интерфейса можно командой `python scripts/audit/admin_feature_parity.py`. Параметр `--check` сверяет сохранённый документ с исходниками.
