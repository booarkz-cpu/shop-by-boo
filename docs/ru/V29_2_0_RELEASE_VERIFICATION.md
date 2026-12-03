# Проверка опубликованного Corgi Lusi v29.2.0

3 декабря 2026 года GitHub переключил канал Latest на v29.2.0. Скачаны и проверены все 35 файлов выпуска. На отдельном тестовом VPS с Ubuntu 24.04 также проверена работа опубликованного backend с PostgreSQL и Redis. Коммит выпуска — `09703eca2b3bf807f8884d5c580a7d634dbf6104`. По сравнению с v29.1.0 в реестре добавлены пять требований со статусом `PASS`, всего принято 236 из 657. [Тег и файлы](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/v29.2.0) · [Коммит](https://github.com/booarkz-cpu/shop-by-boo/commit/09703eca2b3bf807f8884d5c580a7d634dbf6104) · [CI](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/47133396265)

## Архив и состав поставки

| Проверка | Результат |
| --- | --- |
| Первые девять файлов тега, включая клиентский APK | С VPS скачаны 206 850 082 байта. Для каждого файла проверены размер и SHA-256 из GitHub, для файлов с отдельной контрольной суммой проверено также её содержимое |
| Полный комплект после мобильной сборки | Скачаны все 35 файлов, 660 616 997 байт. Размер и SHA-256 каждого файла совпали с метаданными GitHub. Во всех 13 файлах `.sha256` также совпали имя и контрольная сумма соответствующего пакета |
| ZIP исходного дистрибутива | 41 315 133 байта, SHA-256 `12fe111006449e0dd4802fe17425d78fec69a5da457586db1ceda85135d822dd`. CRC совпали у всех 2 648 записей |
| Манифест поставки | Имя ZIP, SHA-256, тег, коммит, размер и SHA-256 SBOM сверены с загруженными файлами |
| Состав программного обеспечения | CycloneDX 1.7, 307 компонентов верхнего уровня и 423 вложенных, всего 730. В разделе `dependencies` — 683 записи. [Данные и команды проверки](../SBOM_AND_LICENSES.md#где-взять-sbom-конкретной-версии) |

Архив, собранный заново штатным упаковщиком из коммита тега, побайтно совпал с опубликованным ZIP. GitHub CLI 2.106.0 подтвердил аттестацию происхождения SLSA v1 по Sigstore для этого файла, репозитория, процесса `publish-release.yml`, основной ветки и точного коммита. Применена проверка `--deny-self-hosted-runners`. Время записи Rekor — 3 декабря, 18:33:28 МСК. В отдельном манифесте дистрибутива значения `signed`, `production_ready` и `production_e2e_verified` остаются `false`. [Запуск сборки и аттестации](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/47139456471/attempts/2)

## Проверка API и миграций

Для испытания использовались одноразовые базы и образ backend для Linux amd64 с digest `sha256:92fcf7ec7b2cba2b2b2637a045b086a7e77ee275b21513a7bd3096fc4bed790c`. Ревизия в метаданных образа совпала с коммитом тега. API работал от UID 10001. После проверки процессы остановлены и временные данные удалены. [Сборка образов](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/47133396575)

| Проверка на VPS | Результат |
| --- | --- |
| База магазина | PostgreSQL 19.0. Выполнена миграция с `0094_store_subscriptions` на `0095_incident_workflow`, создана таблица `incident_activity` |
| Redis | 8.12.0, запрос `PING` вернул `PONG` |
| Живой HTTP на loopback | `/health/live`, `/health` и `/health/ready` вернули HTTP 200. В ответе готовности указаны `database=true`, `redis=true`, `version=21.5.1`, `worker_role=api` |
| Доступ к панели | `GET /api/admin/v41/incidents` без учётных данных вернул HTTP 401 |
| Тесты из опубликованного ZIP | CPython 3.15.2, SQLite. Прошли пять сценариев центра инцидентов. Три варианта для одновременных транзакций требуют PostgreSQL |

В отдельном прогоне на PostgreSQL 19.0 прошли все восемь сценариев центра инцидентов. Проверены права оператора, шесть этапов работы с инцидентом, сохранность исторических дат, ответы при конфликте версий и запрет отката миграции после записи истории. Результаты относятся к тестовым данным. [Сценарии и ожидаемые результаты](../../tests/test_incident_workflow.py)

## Мобильная публикация

Третья попытка релизной сборки завершила задания Android, iOS и загрузку пакетов в v29.2.0. В дистрибутив вошли магазин, Lucy Admin и самостоятельный клиент для Android. Для магазина и Lucy Admin также опубликованы неподписанные IPA для устройств Apple и ZIP для симулятора. Статус iOS в `mobile-production-status.json` — `blocked_missing_apple_identity`. [Релизная сборка, попытка 3](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/47139999719/attempts/3)

| Android-приложение | Версия и versionCode | Публичный манифест канала Latest |
| --- | --- | --- |
| Магазин | 3.9.4 (3940) | [corgi-lusi-android.json](https://github.com/booarkz-cpu/shop-by-boo/releases/latest/download/corgi-lusi-android.json) |
| Lucy Admin | 3.9.4 (3940) | [corgi-lusi-android-admin.json](https://github.com/booarkz-cpu/shop-by-boo/releases/latest/download/corgi-lusi-android-admin.json) |
| Корги Люси: клиент | 1.10.4 (1104) | [corgi-lusi-client.json](https://github.com/booarkz-cpu/shop-by-boo/releases/latest/download/corgi-lusi-client.json) |

У всех трёх публичных APK и двух дополнительных файлов APK с версией в имени `apksigner` 35.0.2 подтвердил APK Signature Scheme v2 и одного подписанта. SHA-256 сертификата каждого файла — `e76aeefbf85f5ab670b587922006e79dbc75d2090f376090a998de083fc3701f`. Он совпал с закреплённым в репозитории отпечатком. [Сертификат Android](../../mobile/android-signing-cert.sha256)

В 19:38 МСК GitHub API вернул v29.2.0 как Latest. Все три манифеста по адресам из таблицы побайтно совпали с файлами тега v29.2.0. Имя и SHA-256 каждого APK сверены с его манифестом. В отдельной ветке `mobile-updates`, к которой обращаются текущие Android-приложения, все три манифеста вели к мобильному выпуску `mobile-v3.9.4-3940-client-v1.10.4-1104`. Каждый APK по этим адресам скачан и совпал с SHA-256 своего манифеста. [Продвижение v29.2.0](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/47152490109/job/144417443758) · [Мобильный выпуск](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.4-3940-client-v1.10.4-1104)

## Развёртывание на рабочем сервере

После переключения Latest процесс развёртывания проверил параметры подключения. В окружении `production` отсутствовали `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY` и `DEPLOY_PATH`. GitHub Actions пропустил шаг установки с резервной копией и проверкой состояния. Версия на рабочем сервере и результат работы его собственного агента обновлений остаются неподтверждёнными. API и миграции проверялись на отдельном тестовом VPS. [Журнал развёртывания](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/47152490109/job/144417897972)
