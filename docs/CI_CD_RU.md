> [Опубликованный выпуск и ревизии баз](INDEX.md)

# CI/CD — v21.5.1

GitHub CI проверяет Python/backend с PostgreSQL и миграциями, Support Pro, аудит зависимостей, три web-сборки, настоящий Chromium WebAuthn, Compose/контейнеры с Redis AUTH, Android и iOS. Локальные SQLite-тесты не заменяют PostgreSQL-проверки конкуренции.

Для ночного аудита и проверки обновления Android смотрите время назначения runner и результат задания. [Расписание и выполненные проверки](AUTONOMOUS_AUDIT.md#плановые-запуски-и-фактическое-выполнение).

## Выпуск и каналы приложений

| Процесс | Что проверить |
| --- | --- |
| [Publish GitHub release](../.github/workflows/publish-release.yml) | Успешные CI и Docker на точном SHA текущего `main`. Для нового тега нужны пять новых уникальных PASS без потерь и приёмка проверенного дерева и пары тегов. Архив исходников, SHA-256, манифест и SBOM публикуются по новому тегу. |
| [Mobile packages](../.github/workflows/mobile-release.yml) | Запускается вручную, при каждом push в `main` и на PR с изменениями по фильтру `paths`, включая `apps/**` и `packages/**`. На PR проверяет сборки без ключей подписи. На `main` проверяйте артефакты и фактические `android-status.txt` и `ios-status.txt`. |
| [Build mobile apps for a release](../.github/workflows/build-mobile.yml) | Добавляет пакеты к выпуску по тегу и коммиту. Если автоматический запуск относится к коммиту без собственного выпуска, этапы сборки пропускаются. |
| [Publish mobile updates](../.github/workflows/mobile-channel.yml) | По результатам Mobile packages, CI и Docker на точном текущем `main` проверяет версии и подписи Android и публикует новые мобильные каналы, когда версии изменились. |
| [Promote verified distribution](../.github/workflows/promote-distribution.yml) | Сверяет публичные вложения, включая SHA-256, итоговый статус поставки и подписи APK. После проверки назначает выпуск GitHub Latest. |

У завершённого сборочного процесса проверьте SHA, номер попытки, результаты заданий и вложения. Подписанный Android-пакет, IPA без подписи, архив для симулятора и проверка на физическом устройстве дают разные результаты приёмки. Статус `blocked_missing_apple_identity` означает, что Apple-подпись для поставки отсутствует.

Процесс [Corgi Lusi Docker](../.github/workflows/docker.yml) публикует пять образов — backend, bot, admin, cabinet и miniapp. Для стабильной версии используется тег `latest`, для предварительной сборки из `main` — `preview`. Чтобы точно воспроизвести сборку, сохраните digest нужного образа.

Production Deploy можно запустить вручную с точным опубликованным `release_tag`. Нужны environment `production` и secrets `DEPLOY_HOST`, `DEPLOY_USER`, `DEPLOY_SSH_KEY`, `DEPLOY_PATH`, при необходимости `DEPLOY_PORT`. При автоматическом вызове после перевода выпуска в Latest нужны `AUTO_DEPLOY=true` и `production_ready=true`. Если секретов для SSH нет, автоматический шаг пропускает отправку. Сверьте фактическую версию на сервере. [Обновление](ru/WORKSPACE_UPGRADE.md) · [Резервное копирование](ru/BACKUP_CURRENT.md).

Перегенерация API-каталога: `PYTHONPATH=services/backend python scripts/generate-api-docs.py`. Проверка актуальности: добавьте `--check`. Регистр текущих руководств: [docs/current-guides.json](current-guides.json). [Основная документация](DOCUMENTATION.md).
