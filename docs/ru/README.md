# Руководства VPN Shop by Corgi Lucy

**Русский** · [English](../en/README.md) · [Українська](../uk/README.md) · [GitHub Wiki](https://github.com/booarkz-cpu/shop-by-boo/wiki/ru-Home)

**[Промежуточный выпуск v29.8.0](RELEASE_V29_8_0.md)** Lucy Admin показывает результат сверки платежей и выдачи доступа. В VPN Shop можно отменить подключение. Подтверждено 303 из 657 требований.

[Архив сервера](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/remnawave_vpn_shop_v29_8_0_full_release.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/remnawave_vpn_shop_v29_8_0_full_release.zip.sha256) · [Коммит fd9754d](https://github.com/booarkz-cpu/shop-by-boo/commit/fd9754df653d81400d2fb587b220054a11c8de1c) · [Реестр принятых требований](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/pass-v29.8.0.json)

SHA-256 · `77a1a4e145e1cccc5d43db0048b6491de585d5f6e0883cefce03b038a3e35db5`

- **Lucy Admin** показывает, сколько платежей проверено и сколько подтверждено. После ошибки загрузки можно обновить список без повторной сверки.
- **VPN Shop** позволяет отменить подключение. В Android-клиенте видны проверка сети и повторное подключение.
- **Для администратора** подготовлена [инструкция восстановления](DISASTER_RECOVERY.md). При переходе с v29.7.0 схема обеих баз сохраняется.

Здесь собраны инструкции для владельца магазина. Начните с установки, если у вас новый VPS. Для работающего магазина выберите нужную операцию в таблице.

<details>
<summary>Предыдущие выпуски</summary>

**[Промежуточный выпуск v29.7.0](RELEASE_V29_7_0.md)** Клиент Android объясняет, зачем нужен доступ к VPN. В кабинете можно повторить загрузку после ошибки. Магазин запоминает уже обработанные нажатия кнопок Telegram. Перед обновлением сохраните копии обеих баз данных.

**[Промежуточный выпуск v29.6.0](RELEASE_V29_6_0.md)** Плитка автовыбора обновляет адрес при смене узла. Lucy Admin показывает выбранный хост. Клиент Android отклоняет повреждённую копию до замены профилей.

**[Промежуточный выпуск v29.5.0](RELEASE_V29_5_0.md)** После объединения аккаунтов можно выбрать основной адрес и отключить отдельный способ входа. Lucy Admin показывает помесячные расходы на внешние сервисы. Схема баз остаётся прежней.

</details>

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

У опубликованного v29.8.0 ревизия магазина `0097_feedback_callback_receipts`, ревизия Support Pro `0009` и версия runtime/API `21.5.1`. [Файлы выпуска](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/v29.8.0) · [Заметки выпуска](RELEASE_V29_8_0.md) · [Матрица готовности](MATRIX_COMPLETION_21_5_1.md).

[Все инструкции](../DOCUMENTATION.md) · [История выпусков](../../CHANGELOG.md) · [Предыдущий каталог со ссылками по версиям](https://github.com/booarkz-cpu/shop-by-boo/blob/4c7b7ac756f49024e94fc541be50b5540b69beb9/docs/ru/README.md).
