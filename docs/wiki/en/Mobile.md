# Android and iOS apps

Choose the app that matches your task. If you already have a subscription link, use the standalone VPN client.

[Download the Android and iOS apps](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.5-3950-client-v1.10.6-1106) · [Signing status and build versions](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/mobile-channel.json)

[Published package contents and where to find license information](../../SBOM_AND_LICENSES.md) (Russian).

Shop and Lucy Admin 3.9.5 (3950), standalone VPN client 1.10.6 (1106). Each file has a SHA-256 checksum.

In VPN Shop source code after 3.9.5, the built-in VPN button reads “Disconnect” while connected. Tap “Cancel” while connecting to stop the attempt. A late response will not restart the connection. If you use an external VPN client, disconnect in that app.

## Android

| What you want to do | Download |
| --- | --- |
| **Shop** · buy or renew a plan and connect | [Download APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-android.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-android.apk.sha256) |
| **Corgi Lucy Client** · connect using a subscription link you already have | [Download APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-client.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-client.apk.sha256) |
| **Lucy Admin** · manage your shop | [Download APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-android-admin.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.5-3950-client-v1.10.6-1106/corgi-lusi-android-admin.apk.sha256) |

Save the APK and its SHA-256 file in the same directory. On Linux, verify the download before installing. For the standalone client, run `sha256sum -c corgi-lusi-client.apk.sha256`.

If an update download stops, retry it from the app once the connection is back. To install manually, choose the APK for your app and verify its checksum.

## iOS

[Shop and Lucy Admin for iOS](../../../README.en.md#ios). The iPhone and iPad IPA files in this release are **unsigned**. Installation requires Apple signing and a provisioning profile. Use the ZIP with the Xcode simulator on a Mac. The standalone VPN client is available only on Android.

## Shop and Lucy Admin

| | Android | iOS |
| --- | --- | --- |
| Shop | Kotlin, Jetpack Compose, built-in VPN (Xray-core) | SwiftUI, Swift 6, Network Extension (Xray-core) |
| Lucy Admin | Kotlin | SwiftUI |
| Sign-in | password, passkey, Telegram, Yandex, VK, Google, a link from the bot | the same |
| Builds | in CI only | in CI only (macOS) |

- Screens, banners and buttons come from the admin panel: «Приложения: экраны и кнопки».
- Reserve API addresses are signed with the shop's key: the app moves to a mirror by itself when the main address is blocked.

More (Russian): [mobile API](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/MOBILE_API.md), [Android](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/ANDROID_ARCHITECTURE.md), [iOS](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/IOS_ARCHITECTURE.md), [VPN engine choice](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/VPN_ENGINE.md).
