# Обновление дистрибутива до v29.7.0

При переходе с v29.6.0 на v29.7.0 магазин переходит с `0096_account_push_preferences` на `0097_feedback_callback_receipts`. Версия runtime/API остаётся `21.5.1`, ревизия Support Pro — `0009`. Новая таблица хранит подтверждения обработанных нажатий кнопок Telegram. При [откате схемы](RELEASE_V29_7_0.md#откат) эти записи удаляются.

Перед обновлением сохраните полную копию обеих баз, конфигурации и файлов. Проверьте восстановление на отдельном стенде. Для более ранних установок изучите [историю миграций и ограничения отката](WORKSPACE_UPGRADE.md#границы-миграций-и-откат) и [условия перехода на PostgreSQL 19](../POSTGRES19_MIGRATION_PREFLIGHT.md).

## Новая установка

```bash
git clone --branch v29.7.0 https://github.com/booarkz-cpu/shop-by-boo.git
cd shop-by-boo
sudo bash infrastructure/deployment/install-vps.sh
```

Настройка DNS, Docker и секретов: [DEPLOYMENT_CURRENT.md](DEPLOYMENT_CURRENT.md).

## Первое обновление существующего сервера

Старый загрузчик сравнивает только API-версию, поэтому не распознаёт дистрибутив с прежним API. Сначала сделайте проверенную резервную копию обеих БД, конфигураций и загруженных файлов: [WORKSPACE_UPGRADE.md](WORKSPACE_UPGRADE.md). `scripts/update.sh` также создаёт предобновляющий снимок и выполняет rollback при ошибке; внешний backup нужен для независимого восстановления.

В root-сессии SSH/Termius выполните команды ниже. Если каталог отличается от `/opt/vpn-shop`, измените `shop_dir`. Скрипт скачивается по фиксированному HTTPS-тегу; затем проверяет SHA-256 архива, манифест, API-версию и коммит тега до запуска обновления.

```bash
set -euo pipefail
shop_dir=/opt/vpn-shop
upgrade_stage=$(mktemp -d)
upgrade_checker=$(mktemp)
trap 'rm -rf -- "$upgrade_stage"; rm -f -- "$upgrade_checker"' EXIT
curl --fail --show-error --silent --proto '=https' --max-time 60 \
  https://raw.githubusercontent.com/booarkz-cpu/shop-by-boo/v29.7.0/scripts/github_release_fetch.py \
  -o "$upgrade_checker"
RELEASE_TAG=v29.7.0 python3 "$upgrade_checker" "$shop_dir" "$upgrade_stage"
if [ -f "$upgrade_stage/services/backend/app/main.py" ]; then
  APP_DIR="$shop_dir" UPDATE_STAGE="$upgrade_stage" bash "$shop_dir/scripts/update.sh"
fi
APP_DIR="$shop_dir" bash "$shop_dir/scripts/doctor.sh"
```

Загрузчик отказывается применять draft/prerelease, более старую версию, архив с небезопасными путями, неправильной суммой или несовпадающим коммитом. При уже установленном `v29.7.0` он завершится без применения файлов. Не удаляйте `.env`, `support-pro/.env`, volumes и backups.

## Последующие обновления

После первого обновления установленный загрузчик знает тег дистрибутива:

```bash
sudo env APP_DIR=/opt/vpn-shop RELEASE_TAG=v29.7.0 \
  bash /opt/vpn-shop/scripts/update-from-github.sh
```

Без `RELEASE_TAG` выбирается последний стабильный GitHub Release. Обновление отдельного сервиса поддержки описано в [services/support-pro/UPGRADE.md](../../services/support-pro/UPGRADE.md).

## Проверка после обновления

```bash
cd /opt/vpn-shop
docker compose ps
bash scripts/doctor.sh
docker compose exec -T backend alembic current
docker compose logs --tail=100 backend bot worker
```

Проверьте вход, светлую/тёмную тему, язык, подсказки с телефона, сохранение тарифа и страницы. Откройте [настройки без перезапуска](RUNTIME_SETTINGS_CURRENT.md), сверьте количество доступных параметров с реестром настроек и выполните на стенде apply/rollback безопасного значения. На тестовых профилях выполните [проверку account merge](ACCOUNT_MERGE_CURRENT.md), затем [инфраструктурные проверки](INFRASTRUCTURE_CHECKS_CURRENT.md). Ответ health/API `21.5.1` и ревизия магазина `0097_feedback_callback_receipts` ожидаемы для этого дистрибутива. Проверка UI и CI не подтверждает реальные платежи или доступность VPN-узлов на вашем сервере.

После первой runtime-ревизии downgrade `0064_runtime_settings` блокируется, чтобы не потерять audit и снимки отката. После первого успешного объединения также блокируется downgrade `0063_account_merge`. Используйте исправление вперёд либо согласованное восстановление backup.
