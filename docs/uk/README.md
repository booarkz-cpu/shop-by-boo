# Посібники VPN Shop by Corgi Lucy

[Русский](../ru/README.md) · [English](../en/README.md) · **Українська**

**[Проміжний випуск v29.6.0](../ru/RELEASE_V29_6_0.md)** Плитка автоматичного вибору оновлює адресу після зміни вузла. Lucy Admin показує вибраний хост. Клієнт Android відхиляє пошкоджену копію до заміни профілів.

[Архів сервера](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.6.0/remnawave_vpn_shop_v29_6_0_full_release.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.6.0/remnawave_vpn_shop_v29_6_0_full_release.zip.sha256) · [Коміт b67b970](https://github.com/booarkz-cpu/shop-by-boo/commit/b67b97061c95622b581820c4cce21eca152118e1)

Кандидат вихідного коду [v29.7.0](../ru/RELEASE_V29_7_0.md) пояснює дозвіл Android VPN, покращує відновлення після помилки й звіряє пакунки Android зі SBOM. Вихідний код кандидата збирає клієнт 1.10.6 (1106).

**[Проміжний випуск v29.5.0](../ru/RELEASE_V29_5_0.md)** Після об’єднання облікових записів можна вибрати основну адресу й від’єднати окремий спосіб входу. Lucy Admin показує щомісячні витрати на зовнішні сервіси. Схема баз даних залишається без змін.

Ці посібники допоможуть розгорнути магазин на новому VPS або виконати потрібну операцію в уже встановленому магазині.

## Завантажити мобільні застосунки

[Оберіть і завантажте застосунок](../../README.uk.md#завантажити-мобільні-застосунки). Для Android доступні магазин, окремий VPN-клієнт і Lucy Admin. Для магазину й Lucy Admin на iOS є IPA для підписання та ZIP для симулятора. Біля кожного файлу є посилання на його контрольну суму SHA-256.

## Завдання власника

| Завдання | З чого почати |
| --- | --- |
| Встановити магазин і підключити домен | [Встановлення на VPS](guides/INSTALLATION.md) · [DNS і HTTPS](../wiki/uk/Domains.md) |
| Створити тариф і надати доступ | [Адмінпанель](guides/ADMIN_PANEL.md) · [Remnawave та вузли](guides/REMNAWAVE.md) |
| Налаштувати прийом оплат | [Платіжні провайдери, Telegram Stars і Tribute](../wiki/uk/Payments.md) |
| Оновити або відновити магазин | [Оновлення й відкат](../wiki/uk/Updates.md) · [Резервні копії](../wiki/uk/Backup.md) · [Команди відновлення російською](../ru/BACKUP_CURRENT.md) |
| Знайти причину збою | [Діагностика](../wiki/uk/Troubleshooting.md) · [Безпека](../wiki/uk/Security.md) |

Для локальної перевірки встановіть Docker і Compose, перейдіть до каталогу вихідного коду опублікованого тегу та виконайте `bash scripts/test-up.sh`. Сервіси доступні на `127.0.0.1`. API використовує порт `18080`, Lucy Admin — `18081`, кабінет — `18082`, Mini App — `18083`. Локальний магазин працює з тестовими платежами.

## Випуск і довідкові матеріали

В опублікованому v29.6.0 використовуються міграція магазину `0096_account_push_preferences`, ревізія Support Pro `0009` і версія runtime/API `21.5.1`. У вихідному коді main ревізія магазину `0097_feedback_callback_receipts`. [Файли випуску](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/v29.6.0) · [Примітки до випуску (російською)](../ru/RELEASE_V29_6_0.md) · [Матриця готовності (російською)](../ru/MATRIX_COMPLETION_21_5_1.md).

[Усі українські посібники](guides/README.md) · [Каталог API](../API_ENDPOINTS.md) · [Ліцензія](../../LICENSE) · [Історія змін](../../CHANGELOG.md) · [Попередній каталог](https://github.com/booarkz-cpu/shop-by-boo/blob/923e5ab4eb7c57bfb4ee5dd9b1169df6246874c9/docs/uk/README.md).
