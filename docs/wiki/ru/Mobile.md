# Приложения Android и iOS

**Скачать:** [клиент Android](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.2-3920-client-v1.10.3-1103/corgi-lusi-android.apk) · [«Корги Люси: клиент»](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.2-3920-client-v1.10.3-1103/corgi-lusi-client.apk) · [админка Android](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.2-3920-client-v1.10.3-1103/corgi-lusi-android-admin.apk) — мобильный выпуск 3.9.2 / 1.10.3.

| | Android | iOS |
| --- | --- | --- |
| Клиент | Kotlin, Jetpack Compose, встроенный VPN (Xray-core) | SwiftUI, Swift 6, Network Extension (Xray-core) |
| Админ | Kotlin | SwiftUI |
| Вход | пароль, passkey, Telegram, Яндекс, VK, Google, ссылка из бота | то же |
| Сборка | только в CI | только в CI (macOS) |

- Вид экранов, баннеры и кнопки приходят из админки: «Приложения: экраны и кнопки».
- Резервные адреса API подписаны ключом магазина: приложение переходит на зеркало само, если основной адрес заблокирован.
- Подписанные сборки — с ключами владельца (Android keystore, сертификаты Apple и разрешение Network Extension).

Подробно: [API приложений](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/MOBILE_API.md), [Android](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/ANDROID_ARCHITECTURE.md), [iOS](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/IOS_ARCHITECTURE.md), [выбор движка VPN](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/VPN_ENGINE.md).
