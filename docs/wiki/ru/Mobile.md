# Приложения Android и iOS

Выберите приложение под свою задачу. Если у вас уже есть ссылка на подписку, используйте отдельный VPN-клиент.

[Скачать приложения для Android и iOS](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.5-3950-client-v1.10.6-1106) · [Подпись и версии сборок](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/mobile-channel.json)

[Что входит в опубликованные пакеты и где найти сведения о лицензиях](../../SBOM_AND_LICENSES.md).

Магазин и Lucy Admin 3.9.5 (3950), отдельный VPN-клиент 1.10.6 (1106). Рядом с каждым файлом есть контрольная сумма SHA-256.

В исходном коде VPN Shop после версии 3.9.5 кнопка встроенного VPN меняет подпись на «Отключить», когда соединение установлено. Во время подключения нажмите «Отмена», чтобы остановить запуск. Даже если ответ придёт позже, подключение не возобновится. Если вы пользуетесь внешним клиентом, отключайте VPN в нём.

## Android

| Что вы хотите сделать | Загрузка |
| --- | --- |
| **Магазин** · выбрать тариф, продлить подписку и подключиться | [Скачать APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-android.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-android.apk.sha256) |
| **Корги Люси: клиент** · подключиться по уже имеющейся ссылке на подписку | [Скачать APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-client.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-client.apk.sha256) |
| **Lucy Admin** · управлять собственным магазином | [Скачать APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-android-admin.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-android-admin.apk.sha256) |

Скачайте APK и соответствующий файл SHA-256 в одну папку. В Linux проверьте файл перед установкой. Для отдельного клиента выполните `sha256sum -c corgi-lusi-client.apk.sha256`.

Если загрузка обновления прервалась, повторите её из приложения после восстановления связи. Для ручной установки выберите APK своего приложения и проверьте его контрольную сумму.

## iOS

[Магазин и Lucy Admin для iOS](../../../README.md#ios). В этом выпуске IPA для iPhone и iPad идут **без подписи**. Для установки нужны подпись Apple и профиль подготовки. ZIP предназначен для симулятора Xcode на Mac. Отдельный VPN-клиент доступен только на Android.

## Магазин и Lucy Admin

| | Android | iOS |
| --- | --- | --- |
| Магазин | Kotlin, Jetpack Compose, встроенный VPN (Xray-core) | SwiftUI, Swift 6, Network Extension (Xray-core) |
| Lucy Admin | Kotlin | SwiftUI |
| Вход | пароль, passkey, Telegram, Яндекс, VK, Google, ссылка из бота | то же |
| Сборка | только в CI | только в CI (macOS) |

- Вид экранов, баннеры и кнопки приходят из админки: «Приложения: экраны и кнопки».
- Резервные адреса API подписаны ключом магазина: приложение переходит на зеркало само, если основной адрес заблокирован.

Подробно: [API приложений](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/MOBILE_API.md), [Android](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/ANDROID_ARCHITECTURE.md), [iOS](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/IOS_ARCHITECTURE.md), [выбор движка VPN](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/VPN_ENGINE.md).
