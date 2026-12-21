# <img width="32" height="32" alt="" src="apps/vpn-shop/android/app/src/main/res/mipmap-xhdpi/ic_launcher.png"> VPN Shop by Corgi Lucy

**Русский** · [English](README.en.md) · [Українська](README.uk.md)

**[Промежуточный выпуск v29.8.0](docs/ru/RELEASE_V29_8_0.md)** Lucy Admin показывает результат сверки платежей и выдачи доступа. В VPN Shop можно отменить подключение. Подтверждено 303 из 657 требований.

[Архив сервера](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/remnawave_vpn_shop_v29_8_0_full_release.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/remnawave_vpn_shop_v29_8_0_full_release.zip.sha256) · [Коммит fd9754d](https://github.com/booarkz-cpu/shop-by-boo/commit/fd9754df653d81400d2fb587b220054a11c8de1c) · [Реестр принятых требований](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/pass-v29.8.0.json)

SHA-256 · `77a1a4e145e1cccc5d43db0048b6491de585d5f6e0883cefce03b038a3e35db5`

**[Что меняется в v29.9.0](docs/ru/RELEASE_V29_9_0.md)**

- **Кабинет и Mini App** подбирают заголовок под ширину экрана и язык. Своё название магазина можно оставить без изменений.
- **Оплата через ЮKassa** сопровождается подсказкой о СБП и картах «Мир» только после [подтверждения способов оплаты](docs/BRAND_COPY.md). Подсказка по умолчанию скрыта.
- **Обновление с v29.8.0** не требует миграции баз данных.

- **Lucy Admin** показывает, сколько платежей проверено и сколько подтверждено. После ошибки загрузки можно обновить список без повторной сверки.
- **VPN Shop** позволяет отменить подключение. В Android-клиенте видны проверка сети и повторное подключение.
- **Для администратора** подготовлена [инструкция восстановления](docs/ru/DISASTER_RECOVERY.md). При переходе с v29.7.0 схема обеих баз сохраняется.

Магазин VPN-подписок на базе Remnawave. Клиент покупает доступ в Telegram, на сайте или в приложении. Владелец управляет магазином через Lucy Admin.

**[Приложения](#скачать-мобильные-приложения)** · [Установка](#установить-магазин) · [Восстановление](#обновление-и-восстановление) · [Интерфейсы](#интерфейсы)

| Задача | Выпуск |
| --- | --- |
| Установить магазин на сервер | [Дистрибутив v29.8.0](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/v29.8.0) |
| Купить подписку в VPN Shop или управлять магазином через Lucy Admin | [Мобильные приложения 3.9.6](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.6-3960-client-v1.10.7-1107) |
| Подключиться по готовой ссылке на Android | [Корги Люси: клиент 1.10.7](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/client-v1.10.7) |

Изменения из `main` попадают в дистрибутив после приёмки и публикации нового тега. [Условия выпуска](docs/RELEASE_READINESS.md)

<details>
<summary>Предыдущие выпуски</summary>

**[Промежуточный выпуск v29.7.0](docs/ru/RELEASE_V29_7_0.md)** Клиент Android объясняет, зачем нужен доступ к VPN. В кабинете можно повторить загрузку после ошибки. Магазин запоминает уже обработанные нажатия кнопок Telegram. Перед обновлением сохраните копии обеих баз данных.

**[Промежуточный выпуск v29.6.0](docs/ru/RELEASE_V29_6_0.md)** Плитка автовыбора обновляет адрес при смене узла. Lucy Admin показывает выбранный хост. Клиент Android отклоняет повреждённую копию до замены профилей.

**[Промежуточный выпуск v29.5.0](docs/ru/RELEASE_V29_5_0.md)** После объединения аккаунтов можно выбрать основной адрес и отключить отдельный способ входа. Lucy Admin показывает помесячные расходы на внешние сервисы. Схема баз остаётся прежней.

**Партнёрский кабинет в v29.3.0.** После отправки заявки на выплату партнёр видит подтверждение, даже если баланс временно недоступен. Баланс можно обновить без повторной заявки. История начислений и выплат использует выбранный язык кабинета. [Изменения партнёрского кабинета](docs/RELEASE_READINESS.md#partner-dashboard)

**Что изменилось в v29.2.0.** В Lucy Admin оператор может провести инцидент от обнаружения до разбора причин и увидеть историю действий. Каталог связывает административные операции с правами и интерфейсами. Перед переключением канала обновлений проверяются файлы дистрибутива и трёх мобильных приложений. [Изменения, миграция и откат](docs/ru/RELEASE_V29_2_0.md)

</details>

## Скачать мобильные приложения

**[Скачать приложения для Android и iOS](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.6-3960-client-v1.10.7-1107)**

Магазин и Lucy Admin 3.9.6 (3960), отдельный VPN-клиент 1.10.7 (1107). Рядом с каждым файлом есть контрольная сумма SHA-256.

### Android

| Что вы хотите сделать | Загрузка |
| --- | --- |
| **Магазин** · выбрать тариф, продлить подписку и подключиться | [Скачать APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-android.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-android.apk.sha256) |
| **Корги Люси: клиент** · подключиться по уже имеющейся ссылке на подписку | [Скачать APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-client.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-client.apk.sha256) |
| **Lucy Admin** · управлять собственным магазином | [Скачать APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-android-admin.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-android-admin.apk.sha256) |

Подписанные APK для Android 8.0 и новее. Ссылки ведут на текущий мобильный выпуск `mobile-v3.9.6-3960-client-v1.10.7-1107`.

Откройте скачанный APK на телефоне и подтвердите установку. На компьютере с Linux можно проверить файл в папке загрузки, например командой `sha256sum -c corgi-lusi-client.apk.sha256`.

Уже установленные магазин, Lucy Admin и клиент сравнивают свой versionCode с манифестом на GitHub и ставят эту сборку сами. Удалять приложение не нужно. Android может запросить подтверждение установки.

### iOS

В [мобильном выпуске 3.9.6](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.6-3960-client-v1.10.7-1107) опубликованы две сборки каждого приложения. Файлы IPA для iPhone и iPad опубликованы **без подписи**. Для установки нужны iOS или iPadOS 16.0 и новее, подпись Apple и подходящий профиль подготовки. ZIP содержит приложение для симулятора Xcode на Mac.

| Приложение | Файлы |
| --- | --- |
| **Магазин** | [IPA для устройства](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_user_3_9_6_unsigned.ipa) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_user_3_9_6_unsigned.ipa.sha256)<br>[ZIP симулятора](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_user_3_9_6_simulator.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_user_3_9_6_simulator.zip.sha256) |
| **Lucy Admin** | [IPA для устройства](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_admin_3_9_6_unsigned.ipa) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_admin_3_9_6_unsigned.ipa.sha256)<br>[ZIP симулятора](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_admin_3_9_6_simulator.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_admin_3_9_6_simulator.zip.sha256) |

На iPhone также можно открыть личный кабинет в Safari по адресу своего магазина. [Мобильные приложения](docs/wiki/ru/Mobile.md) · [Сведения о подписи выпуска](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/mobile-channel.json).

## Установить магазин

Подготовьте VPS с Ubuntu 24.04 или Debian 12 и доступом root. Для сборки всех образов ориентир — 4 vCPU, 8 ГБ памяти и 40 ГБ диска. Направьте DNS-записи выбранных имён на сервер. Установщик предлагает `api`, `admin`, `app`, `cabinet` и `support`. Для HTTPS нужны доступные извне TCP-порты 80 и 443. [Подготовка DNS](docs/wiki/ru/Domains.md).

### Первый вход по SSH

Подключитесь из терминала к своему VPS, подставив его IP. С телефона Android подойдёт Termux с пакетом `openssh`. [Управление сервером через Termux](docs/ru/new/TERMUX_GUIDE.md).

```bash
ssh root@203.0.113.10
```

При первом подключении проверьте ключ. Откройте консоль этого VPS в личном кабинете хостинга и выведите отпечатки ключей.

```bash
for key in /etc/ssh/ssh_host_*_key.pub; do
  ssh-keygen -l -E sha256 -f "$key"
done
```

Сравните отпечаток SHA256 для того же типа ключа с показанным в SSH. При совпадении введите `yes`. При расхождении нажмите Ctrl+C и проверьте адрес и ключ в консоли хостинга.

### Установка стабильного выпуска

Выполните на VPS от root. Установщик подготовит Docker Compose, запросит домены и параметры доступа, затем выведет адрес и данные для первого входа.

Скопируйте обе строки. Без переменной `BRANCH` установщик из тега v29.8.0 выберет предыдущий выпуск v29.7.0.

```bash
curl -fsSL https://raw.githubusercontent.com/booarkz-cpu/shop-by-boo/v29.8.0/install.sh -o /root/shop-install.sh &&
  BRANCH=v29.8.0 bash /root/shop-install.sh
```

Проверьте установку. Диагностика обращается к API и проверяет ответы админки, Mini App и кабинета.

```bash
cd /opt/vpn-shop && bash scripts/doctor.sh
```

Войдите в Lucy Admin по выведенному адресу, включите двухфакторную аутентификацию и создайте тариф. Для выдачи доступа подключите панель Remnawave и выберите Internal Squad. Для приёма оплаты укажите параметры выбранного провайдера и адрес уведомлений. [Установка](docs/wiki/ru/Installation.md) · [Remnawave](docs/wiki/ru/Remnawave.md) · [Платежи](docs/wiki/ru/Payments.md).

## Обновление и восстановление

**Перед обновлением** выделите окно обслуживания. На стандартной установке следующая команда создаёт зашифрованную полную копию. На время копирования скрипт приостанавливает службы записи.

```bash
cd /opt/vpn-shop && sudo bash scripts/backup.sh
```

На Android откройте вторую сессию Termux. В ней выполните `pkg install openssh coreutils`. Для установки и обновления команды вводятся на VPS через SSH. Для копирования архива команды ниже выполняются на телефоне. Замените IP адресом VPS, а `shop-TIMESTAMP-RANDOM.vpb` — точным именем файла из вывода `backup.sh`. Пример использует стандартный каталог копий на сервере.

```bash
server=203.0.113.10
bundle=shop-TIMESTAMP-RANDOM.vpb
(
  set -eu
  umask 077
  destination=$(mktemp -d "$HOME/shop-backup.XXXXXXXX")
  cd "$destination"
  scp "root@$server:/var/backups/vpn-shop/$bundle" .
  scp "root@$server:/var/backups/vpn-shop/$bundle.sha256" .
  LC_ALL=C sha256sum -c -- "$bundle.sha256"
  printf '%s\n' "$destination/$bundle"
)
```

Проверка выводит имя архива с отметкой `OK`, затем полный путь к копии в домашнем каталоге Termux. Если команда завершилась ошибкой, сохраните исходные файлы на VPS, проверьте имя и повторите копирование. Храните пароль отдельно. Запишите тег и полный коммит установки либо SHA-256 установочного архива. Затем на VPS запустите обновление до выбранного опубликованного тега.

```bash
cd /opt/vpn-shop && sudo env RELEASE_TAG=v29.8.0 bash scripts/update-from-github.sh
```

**Для восстановления** подготовьте отдельный сервер той же версии с пустыми томами. Сверьте SHA-256, расшифруйте копию, проверьте манифест, восстановите окружение, базы магазина и подключённого Support Pro, затем файлы. Перед переключением трафика проверьте подписки, вложения, вход администратора и `doctor.sh`. [Команды восстановления](docs/ru/BACKUP_CURRENT.md) · [Резервные копии](docs/wiki/ru/Backup.md) · [Обновление и откат](docs/wiki/ru/Updates.md).

## Интерфейсы

| Кабинет покупателя | Lucy Admin |
| --- | --- |
| ![Личный кабинет с обзором подписки](screenshots/storefront_user/03_overview.png) | ![Главная страница админки с показателями магазина](screenshots/admin_panel/02_dashboard.png) |
| Подписка, устройства и платежи | Продажи, клиенты и обращения |

[Подключение с iPhone](docs/screenshots/cabinet/ios-connection.png) · [Выбор языка в Lucy Admin](docs/screenshots/admin/language-menu.png) · [Подсказка при входе](docs/screenshots/admin/login-field-help.png).

Снимки веб-интерфейсов сделаны на демонстрационных данных. [Галерея с подписями](screenshots/README.md) · [Экраны Android-клиента](screenshots/client).

## Устройство магазина

В стандартной установке Caddy принимает HTTPS и направляет запросы в API и веб-приложения. Магазин хранит заказы и подписки в PostgreSQL, использует Redis для кеша и блокировок и обращается к API Remnawave, чтобы выдать или продлить доступ.

## Работа магазина после установки

| Ситуация | С чего начать |
| --- | --- |
| Нужно проверить приём платежей | Создайте тестовый заказ на отдельном стенде. Сверьте его состояние в кабинете. [Проверка без денег](docs/wiki/ru/Payments.md#проверка-без-денег) |
| Платёж прошёл, а доступ не появился | Откройте заказ в Lucy Admin и сравните состояние оплаты с состоянием выдачи подписки. Затем проверьте связь магазина с панелью. [Диагностика подписок](docs/wiki/ru/Troubleshooting.md#подписка-не-создаётся) · [Remnawave](docs/wiki/ru/Remnawave.md) |
| Клиенты жалуются на один сервер | Найдите узел в Lucy Admin, проверьте его состояние и длительность простоя. Для обращения в поддержку запишите имя узла и время сбоя. [Мониторинг нод](docs/wiki/ru/Remnawave.md#состояние-узла) |
| Действие администратора вернуло `403` | Проверьте роль и разрешение на это действие. Если вход вызывает сомнения, откройте историю безопасности. [Права доступа](docs/wiki/ru/Admin.md#как-устроен-доступ) · [Безопасность](docs/wiki/ru/Security.md) |
| Не открывается кабинет или административная панель | Запустите `bash scripts/doctor.sh` из каталога установки и найдите в руководстве службу, для которой проверка вернула ошибку. [Диагностика](docs/wiki/ru/Troubleshooting.md#сервисы) |
| Нужна инструкция по другой задаче | Откройте [русскую Wiki](https://github.com/booarkz-cpu/shop-by-boo/wiki/ru-Home) ([копия в репозитории](docs/wiki/ru/Home.md)) и выберите нужный раздел. |

## Версии и документация

| Продукт | Опубликованный v29.8.0 | Исходный код main |
| --- | --- | --- |
| Магазин и Lucy Admin · Android и iOS | 3.9.6 | 3.9.7 |
| VPN-клиент · Android | 1.10.7 | 1.10.8 |
| Backend · Python / PostgreSQL | 3.15 / 19.0 | 3.15 / 19.0 |
| VPN Shop · Alembic | `0097_feedback_callback_receipts` | `0097_feedback_callback_receipts` |
| Support Pro · Alembic | `0009` | `0009` |

Версия runtime/API — `21.5.1`. В дистрибутиве v29.1.0 ревизия базы магазина — `0094_store_subscriptions`. В выпуске v29.8.0 схема магазина — `0097_feedback_callback_receipts`. Для скачивания доступны магазин и Lucy Admin 3.9.6 (3960) и клиент 1.10.7 (1107). Их манифесты автообновления относятся к тегу `mobile-v3.9.6-3960-client-v1.10.7-1107`. [Манифест выпуска](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/remnawave_vpn_shop_v29_8_0_full_release_manifest.json) · [История изменений](CHANGELOG.md) · [Предыдущая редакция README](https://github.com/booarkz-cpu/shop-by-boo/blob/4c7b7ac756f49024e94fc541be50b5540b69beb9/README.md).

| Задача | Материалы |
| --- | --- |
| Разобраться в системе | [Архитектура](docs/architecture/README.md) · [Службы Docker, сети и тома](docs/architecture/CONTAINER_DIAGRAM.md) |
| Настроить обслуживание клиентов | [Telegram и Mini App](docs/wiki/ru/Telegram.md) · [Админ-панель](docs/wiki/ru/Admin.md) |
| Найти причину сбоя или проверить защиту | [Диагностика](docs/wiki/ru/Troubleshooting.md) · [Безопасность](docs/wiki/ru/Security.md) · [Сообщить об уязвимости](docs/SECURITY.md) |
| Проверить готовность и найти инструкцию | [Критерии готовности](docs/ru/MATRIX_COMPLETION_21_5_1.md) · [Каталог документации](docs/DOCUMENTATION.md) |

Условия использования и распространения определяет [Corgi Lusi VPN Shop Source License 2.9](LICENSE). [Сторонние компоненты и лицензии](docs/THIRD_PARTY_NOTICES.md).

Код и документация опубликованы для изучения и демонстрации. За безопасность сервера, данные клиентов и соблюдение местных законов отвечает оператор.
