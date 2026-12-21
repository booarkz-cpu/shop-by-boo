# <img width="32" height="32" alt="" src="apps/vpn-shop/android/app/src/main/res/mipmap-xhdpi/ic_launcher.png"> VPN Shop by Corgi Lucy

[Русский](README.md) · [English](README.en.md) · **Українська**

**[Проміжний випуск v29.8.0](docs/ru/RELEASE_V29_8_0.md)** Lucy Admin показує результати звірки платежів і надання доступу. У VPN Shop можна скасувати підключення. Підтверджено 303 із 657 вимог.

[Архів сервера](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/remnawave_vpn_shop_v29_8_0_full_release.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/remnawave_vpn_shop_v29_8_0_full_release.zip.sha256) · [Коміт fd9754d](https://github.com/booarkz-cpu/shop-by-boo/commit/fd9754df653d81400d2fb587b220054a11c8de1c) · [Реєстр прийнятих вимог](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/pass-v29.8.0.json)

SHA-256 · `77a1a4e145e1cccc5d43db0048b6491de585d5f6e0883cefce03b038a3e35db5`

**[Що змінюється у v29.9.0](docs/ru/RELEASE_V29_9_0.md)**

- **Кабінет і Mini App** добирають заголовок за шириною екрана та мовою. Власна назва магазину зберігається.
- **Оплата через ЮKassa** супроводжується підказкою про СБП і картки «Мир» лише після [підтвердження способів оплати](docs/BRAND_COPY.md). За замовчуванням підказку приховано.
- **Оновлення з v29.8.0** не потребує міграції баз даних.

- **Lucy Admin** показує кількість відібраних і підтверджених платежів. Якщо таблиця не завантажилася, оновіть її без повторної звірки.
- **VPN Shop** дає змогу скасувати підключення. Клієнт Android показує перевірку мережі та повторне підключення.
- **Для адміністратора** підготовлено [інструкцію з відновлення російською](docs/ru/DISASTER_RECOVERY.md). Схеми обох баз залишаються такими, як у v29.7.0.

Магазин VPN-підписок на базі Remnawave. Клієнти купують доступ у Telegram, на сайті чи в застосунку. Власник керує магазином через Lucy Admin.

**[Застосунки](#завантажити-мобільні-застосунки)** · [Встановлення](#встановити-магазин) · [Відновлення](#оновлення-й-відновлення) · [Інтерфейси](#інтерфейси)

| Завдання | Випуск |
| --- | --- |
| Установити магазин на сервер | [Дистрибутив v29.8.0](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/v29.8.0) |
| Придбати підписку у VPN Shop або керувати магазином через Lucy Admin | [Мобільні застосунки 3.9.6](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.6-3960-client-v1.10.7-1107) |
| Під’єднатися на Android за наявним посиланням на підписку | [Коргі Люсі: клієнт 1.10.7](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/client-v1.10.7) |

Зміни з `main` потрапляють до дистрибутива після приймання та публікації нового тегу. [Умови випуску](docs/RELEASE_READINESS.md)

<details>
<summary>Попередні випуски</summary>

**[Проміжний випуск v29.7.0](docs/ru/RELEASE_V29_7_0.md)** Клієнт Android пояснює, навіщо потрібен дозвіл на VPN. У кабінеті можна повторити завантаження після помилки. Магазин запам’ятовує оброблені натискання кнопок Telegram. Перед оновленням збережіть резервні копії обох баз даних.

**[Проміжний випуск v29.6.0](docs/ru/RELEASE_V29_6_0.md)** Плитка автоматичного вибору оновлює адресу після зміни вузла. Lucy Admin показує вибраний хост. Клієнт Android відхиляє пошкоджену копію до заміни профілів.

**[Проміжний випуск v29.5.0](docs/ru/RELEASE_V29_5_0.md)** Після об’єднання облікових записів можна вибрати основну адресу й від’єднати окремий спосіб входу. Lucy Admin показує щомісячні витрати на зовнішні сервіси. Схема баз даних залишається без змін.

**Партнерський кабінет у v29.3.0.** Після подання заявки на виплату партнер бачить підтвердження, навіть якщо баланс тимчасово недоступний. Баланс можна оновити без повторного подання заявки. Історія нарахувань і виплат відображається вибраною мовою кабінету. [Зміни в партнерському кабінеті (російською)](docs/RELEASE_READINESS.md#partner-dashboard)

**Що змінилося у v29.2.0.** У Lucy Admin оператор може провести інцидент від виявлення до розбору причин і переглянути історію дій. Каталог пов’язує адміністративні операції з правами та інтерфейсами. Перед перемиканням каналу оновлень перевіряються файли дистрибутива та трьох мобільних застосунків. [Зміни, міграція та відкат (російською)](docs/ru/RELEASE_V29_2_0.md)

</details>

## Завантажити мобільні застосунки

**[Завантажити застосунки для Android та iOS](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.6-3960-client-v1.10.7-1107)**

Магазин і Lucy Admin 3.9.6 (3960), окремий VPN-клієнт 1.10.7 (1107). Для кожного файла наведено контрольну суму SHA-256.

### Android

| Що ви хочете зробити | Завантаження |
| --- | --- |
| **Магазин** · придбати чи продовжити підписку та під’єднатися | [Завантажити APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-android.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-android.apk.sha256) |
| **Коргі Люсі: клієнт** · під’єднатися за наявним посиланням на підписку | [Завантажити APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-client.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-client.apk.sha256) |
| **Lucy Admin** · керувати власним магазином | [Завантажити APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-android-admin.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-android-admin.apk.sha256) |

Підписані APK для Android 8.0 і новіших версій. Посилання ведуть на поточний мобільний випуск `mobile-v3.9.6-3960-client-v1.10.7-1107`.

Відкрийте завантажений APK на телефоні й підтвердьте встановлення. Для перевірки в Linux збережіть обидва файли в одному каталозі й виконайте, наприклад, `sha256sum -c corgi-lusi-client.apk.sha256`.

Уже встановлені магазин, Lucy Admin і клієнт порівнюють свій versionCode з маніфестом на GitHub і встановлюють цю збірку самі. Видаляти застосунок не потрібно. Android може попросити підтвердити встановлення.

### iOS

У [мобільному випуску 3.9.6](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.6-3960-client-v1.10.7-1107) є дві збірки кожного застосунку. Файли IPA для iPhone та iPad опубліковано **без підпису**. Для встановлення потрібні iOS або iPadOS версії 16.0 чи новішої, підпис Apple і відповідний профіль підготовки. ZIP містить застосунок для симулятора Xcode на Mac.

| Застосунок | Файли |
| --- | --- |
| **Магазин** | [IPA для пристрою](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_user_3_9_6_unsigned.ipa) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_user_3_9_6_unsigned.ipa.sha256)<br>[ZIP симулятора](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_user_3_9_6_simulator.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_user_3_9_6_simulator.zip.sha256) |
| **Lucy Admin** | [IPA для пристрою](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_admin_3_9_6_unsigned.ipa) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_admin_3_9_6_unsigned.ipa.sha256)<br>[ZIP симулятора](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_admin_3_9_6_simulator.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_admin_3_9_6_simulator.zip.sha256) |

На iPhone можна також відкрити в Safari особистий кабінет свого магазину. [Мобільні застосунки](docs/wiki/uk/Mobile.md) · [Відомості про підпис випуску](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/mobile-channel.json).

## Встановити магазин

Підготуйте VPS з Ubuntu 24.04 або Debian 12 і доступом root. Для збірки всіх образів орієнтуйтеся на 4 vCPU, 8 ГБ оперативної пам’яті та 40 ГБ диска. Спрямуйте DNS-записи вибраних імен на сервер. Інсталятор пропонує `api`, `admin`, `app`, `cabinet` і `support`. Для вебтрафіку й отримання сертифікатів відкрийте вхідні TCP-порти 80 і 443. [Налаштування DNS](docs/wiki/uk/Domains.md).

### Перше підключення через SSH

Відкрийте термінал і вкажіть IP свого VPS замість адреси з прикладу. На Android можна підключитися через Termux із пакетом `openssh`. [Інструкція для Termux російською](docs/ru/new/TERMUX_GUIDE.md).

```bash
ssh root@203.0.113.10
```

Під час першого входу перевірте ключ сервера. Відкрийте консоль цього VPS у панелі хостингу й виведіть там відбитки відкритих ключів.

```bash
for key in /etc/ssh/ssh_host_*_key.pub; do
  ssh-keygen -l -E sha256 -f "$key"
done
```

Зіставте відбиток SHA256 для того самого типу ключа з відбитком у вікні SSH. Якщо вони збігаються, введіть `yes`. Якщо відрізняються, натисніть Ctrl+C і перевірте адресу та відбиток у консолі хостингу.

### Встановлення стабільного випуску

Виконайте команду на VPS від імені root. Інсталятор налаштує Docker Compose, запитає домени й облікові дані та покаже адресу й дані для першого входу.

Скопіюйте обидва рядки. Без змінної `BRANCH` інсталятор із тегу v29.8.0 вибере попередній випуск v29.7.0.

```bash
curl -fsSL https://raw.githubusercontent.com/booarkz-cpu/shop-by-boo/v29.8.0/install.sh -o /root/shop-install.sh &&
  BRANCH=v29.8.0 bash /root/shop-install.sh
```

Перевірте API, панель адміністратора, Mini App і кабінет покупця.

```bash
cd /opt/vpn-shop && bash scripts/doctor.sh
```

Увійдіть у Lucy Admin за вказаною адресою, увімкніть двофакторну автентифікацію та створіть тариф. Для надання доступу підключіть панель Remnawave й виберіть Internal Squad. Для приймання оплати налаштуйте провайдера й укажіть адресу сповіщень. [Встановлення](docs/wiki/uk/Installation.md) · [Remnawave](docs/wiki/uk/Remnawave.md) · [Платежі](docs/wiki/uk/Payments.md).

## Оновлення й відновлення

**Перед оновленням** заплануйте час на обслуговування. У стандартній інсталяції наведена команда створює повну зашифровану копію. На час копіювання скрипт призупиняє служби, які записують дані.

```bash
cd /opt/vpn-shop && sudo bash scripts/backup.sh
```

На Android відкрийте другий сеанс Termux і виконайте `pkg install openssh coreutils`. Команди встановлення й оновлення виконуються на VPS через SSH. Щоб скопіювати архів, виконайте наведені нижче команди на телефоні. Замініть IP на адресу VPS, а `shop-TIMESTAMP-RANDOM.vpb` — на точне ім’я файлу, яке вивів `backup.sh`. У прикладі використано стандартний каталог копій на сервері.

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

Після перевірки з’явиться ім’я архіву з позначкою `OK`, а в останньому рядку — повний шлях до копії в домашньому каталозі Termux. Якщо команда завершилася помилкою, збережіть оригінали на VPS, перевірте ім’я файлу й повторіть копіювання. Зберігайте пароль окремо. Запишіть тег і повний ідентифікатор коміту встановленої версії або SHA-256 інсталяційного архіву. Потім на VPS запустіть оновлення до вибраного опублікованого тегу.

```bash
cd /opt/vpn-shop && sudo env RELEASE_TAG=v29.8.0 bash scripts/update-from-github.sh
```

**Для відновлення** підготуйте окремий сервер тієї ж версії з порожніми томами. Звірте SHA-256, розшифруйте копію й перевірте файли за маніфестом. Відновіть оточення, базу магазину, базу Support Pro за її наявності та завантажені файли. Перед перемиканням трафіку перевірте підписки, вкладення, вхід адміністратора й `doctor.sh`. [Перевірити й розшифрувати копію](docs/wiki/uk/Backup.md#перевірити-копію-перед-відновленням) · [Команди відновлення російською](docs/ru/BACKUP_CURRENT.md) · [Оновлення та відкат](docs/wiki/uk/Updates.md).

## Інтерфейси

| Кабінет покупця | Lucy Admin |
| --- | --- |
| ![Особистий кабінет з оглядом підписки](screenshots/storefront_user/03_overview.png) | ![Головна сторінка адмінпанелі з показниками магазину](screenshots/admin_panel/02_dashboard.png) |
| Підписка, пристрої та платежі | Продажі, клієнти та звернення |

[Підключення з iPhone](docs/screenshots/cabinet/ios-connection.png) · [Вибір мови в Lucy Admin](docs/screenshots/admin/language-menu.png) · [Підказка під час входу](docs/screenshots/admin/login-field-help.png).

Вебінтерфейси показано на демонстраційних даних. [Галерея з підписами російською](screenshots/README.md) · [Екрани Android-клієнта](screenshots/client).

## Як влаштовано магазин

У стандартній інсталяції Caddy приймає HTTPS-запити та спрямовує їх до API й вебзастосунків. Магазин зберігає замовлення й підписки в PostgreSQL, використовує Redis для кешування й блокувань і звертається до API Remnawave для надання чи продовження доступу.

## Робота магазину після встановлення

| Ситуація | З чого почати |
| --- | --- |
| Потрібно перевірити приймання платежів | Створіть тестове замовлення на окремому стенді та перевірте його стан у кабінеті покупця. [Перевірка без грошей](docs/wiki/uk/Payments.md#перевірка-без-грошей) |
| Покупець сплатив, але доступу немає | Відкрийте замовлення в Lucy Admin і порівняйте стан платежу зі станом активації підписки. Потім перевірте зв’язок магазину з панеллю. [Діагностика підписок](docs/wiki/uk/Troubleshooting.md#підписка-не-створюється) · [Remnawave](docs/wiki/uk/Remnawave.md) |
| Клієнти повідомляють про збій на одному сервері | Знайдіть вузол у Lucy Admin і перевірте його стан і тривалість простою. Для звернення до підтримки запишіть назву вузла й час збою. [Моніторинг вузлів](docs/wiki/uk/Remnawave.md#стан-вузла) |
| Дія адміністратора повернула `403` | Перевірте, чи надає роль оператора потрібний дозвіл. Якщо ви не впізнаєте спробу входу, перегляньте історію безпеки. [Права доступу](docs/wiki/uk/Admin.md#як-влаштований-доступ) · [Безпека](docs/wiki/uk/Security.md) |
| Не відкривається кабінет або панель адміністратора | Запустіть `bash scripts/doctor.sh` із каталогу встановлення. Знайдіть у посібнику службу, для якої перевірка виявила помилку. [Діагностика служб](docs/wiki/uk/Troubleshooting.md#сервіси) |
| Потрібна інструкція для іншого завдання | Відкрийте [українську Wiki](https://github.com/booarkz-cpu/shop-by-boo/wiki/uk-Home) ([копія в репозиторії](docs/wiki/uk/Home.md)) і виберіть тему. |

## Версії та документація

| Продукт | Опублікований v29.8.0 | Вихідний код main |
| --- | --- | --- |
| Магазин і Lucy Admin · Android та iOS | 3.9.6 | 3.9.7 |
| VPN-клієнт · Android | 1.10.7 | 1.10.8 |
| Backend · Python / PostgreSQL | 3.15 / 19.0 | 3.15 / 19.0 |
| VPN Shop · Alembic | `0097_feedback_callback_receipts` | `0097_feedback_callback_receipts` |
| Support Pro · Alembic | `0009` | `0009` |

Версія runtime/API — `21.5.1`. У дистрибутиві v29.1.0 ревізія бази магазину — `0094_store_subscriptions`. У випуску v29.8.0 ревізія бази магазину — `0097_feedback_callback_receipts`. Для завантаження доступні магазин і Lucy Admin 3.9.6 (3960) та клієнт 1.10.7 (1107). Їхні маніфести автооновлення вказують на тег `mobile-v3.9.6-3960-client-v1.10.7-1107`. [Маніфест випуску](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/remnawave_vpn_shop_v29_8_0_full_release_manifest.json) · [Історія змін](CHANGELOG.md) · [Попередня редакція README](https://github.com/booarkz-cpu/shop-by-boo/blob/4c7b7ac756f49024e94fc541be50b5540b69beb9/README.uk.md).

| Завдання | Матеріали |
| --- | --- |
| Розібратися в системі | [Архітектура](docs/architecture/README.md) · [Служби Docker, мережі й томи](docs/architecture/CONTAINER_DIAGRAM.md) (російською) |
| Налаштувати обслуговування клієнтів | [Telegram і Mini App](docs/wiki/uk/Telegram.md) · [Адмінпанель](docs/wiki/uk/Admin.md) |
| Знайти причину збою чи перевірити захист | [Діагностика](docs/wiki/uk/Troubleshooting.md) · [Безпека](docs/wiki/uk/Security.md) · [Повідомити про вразливість](docs/SECURITY.md) |
| Знайти інструкцію чи перевірити готовність | [Посібники українською](docs/uk/guides/README.md) · [Критерії готовності російською](docs/ru/MATRIX_COMPLETION_21_5_1.md) |

Умови використання й поширення визначає [Corgi Lusi VPN Shop Source License 2.9](LICENSE). [Сторонні компоненти та ліцензії](docs/THIRD_PARTY_NOTICES.md).

Код і документацію опубліковано для вивчення й демонстрації. Оператор відповідає за безпеку сервера, дані клієнтів і дотримання місцевого законодавства.
