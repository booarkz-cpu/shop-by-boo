# Руководства VPN Shop by Corgi Lucy

**Русский** · [English](../en/README.md) · [Українська](../uk/README.md)

**[Промежуточный выпуск v29.6.0](RELEASE_V29_6_0.md)** Плитка автовыбора обновляет адрес при смене узла. Lucy Admin показывает выбранный хост. Клиент Android отклоняет повреждённую копию до замены профилей.

[Архив сервера](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.6.0/remnawave_vpn_shop_v29_6_0_full_release.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.6.0/remnawave_vpn_shop_v29_6_0_full_release.zip.sha256) · [Коммит b67b970](https://github.com/booarkz-cpu/shop-by-boo/commit/b67b97061c95622b581820c4cce21eca152118e1)

Кандидат исходников [v29.7.0](RELEASE_V29_7_0.md) добавляет объяснение разрешения Android VPN, улучшает восстановление экранов и проверяет Android-пакеты по SBOM. Версия клиента в исходниках кандидата — 1.10.6 (1106).

**[Промежуточный выпуск v29.5.0](RELEASE_V29_5_0.md)** После объединения аккаунтов можно выбрать основной адрес и отключить отдельный способ входа. Lucy Admin показывает помесячные расходы на внешние сервисы. Схема баз остаётся прежней.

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

У опубликованного v29.6.0 ревизия магазина `0096_account_push_preferences`, ревизия Support Pro `0009` и версия runtime/API `21.5.1`. В исходниках main ревизия магазина `0097_feedback_callback_receipts`. [Файлы выпуска](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/v29.6.0) · [Заметки выпуска](RELEASE_V29_6_0.md) · [Матрица готовности](MATRIX_COMPLETION_21_5_1.md).

[Все инструкции](../DOCUMENTATION.md) · [История выпусков](../../CHANGELOG.md) · [Предыдущий каталог со ссылками по версиям](https://github.com/booarkz-cpu/shop-by-boo/blob/923e5ab4eb7c57bfb4ee5dd9b1169df6246874c9/docs/ru/README.md).
