# Руководства VPN Shop by Corgi Lucy

**Русский** · [English](../en/README.md) · [Українська](../uk/README.md)

Здесь собраны инструкции для владельца магазина. Начните с установки, если у вас новый VPS. Для работающего магазина выберите нужную операцию в таблице.

## Скачать мобильные приложения

В [разделе загрузок](../../README.md#скачать-мобильные-приложения) есть магазин, самостоятельный VPN-клиент и Lucy Admin для Android. Для магазина и Lucy Admin на iOS доступны IPA для подписи и ZIP для симулятора. Рядом с каждым файлом указана его контрольная сумма.

## Задачи владельца

| Задача | С чего начать |
| --- | --- |
| Развернуть магазин и подключить домены | [Установка на VPS](../../README.md#установить-магазин) · [DNS и HTTPS](../wiki/ru/Domains.md) |
| Создать тариф и выдать доступ | [Руководство по запуску](LAUNCH_GUIDE.md) · [Remnawave](../wiki/ru/Remnawave.md) |
| Подключить оплату | [Кассы, Telegram Stars и Tribute](../wiki/ru/Payments.md) · [Проверка перед приёмом платежей](PAYMENTS_LIVE_CHECKLIST.md) |
| Управлять клиентами, подписками и обращениями | [Модули Lucy Admin](modules/README.md) · [Настройки магазина](RUNTIME_SETTINGS_CURRENT.md) |
| Обновить или восстановить магазин | [Обновление и откат](../wiki/ru/Updates.md) · [Полная резервная копия](BACKUP_CURRENT.md) |
| Разобраться со сбоем | [Диагностика](../wiki/ru/Troubleshooting.md) · [Службы и данные](../architecture/README.md) |

## Выпуск и история

Дистрибутив `v28.161.0` использует runtime/API `21.5.1`. Миграции баз данных — `0094_store_subscriptions` для магазина и `0008` для Support Pro. В рабочей ветке ревизии магазина и Support Pro — `0095_incident_lifecycle` и `0009`. [Управление инцидентами](INCIDENT_LIFECYCLE_CURRENT.md). [Заметки v28.161.0](RELEASE_V28_161_0.md) · [Матрица готовности](MATRIX_COMPLETION_21_5_1.md).

[Все инструкции](../../DOCUMENTATION.md) · [История выпусков](../../CHANGELOG.md) · [Предыдущий каталог со ссылками по версиям](https://github.com/booarkz-cpu/shop-by-boo/blob/9d7bd45c41380d47726bf7448111475210282a50/docs/ru/README.md).
