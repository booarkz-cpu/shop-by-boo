# Известные ограничения

Файл собирает `scripts/audit/state_tracking.py` из записей реестра со статусами `BLOCKED_EXTERNAL`, `BLOCKED_SECRETS` и `SOURCE_UNAVAILABLE`.
Более ранний список, не пересобранный из текущего реестра: [ru/new/KNOWN_LIMITATIONS.md](ru/new/KNOWN_LIMITATIONS.md).

| ID | Статус | Что мешает | Доказательство |
| --- | --- | --- | --- |
| `REQ-PAY-0025` | `BLOCKED_SECRETS` | Адаптер CloudPayments есть (карта, СБП, автопродление, возврат). Выбор способа на странице кассы можно увидеть только с тестовым магазином: O7. | `docs/PAYMENT_PROVIDER_INVENTORY.md` |
| `REQ-INFRA-0026` | `BLOCKED_EXTERNAL` | docs/SLO_BASELINE.md записывает решение № 8 (RPO 1 час, RTO 4 часа) и технические пороги оповещений. Проценты доступности и бюджеты задержки не заданы: базовых замеров на рабочем VPS нет (решение № 11). Статус остаётся BLOCKED_EXTERNAL, пока владелец не согласует цели после этих замеров. | `docs/ru/OPERATIONS_MONITORING.md`, `infrastructure/monitoring/prometheus/vpnshop-alerts.yml`, `docs/SLO_BASELINE.md`, `docs/OWNER_DECISIONS.md` |

Требования со статусом `NOT_IMPLEMENTED` перечислены в [дорожной карте](MASTER_ROADMAP.md). Это отсутствие функции, а не внешняя блокировка.
