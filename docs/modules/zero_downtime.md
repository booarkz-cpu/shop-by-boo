# Обновление backend без простоя

Если основной backend уже запущен, скрипт сначала запускает новый образ в `backend_standby` и ждёт
`200` от `/health/ready`. Механизм включён по умолчанию (`ZERO_DOWNTIME=1`) для этого этапа
`infrastructure/deployment/build-production.sh`. Переход на PostgreSQL 19 останавливает стек.
Перед ним [проверьте тома и копии](../POSTGRES19_MIGRATION_PREFLIGHT.md), отдельно проверьте свободное место и выделите окно обслуживания.

## Как это устроено

| Компонент | Роль |
| --- | --- |
| `backend_standby` в `docker-compose.yml` | Копия сервиса `backend` (`extends`) со своим адресом `BACKEND_STANDBY_INGRESS_IP` (по умолчанию `172.30.84.5`) в сети ingress; профиль `standby`, обычным `up` не запускается |
| `BACKEND_UPSTREAM` у Caddy | Два адреса: backend и standby |
| Сниппет `(backend_lb)` в `infrastructure/reverse-proxy/Caddyfile` | `lb_policy first` (всегда backend, если он жив), активная проверка `/health/live` каждые 3 с, повтор недоставленных запросов до 20 с |
| `scripts/zero-downtime-backend.sh` | Порядок переключения |

```mermaid
sequenceDiagram
    participant C as Caddy
    participant O as backend (старый)
    participant S as backend_standby (новый)
    Note over C,O: трафик идёт в backend
    S->>S: старт, alembic upgrade head
    loop до 240 с
        S-->>S: GET /health/ready
    end
    alt standby не ответил 200
        S->>S: удаляется
        Note over O: до отката старый backend продолжает работу
        O->>O: update.sh останавливает стек для восстановления
    else 200
        O->>O: пересоздаётся на новом образе
        C->>S: пока backend недоступен — запросы в standby
        O-->>O: /health/ready = 200
        C->>O: трафик снова в backend
        S->>S: остановлен и удалён
    end
```

## Гарантии и ограничения

* При ошибке готовности standby основной backend остаётся запущенным до начала отката. Если ошибка
  возникает после замены основного backend, standby обслуживает запросы до отката. Автоматический откат
  `update.sh` останавливает Compose-стек перед восстановлением снимка и базы магазина.
* Caddy предпочитает основной backend и может переключиться на standby. Операции оплаты и списаний
  сохраняют собственные правила повторов и идемпотентности.
* Старт standby применяет миграции на общей базе. Для этого пути проверьте совместимость схемы со старым
  backend. Изменения, требующие остановки старой версии, проводите в окно обслуживания.
* Бот, worker и фронтенды обновляются обычной командой `docker compose up -d`. Резервное копирование
  и восстановление могут остановить процессы записи и другие сервисы.
* Флаг `ZERO_DOWNTIME=0` в окружении `build-production.sh` включает обычный перезапуск backend.

Тесты: `tests/test_zero_downtime_deploy.py` (порядок шагов на поддельном `docker`, сломанный выпуск, отказ нового
backend, конфигурация Caddy и Compose).
