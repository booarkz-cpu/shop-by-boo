# Застосунки Android і iOS

Виберіть застосунок для свого завдання. Якщо у вас уже є посилання на підписку, скористайтеся окремим VPN-клієнтом.

[Завантажити застосунки для Android та iOS](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.5-3950-client-v1.10.6-1106) · [Підпис і версії збірок](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/mobile-channel.json)

[Вміст опублікованих пакетів і відомості про ліцензії](../../SBOM_AND_LICENSES.md) (російською).

Магазин і Lucy Admin 3.9.5 (3950), окремий VPN-клієнт 1.10.6 (1106). Для кожного файла наведено контрольну суму SHA-256.

У вихідному коді VPN Shop після версії 3.9.5 кнопка вбудованого VPN змінює напис на «Відключити», коли з’єднання встановлено. Під час підключення натисніть «Скасувати». Навіть якщо відповідь надійде пізніше, підключення не відновиться. Якщо ви користуєтеся зовнішнім клієнтом, вимикайте VPN у ньому.

## Android

| Що ви хочете зробити | Завантаження |
| --- | --- |
| **Магазин** · придбати чи продовжити підписку та під’єднатися | [Завантажити APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-android.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-android.apk.sha256) |
| **Коргі Люсі: клієнт** · під’єднатися за наявним посиланням на підписку | [Завантажити APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-client.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-client.apk.sha256) |
| **Lucy Admin** · керувати власним магазином | [Завантажити APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-android-admin.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-android-admin.apk.sha256) |

Завантажте APK і відповідний файл SHA-256 в одну папку. У Linux перевірте файл перед встановленням. Для окремого клієнта виконайте `sha256sum -c corgi-lusi-client.apk.sha256`.

Якщо завантаження оновлення перервалося, повторіть його в застосунку після відновлення зв’язку. Для встановлення вручну виберіть APK свого застосунку й перевірте контрольну суму.

## iOS

[Магазин і Lucy Admin для iOS](../../../README.uk.md#ios). У цьому випуску файли IPA для iPhone та iPad **без підпису**. Для встановлення потрібні підпис Apple та профіль підготовки. ZIP призначено для симулятора Xcode на Mac. Окремий VPN-клієнт доступний лише для Android.

## Магазин і Lucy Admin

| | Android | iOS |
| --- | --- | --- |
| Магазин | Kotlin, Jetpack Compose, вбудований VPN (Xray-core) | SwiftUI, Swift 6, Network Extension (Xray-core) |
| Lucy Admin | Kotlin | SwiftUI |
| Вхід | пароль, passkey, Telegram, Яндекс, VK, Google, посилання з бота | те саме |
| Збірка | лише в CI | лише в CI (macOS) |

- Вигляд екранів, банери й кнопки приходять з адмінки: «Приложения: экраны и кнопки».
- Резервні адреси API підписані ключем магазину: застосунок сам переходить на дзеркало, якщо основну адресу заблоковано.

Докладніше (російською): [API застосунків](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/MOBILE_API.md), [Android](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/ANDROID_ARCHITECTURE.md), [iOS](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/IOS_ARCHITECTURE.md), [вибір рушія VPN](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/VPN_ENGINE.md).
