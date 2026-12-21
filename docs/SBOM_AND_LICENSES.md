# Состав (SBOM) и лицензии (REQ-DOC-0036)

Что входит в магазин и под какими лицензиями — и где это проверяется автоматически. Всё ниже сверено с
`.github/workflows/ci.yml` и `scripts/ci/check-licenses.py`.

## Лицензия проекта

Авторский код — по собственной лицензии из [LICENSE](../LICENSE). Лицензии зависимостей она не заменяет: состав и
обязательные уведомления — в [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Чужой код из проектов под AGPL,
Commons Clause или без лицензии не копируется — только идеи (решение владельца № 13, `docs/OWNER_DECISIONS.md`;
источники — [REFERENCE_REPOSITORIES.md](REFERENCE_REPOSITORIES.md)).

## Что проверяется в каждом PR

| Проверка | Где | Что блокирует слияние |
|---|---|---|
| SBOM | Trivy строит перечень компонентов репозитория. Задание `release-sbom` добавляет три графа Android и встроенный движок. `scripts/ci/check-sbom.py` проверяет итог по строгой схеме CycloneDX | ошибка схемы, неполный граф или 100 и менее компонентов репозитория. CI сохраняет файл `sbom.cdx.json` в артефакте `sbom` |
| Секреты и уязвимости репозитория | тот же шаг, Trivy `fs --scanners vuln,secret` | секрет в репозитории или уязвимость HIGH/CRITICAL в lock-файле |
| Уязвимости образов | `ci.yml`, «Container scan»: Trivy по каждому образу, который собирает магазин | HIGH/CRITICAL с готовым исправлением; исключения — `.trivyignore`, каждое с причиной и сроком |
| Лицензии зависимостей | `ci.yml`, «Dependency licences»: `pip-licenses` для backend, `license-checker` для admin, miniapp, cabinet → `scripts/ci/check-licenses.py` | сильный копилефт или source-available среди поставляемых зависимостей; слабый копилефт (LGPL, MPL) для библиотеки «как есть» допустим; исключение — строка в `ALLOWED` с причиной |
| Аудит npm | `ci.yml`, «JavaScript dependencies»: `npm audit --audit-level=high` для admin, miniapp, cabinet | уязвимость high и выше |

В готовом SBOM CI и упаковщик проверяют четыре манифеста Trivy. Это `requirements.txt` backend и Support Pro,
а также `package-lock.json` Lucy Admin Web и пользовательского кабинета, который используется и в Mini App.
Каждый манифест должен встречаться один раз и быть связан с корнем выпуска. Проверка идёт от него по прямым
и транзитивным зависимостям. Пустой граф, ссылка на отсутствующий пакет или пакет из другой экосистемы
останавливают упаковку.

При объединении отчёта Trivy пакеты одной версии сохраняют отдельные записи, если у них различаются
разрешённые зависимости. Например, Next.js в админке может ссылаться на установленный Playwright.
В графе кабинета та же версия Next.js содержит связи из собственного lockfile. У каждой установки
сохраняются также связи родительских пакетов и ссылки из отчёта об уязвимостях.

## Где взять SBOM конкретной версии

Для опубликованного v29.9.0 доступны [CycloneDX 1.7](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.9.0/remnawave_vpn_shop_v29_9_0_sbom.cdx.json), [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.9.0/remnawave_vpn_shop_v29_9_0_sbom.cdx.json.sha256) и [манифест](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.9.0/remnawave_vpn_shop_v29_9_0_full_release_manifest.json). Для проверки используйте отдельную копию репозитория и Python с зависимостями валидатора из CI.

```bash
git checkout --detach v29.9.0
sbom=remnawave_vpn_shop_v29_9_0_sbom.cdx.json
curl -fsSLo "$sbom" 'https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.9.0/remnawave_vpn_shop_v29_9_0_sbom.cdx.json'
curl -fsSLo "$sbom.sha256" 'https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.9.0/remnawave_vpn_shop_v29_9_0_sbom.cdx.json.sha256'
sha256sum -c "$sbom.sha256"
python3 scripts/ci/check-sbom.py --release --source-root . "$sbom"
```

У v28.161.0 был артефакт `sbom` из «Corgi Lusi CI». Для нового выпуска `publish-release.yml` берёт проверенный файл из CI текущего коммита `main`.
CI сохраняет `sbom.cdx.json` и `sbom.cdx.json.sha256` вместе. Издатель скачивает их по ID успешного
прогона и сверяет контрольную сумму перед упаковкой. Для выпуска используются имена
`remnawave_vpn_shop_<версия>_sbom.cdx.json` и `remnawave_vpn_shop_<версия>_sbom.cdx.json.sha256`.
Имя JSON, размер в байтах и SHA-256 записываются также в поле `sbom` манифеста.
Проверить скачанную пару можно командой `sha256sum -c <имя-файла>.cdx.json.sha256`.
Перед переключением Latest задание [Promote verified distribution](../.github/workflows/promote-distribution.yml)
скачивает архив и SBOM по публичным ссылкам конкретного тега без авторизации. Оно сверяет размер и SHA-256
обоих файлов с данными GitHub, а контрольные суммы также с манифестом и файлами `.sha256`.
Если хотя бы одна загрузка недоступна или проверка не прошла, предыдущая версия остаётся Latest.
Порядок публикации описан в [RELEASE_PROCESS.md](RELEASE_PROCESS.md).

### Проверка v29.9.0

[Перечень компонентов](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.9.0/remnawave_vpn_shop_v29_9_0_sbom.cdx.json) относится к [коммиту 813a348](https://github.com/booarkz-cpu/shop-by-boo/commit/813a348c5749a42ebfc322da38a606f52066f495). В корневом массиве 339 компонентов, вместе с вложенными — 762. Размер файла в байтах — 1351240.

SHA-256 — `5556f465815270da1cd5497a9cda10d8505b252aa087a57e2567ed3c5558e813`. Сверены контрольная сумма, манифест и файл из [GitHub Actions](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/50847381179).

### Проверка v29.8.0

[Опубликованный SBOM CycloneDX 1.7](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/remnawave_vpn_shop_v29_8_0_sbom.cdx.json) соответствует [коммиту fd9754d](https://github.com/booarkz-cpu/shop-by-boo/commit/fd9754df653d81400d2fb587b220054a11c8de1c). SHA-256 SBOM — `dbcfd6553b03e78ef53ae239fc1726a564a4c41c742c0edff272d1cff8be64ef`. Проверены исходный ZIP, манифест и список принятых требований.

В перечне 339 корневых компонентов, вместе с вложенными — 762. Размер файла — 1 351 240 байт.
Проверены 57 вложений трёх выпусков. У APK магазина и Lucy Admin в [дистрибутиве](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/v29.8.0) и [мобильном выпуске](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.6-3960-client-v1.10.7-1107) разные контрольные суммы. Содержимое файлов внутри APK и сертификаты подписантов совпали. Для проверки берите файл `.sha256` из того же выпуска, что и APK.
Для четырёх архитектур проверены 20 копий библиотеки VPN в APK магазина и клиента из обоих выпусков и в AAB магазина. Все хеши совпали с SBOM.

### Проверка v29.7.0

[Опубликованный SBOM](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.7.0/remnawave_vpn_shop_v29_7_0_sbom.cdx.json)
соответствует [коммиту 4c7b7ac](https://github.com/booarkz-cpu/shop-by-boo/commit/4c7b7ac756f49024e94fc541be50b5540b69beb9).
Его SHA-256 — `88f60fc77ce659716a26aa47e2c65ee99430e4f7a0c361bcfb8b17aaaf6c66e1`.
В манифесте указаны тот же SHA-256 и размер 1 342 706 байт. В корневом массиве 322 компонента, вместе с вложенными — 745.
В опубликованных APK и AAB магазина и APK клиента совпали все 12 хешей нативных библиотек по четырём ABI.
Исходная [мобильная сборка](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/49992105605) относится к тому же коммиту.
Для сравнения в [SBOM v29.3.0](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.3.0/remnawave_vpn_shop_v29_3_0_sbom.cdx.json) было 321 корневое и 744 итоговые записи.

### Сверка опубликованного v29.6.0 и поставляемых Android-пакетов

Для [v29.6.0](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/v29.6.0) проверены манифест,
размер и SHA-256 опубликованного SBOM, строгая схема CycloneDX 1.7 и привязка к
`b67b97061c95622b581820c4cce21eca152118e1`. В отчёте 321 корневой компонент и 744 записи
с учётом вложенных компонентов. К архиву приложены LICENSE, этот документ и уведомления третьих сторон.

При сверке пакетов 17 декабря обнаружено расхождение исторической поставки. SBOM v29.6.0
фиксирует Go 1.27.4 для четырёх ABI. В VPN Shop APK и AAB из вложений самого v29.6.0
те же четыре библиотеки собраны Go 1.27.5, их SHA-256 отличаются. Например, для arm64-v8a в SBOM указано
`551fd38738a904e9b8eb3ce3d69163aa77778b947fc252496a8a2f84d4bc2be5`, в обоих пакетах получено
`f9524c3c349dc4aaae8473354dd0b8cfc6fde2a3c0506dc245e62c47f7a49000`.
У APK VPN Shop и Корги Люси Клиент из отдельного мобильного канала все четыре SHA-256
совпали с SBOM v29.6.0. Перед прикреплением Android-пакетов нового дистрибутива
`build-mobile.yml` сверяет эти хеши в комплекте APK и AAB с SBOM самого дистрибутива.

Передайте полный SHA дистрибутива и пути к проверенному SBOM и обоим пакетам.

```bash
python3 scripts/mobile/xray-artifact.py verify-distribution "$release_commit" "$sbom" "$apk" "$aab"
```

Положительный контроль на [main `ebd339b`](https://github.com/booarkz-cpu/shop-by-boo/commit/ebd339b683d6beea613888411ba4beb0ae3d4c8f)
подтвердил четыре ABI в APK и AAB VPN Shop и APK Корги Люси Клиент. Использованы [SBOM CI](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/49932276318)
и [мобильные артефакты этой ревизии](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/49932276091).

## Android

Для VPN Shop, Corgi Lucy Client и Lucy Admin задание `release-sbom` использует закреплённую версию 3.6.1
плагина CycloneDX. Gradle Plugin Portal поставляет маркер и реализацию плагина. Для их зависимостей
скрипт `android-sbom.gradle` сначала обращается к зеркалу Maven Central в Google Cloud, затем к Maven Central,
если артефакт отсутствует в зеркале. Эти репозитории задаются в `initscript`, который Gradle выполняет
до загрузки настроек приложений. Gradle разрешает `releaseRuntimeClasspath` каждого приложения и записывает выбранные версии,
прямые и транзитивные связи и локальные файлы. Проверка сверяет с этим графом каждую Maven-координату
и каждую связь в SBOM продукта. При пропущенной зависимости, неизвестной лицензии или лицензии,
запрещённой политикой проекта, задание завершается с ошибкой.

Два VPN-приложения используют общий `libv2ray.aar` из задания сборки движка. В SBOM входят SHA-256 архива
и четырёх библиотек JNI, ревизия обвязки и версии Go-модулей из каждой библиотеки. Для модуля с опубликованной
контрольной суммой сохраняется исходная сумма Go `h1`. Граф Lucy Admin содержит только его собственные компоненты.
Проверка лицензий Maven использует декларации POM. Для нативного графа явно указаны лицензии обвязки
и Xray-core. Для каждого встроенного модуля CI загружает исходный архив через публичный Go proxy, повторно
вычисляет Go h1 по всем его файлам и проверяет его по метаданным ELF. Для локальной обвязки
проверяется upstream-коммит. В CycloneDX сохраняются исходные тексты лицензий, включая
вложенные файлы и исключения. Тексты сопроводительных `NOTICE`, `COPYRIGHT` и `PATENTS`
хранятся в свойствах `go:notice:base64:<путь>` с исходными переводами строк и кодировкой,
в том числе в каталоге `LICENSES/`. Если в архиве есть только сопроводительные уведомления,
сборка останавливается с сообщением об отсутствии текста лицензии.
У каждого текста есть SHA-256 в `go:source-file:sha256:<путь>`. Упаковщик декодирует тексты,
сверяет контрольные суммы и отклоняет повторяющиеся пути и записи, в которых есть только
текст или только сумма. При проверке пути упаковщик использует те же правила, что и генератор:
`NOTICE`, `COPYRIGHT` и `PATENTS` относятся к уведомлениям, в том числе внутри `LICENSES/`.
Ссылка на исходный архив
и его SHA-256 позволяют сверить содержимое с upstream. Для приёмки
REQ-DOC-0036 также нужны полный release-граф Gradle, проверка составных условий и SBOM,
прикреплённый к опубликованному релизу.


Точный граф конфигурируется через Android Components после создания варианта release. Для повторения
в каждом из трёх Android-проектов выполните `:app:verifyReleaseSbomInputs` с параметром
`--init-script <корень>/scripts/ci/android-sbom.gradle`. В каталоге `app/build/reports/cyclonedx-direct`
будут `bom.json` и независимо полученный `resolution.json`. Оба VPN-приложения должны видеть один AAR.

Перед упаковкой отдельного файла релиза дополнительно проверяются привязка всех трёх приложений
к корню, Maven-зависимости каждого приложения и связь обоих VPN-клиентов с общим AAR и четырьмя ABI.
В корневом компоненте CycloneDX указаны имя «VPN Shop by Corgi Lucy» и полный Git SHA проверенной
сборки в поле `version`. Упаковщик сверяет SHA с коммитом исходников дистрибутива.
В таблице `dependencies` у каждого `ref` может быть только одна запись. Если записей
две, упаковщик останавливается и указывает идентификатор компонента.
Он обходит Maven-зависимости от корня каждого приложения. Каждый объявленный компонент
должен быть достижим и содержать лицензионную декларацию. Ссылка на отсутствующий
компонент или на зависимость другого Android-приложения останавливает упаковку.
Упаковщик также проверяет наличие SHA-256 у AAR и каждой JNI-библиотеки. Для каждой ABI нужны
ссылки на обвязку AndroidLibXrayLite и Xray-core. Для каждого связанного Go-модуля в SBOM
должны присутствовать текст лицензии и SHA-256 архива исходников. Набор дополнительных
модулей может различаться между ABI.
В CI и перед упаковкой список прямых PyPI-зависимостей каждого сервиса сверяется с его
`requirements.txt`. Совпасть должны имя пакета и закреплённая версия, даже когда backend
и Support Pro используют разные версии одной библиотеки. Имя и версия в карточке CycloneDX
также сверяются с её Package URL.
Сохранённый файл можно проверить из каталога соответствующего коммита командой
`python scripts/ci/check-sbom.py --release --source-root . <файл>` в окружении
с зависимостями валидатора из workflow. Для проверки исходного Trivy SBOM используется режим без `--release`.

`scripts/ci/merge-cyclonedx.py` сопоставляет записи сканера по PURL, CPE или координатам и переносит
ссылки в отчётах об уязвимостях на итоговые компоненты. Метка времени соответствует коммиту,
серийный номер зависит от окончательного содержимого. Одноимённые Maven-компоненты в разных приложениях
сохраняют свои связи и лицензии из конкретного разрешения Gradle.

### Именованные условия Android

В опубликованном SBOM v29.7.0 найдены следующие декларации. Числа показывают, сколько Maven-компонентов с указанной декларацией достижимо в графе приложения.

| Декларация в Maven POM | VPN Shop | Корги Люси Клиент | Lucy Admin | Ссылка в опубликованном SBOM |
| --- | ---: | ---: | ---: | --- |
| Android Software Development Kit License | 14 | 4 | 0 | [Android SDK](https://developer.android.com/studio/terms.html) |
| ML Kit Terms of Service | 0 | 4 | 0 | [ML Kit Terms & Privacy](https://developers.google.com/ml-kit/terms) |
| Play Core Software Development Kit Terms of Service | 1 | 0 | 0 | [Google Play Core](https://developer.android.com/guide/playcore/license) |
| Play Integrity API Terms of Service | 1 | 0 | 0 | [Play Integrity](https://developer.android.com/google/play/integrity/overview#tos) |

В VPN Shop последние две декларации относятся к `com.google.android.play:core-common:2.0.4` и `com.google.android.play:integrity:1.6.0`.
У клиента среди компонентов ML Kit есть `com.google.android.gms:play-services-code-scanner:16.1.0`.
В исходном архиве тега v29.7.0 сохранена строка уведомлений о ZXing 3.5.3.
Закреплённая версия Gradle и Package URL в SBOM этого выпуска указывают `com.google.zxing:core:3.5.4`.
Текущая [таблица уведомлений](THIRD_PARTY_NOTICES.md) использует версию 3.5.4.

### Уведомления внутри опубликованных архивов

Скачайте архивы из нужного тега и сверьте их контрольные суммы с файлами `.sha256` этого же выпуска.
Команда выводит SHA-256 каждого архива, имена найденных лицензионных файлов, размеры и SHA-256 их исходных байтов.
Для сравнения каналов запускайте её отдельно для каждого тега.

```bash
python3 scripts/audit/list-release-notices.py \
  remnawave_vpn_shop_v29_7_0_full_release.zip \
  corgi-lusi-android.apk corgi-lusi-client.apk corgi-lusi-android-admin.apk
```

| Канал и формат | Найденные файлы в v29.7.0 и связанных мобильных тегах |
| --- | --- |
| Исходный ZIP v29.7.0 | Пять файлов, включая оба `LICENSE`, `docs/THIRD_PARTY_NOTICES.md`, `docs/SBOM_AND_LICENSES.md` и `apps/lucy-admin/web/THIRD_PARTY_LICENSES.txt`. Содержимое совпало с тегом исходников. |
| APK основного выпуска, мобильного выпуска и отдельного тега клиента | По пять `LICENSE.txt` AndroidX в `META-INF/androidx/`. |
| AAB магазина и Lucy Admin основного выпуска | Те же пять `LICENSE.txt` AndroidX в `base/root/META-INF/androidx/`. |
| IPA без подписи и ZIP симулятора основного и мобильного выпусков | В восьми архивах поиск по именам не нашёл отдельных файлов лицензий и уведомлений. |

Поиск охватывает имена файлов внутри переданных архивов и каталогов `LICENSES`. Тексты лицензий нативных зависимостей и уведомления Go остаются в отдельном CycloneDX. Для подтверждения комплектности нужны также проверка ресурсов приложения и сверка требований распространения каждого канала.

Перед выпуском сопоставьте названия и версии из SBOM с распространяемыми APK/AAB и сведениями
о данных для выбранного магазина. В `v28.161.0` отдельный файл SBOM выпуска ещё не публиковался.
