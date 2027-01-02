# Проверенные экраны кабинета, Lucy Admin и клиента Android

Съёмка 10 декабря 2026 года. Версия приложения 21.5.1, [исходный коммит](https://github.com/booarkz-cpu/shop-by-boo/commit/018b687f16740337943bf81f65cd913bbef71a3a). Playwright 1.65.1, Chromium 158.0.8127.0, Node.js 26.15.0 и Python 3.15.2. Браузер подключался к тестовой базе SQLite с демонстрационными учётными записями. На экране подключения показан веб-кабинет на ширине телефона.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [cabinet/ios-connection.png](cabinet/ios-connection.png) | Кабинет · /cabinet/ · 390 × 844 | Тестовый пользователь открыл «Подключение» и выбрал iOS. Показаны три шага, инструкция для iOS на русском. Этот же тест переключает язык на английский, украинский и обратно и сверяет текст для iOS. | `2ec4f88ca10a82550c5d5f7c75b4206a23e370cbc28a5c98bdfc03b027b715c1` |
| [admin/language-menu.png](admin/language-menu.png) | Lucy Admin · / · 1280 × 720 | Администратор выбрал светлую тему и английский язык. Меню открыто повторно. English отмечен как текущий язык. | `15fcf17fe7d68fe52f0e2fd36236242f1bebe0d0d6fc3d64fb04c5610b2088a9` |
| [admin/login-field-help.png](admin/login-field-help.png) | Lucy Admin · / · 390 × 844 | Фокус на поле Email показывает подсказку на русском. Тот же сценарий проверяет закрытие и повторный вызов касанием. | `cb761cdc37fce4bf4aa63431c3d009f51ec88706fde2f0169efa2ad1b4a37b88` |

## Отказ входа в Lucy Admin Web

21 декабря 2026 года проверена версия 21.5.1 с исправлением поверх [коммита f6c115f](https://github.com/booarkz-cpu/shop-by-boo/commit/f6c115fff511345a93bf04e4c9f1cb87ab07ba12). В [сценарии Playwright](../../apps/lucy-admin/web/e2e/preferences-help.spec.ts) тестовый ответ HTTP 401 показывает ошибку входа. При смене языка уже видимое сообщение переводится, введённые данные сохраняются. Сценарий также проверяет ввод неверного email с клавиатуры, ошибку кода двухфакторной аутентификации, уведомление об ограничении попыток и расположение сообщения при ширине 390 и 1280 пикселей. Использовались Playwright 1.65.1 и Chrome for Testing 159.0.8154.6. Два запуска сохранили побайтно одинаковые снимки формы.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [admin/login-rejected-ru.png](admin/login-rejected-ru.png) | Lucy Admin Web · / · окно 390 × 844, форма 366 × 780 | После тестового отказа под полями видно «Неверная почта или пароль.». | `3ba233d195f77c68adacde5f6da109d9b4871e3fecd18e0dfe7a59ad952b4abb` |
| [admin/login-rejected-en.png](admin/login-rejected-en.png) | Lucy Admin Web · / · окно 390 × 844, форма 366 × 762 | После переключения на English видно «Invalid credentials». Повторной отправки формы нет. | `8f7a3358dfffea3d62a8da6fe3b9107ce3eeafd76e9db4368de5c1b6082813ce` |

### Вход на украинском

1 января 2027 года [браузерный сценарий](../../apps/lucy-admin/web/e2e/preferences-help.spec.ts) выбрал «Українська (частково)», перезагрузил панель и получил тестовый отказ HTTP 401. Снимок показывает сохранённый язык, кнопку и сообщение об ошибке. Проверены доступное описание поля электронной почты и отсутствие горизонтальной прокрутки при ширине 390 px.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [admin/login-rejected-uk.png](admin/login-rejected-uk.png) | Lucy Admin Web · / · окно 390 × 844, форма 366 × 801 | После отказа видны «Увійти» и «Неправильна адреса електронної пошти або пароль.». | `7bb2e5497ed374b10b97f0f9ab64080cbe93779292b30f8f5006032efedea02c` |

## Главная страница Lucy Admin Web на украинском

1 января 2027 года [браузерный сценарий](../../apps/lucy-admin/web/e2e/all-sections.spec.ts) переключил язык с английского на украинский при ширине 390 px и часовом поясе Asia/Tokyo. Числа и время используют выбранный язык. В таблице видны тестовые серверы, имена которых сохранены как введены.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [admin/dashboard-uk.png](admin/dashboard-uk.png) | Lucy Admin Web · /#dashboard · окно 390 × 844, содержимое 362 × 1754 | Показаны украинские показатели, поиск, фильтры серверов, статус платформы и быстрые действия. | `0205ed061066f1c1c7e288413c8f70b0b4f22e0b16692c031b6c8a0b02f021f5` |

## Платежи в Lucy Admin Web на украинском

1 января 2027 года [браузерный сценарий](../../apps/lucy-admin/web/e2e/all-sections.spec.ts) получил тестовый ответ HTTP 409 при повторе выдачи доступа. На снимке видны сообщение об отказе и отфильтрованная таблица платежей.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [admin/payments-retry-uk.png](admin/payments-retry-uk.png) | Lucy Admin Web · /#payments · окно 1100 × 844, содержимое 828 × 462 | В поиске указан платёж №42. Видны сумма, валюта и состояние выдачи доступа. | `29e916c0229817ebb7a486685c440da26ef51bba81833ec2a8ec11add0c04e87` |

## Журнал ошибок в Lucy Admin Web на украинском

1 января 2027 года [браузерный сценарий](../../apps/lucy-admin/web/e2e/all-sections.spec.ts) открыл стек вызовов клавишей Enter. Источник, сообщение и стек заданы тестом. Текст записей сохраняется при смене языка.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [admin/error-journal-uk.png](admin/error-journal-uk.png) | Lucy Admin Web · /#opsReadiness · окно 1200 × 844, содержимое 864 × 473 | Видны таблица на украинском, фокус на кнопке и раскрытый стек вызовов. | `c9ee07cde6271500bd8fe843d9d890a5adb1270d65ab01ca64225ba52dcafcbf` |

## Узлы пула автовыбора в Lucy Admin Web на украинском

1 января 2027 года [браузерный сценарий](../../apps/lucy-admin/web/e2e/autoselect.spec.ts) переключил интерфейс с английского на украинский и выбрал узел пробелом. Имена, адреса и показатели узлов заданы тестом.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [admin/autoselect-nodes-uk.png](admin/autoselect-nodes-uk.png) | Lucy Admin Web · /#autoselect · окно 1280 × 900, содержимое 944 × 564 | Виден выбранный узел. В числе клиентов прочерк означает отсутствие данных, 0 означает измеренный ноль. | `9d163982770f075c8b3c116a95ebf13d8360c895ef07c3a8e8cccdbb2caaeb0e` |

## Сводка пула автовыбора в Lucy Admin Web на украинском

1 января 2027 года [браузерный сценарий](../../apps/lucy-admin/web/e2e/autoselect.spec.ts) загрузил сводку после тестового ответа HTTP 503. Показатели и техническое имя узла заданы тестом.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [admin/autoselect-summary-uk.png](admin/autoselect-summary-uk.png) | Lucy Admin Web · /#autoselect · окно 1280 × 900, содержимое 944 × 371 | Видны нулевой счётчик выдачи через Xray JSON, предупреждения и число узлов с неизвестным состоянием. | `46e962afbf5b4bc6702c04b04d72219a6ced3bc7c95b35e7ba3419fa7e349fbf` |

## Состояние системы в Lucy Admin Web на украинском

2 января 2027 года [браузерный сценарий](../../apps/lucy-admin/web/e2e/system-status.spec.ts) загрузил тестовые результаты с нулевой задержкой PostgreSQL, предупреждением резервного копирования и ошибкой Redis. Кнопки повторной загрузки и перехода к резервным копиям проверены с клавиатуры.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [admin/system-status-uk.png](admin/system-status-uk.png) | Lucy Admin Web · /#health · окно 390 × 844, содержимое 362 × 628 | Статусы имеют текстовые названия, нулевая задержка отображается, подробности диагностики показаны в исходном виде. | `a2c32fc37a0530e719be860b13dd584168f2d885e308688544e1cc150aba4ced` |
| [admin/push-status-uk.png](admin/push-status-uk.png) | Lucy Admin Web · /#notifications · окно 390 × 844, содержимое 362 × 517 | Статусы провайдеров, доставка, счётчики устройств и отзыв токенов на украинском. Диагностический код показан в исходном виде. | `7a7a9f41d8b1cb580264d72ecb7e65625ac08b1bc8b7ce2711c87c7cfeed86e4` |

## Обращения клиентов в Lucy Admin Web

Съёмка 11 декабря 2026 года, версия 21.5.1, [исходный коммит](https://github.com/booarkz-cpu/shop-by-boo/commit/069ed7a57e2d27ff41ee5a0d3ffd8d9fca8e1a88). На изолированном тестовом VPS использовались Python 3.12.3, Node.js 24.19.0, Playwright 1.65.1 и Chrome for Testing 159.0.8154.6. Для входа использована тестовая база SQLite. Обращения, вложения и ответ HTTP 503 заданы в браузерном сценарии. Все четыре теста модуля прошли за 18,6 с, код завершения 0. Два сценария со съёмкой дополнительно повторены дважды. Во всех трёх прогонах оба PNG совпали побайтно. Мобильный снимок охватывает весь раздел обращений по высоте.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [support/attachment-keyboard.png](support/attachment-keyboard.png) | Lucy Admin Web · / · 1280 × 720 | После переключения на English фокус находится на кнопке удаления 3.txt. Отправка четырёх вложений заблокирована. Далее Enter удаляет третье вложение, и тест проверяет отправку оставшихся трёх. | `e43df25cfee6d8628350d499288c2a8142441c23a28a47feca918468148d94df` |
| [support/retry-page-mobile.png](support/retry-page-mobile.png) | Lucy Admin Web · / · окно 390 × 844, раздел обращений 362 × 1196 | При ошибке загрузки третьей страницы видны «Повторить загрузку» и два загруженных сообщения с датами в русском формате. Под перепиской виден введённый черновик. После нажатия тест сверяет порядок всех трёх сообщений и сохранность текста «Черновик ответа». | `c336f39268aadc44130ee758156702a030cf61456e1d4819120f8780270cc1e1` |

## Повторная загрузка чеков в мобильном кабинете

11 декабря 2026 года кабинет версии 21.5.1 собран на [коммите f7b6cae](https://github.com/booarkz-cpu/shop-by-boo/commit/f7b6cae3475197a0c084f9ade5a0567c1aae6426). Окно браузера 390 × 844. На обоих кадрах целиком виден раздел истории платежей. Первый запрос списка чеков получил тестовый ответ HTTP 503. После нажатия Enter на кнопке повтора второй запрос вернул один демонстрационный чек. Данные заданы в браузерном сценарии, денежные операции в нём отсутствуют.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [cabinet/receipts-retry.png](cabinet/receipts-retry.png) | Кабинет · /cabinet/ · 358 × 310 | При ошибке загрузки чеков видны кнопка повтора и история платежей. Тест проверяет фокус на кнопке. | `32220227dd081528c0e1daf47a0c57eb2d5598eba591ce0765f00d82a41b3a10` |
| [cabinet/receipts-recovered.png](cabinet/receipts-recovered.png) | Кабинет · /cabinet/ · 358 × 328 | После повтора появился чек на 149 рублей. Кнопка повтора исчезла, история платежей осталась доступной. | `d1bc3afc80de59c3558c3205045e546e97549785e278ac8677ea824ac135f0b6` |

На тестовом VPS два запуска в Chrome for Testing 159.0.8154.6 и Playwright 1.65.1 прошли за 8,1 и 7,1 секунды. Для каждого состояния PNG совпали побайтно между запусками.

## Доступ к партнёрскому кабинету

11 декабря 2026 года на тестовом VPS выполнен сценарий `a customer without partner access sees one heading and the explanation` в Playwright 1.65.1 и Chrome for Testing 159.0.8154.6. Тест использует демонстрационную учётную запись и подставляет ответ HTTP 404 на чтение партнёрского профиля. Проверены один заголовок, пояснение о доступе и отсутствие кнопки запроса выплаты. Код завершения 0. [Исходный коммит приложения и сценария](https://github.com/booarkz-cpu/shop-by-boo/commit/8835859f92e70605c8f4e8e6b21e497893b762d5).

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [cabinet/partner-unavailable.png](cabinet/partner-unavailable.png) | Кабинет · /cabinet/ · 1280 × 720 | Пользователь открыл «Партнёрский кабинет». Под заголовком показано, что доступ подключает оператор магазина. | `c7e2f1168888536f16b06ea516d854e0c5d9dbd1812232c9d7bde55a773b2dc4` |

## Обновление баланса после принятой заявки

11 декабря 2026 года в тестовом Chromium проверен сценарий `partner can recover the balance with the keyboard after a confirmed withdrawal` на маршруте `/cabinet/`. Playwright подставил подтверждение заявки и ответ HTTP 503 при следующем чтении профиля. На снимке остались подтверждение и кнопка повторной загрузки. Нажатие Enter обновило баланс с 100 до 75 тестовых рублей и сохранило фокус в партнёрском разделе. Тест зарегистрировал одну отправку заявки и три чтения профиля. Денежные операции моделировались в браузере.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [cabinet/partner-balance-retry.png](cabinet/partner-balance-retry.png) | Кабинет · /cabinet/ · 896 × 222 | После принятия заявки и сбоя чтения видны подтверждение и повтор загрузки. Устаревший баланс и форма выплаты скрыты. | `1f13f100af4636a6e31f344290487a5bf00ee82260149321b8006a0cb62a2bd6` |

## Редактирование профиля и продление подписки

Съёмка 12 декабря 2026 года на изолированном тестовом VPS. Кабинет версии 21.5.1 собран поверх [исходного коммита](https://github.com/booarkz-cpu/shop-by-boo/commit/501a86d83282428958ffdb85621a3cb90035f1ca) с исправлением формата даты. Использовались Python 3.12.3, Node.js 24.19.0, Playwright 1.65.1 и Chrome for Testing 159.0.8154.6.
Профиль сохранён демонстрационной учётной записью. В сценарии продления Playwright моделирует данные подписки, тариф и ответ о списании. Проверены один запрос, тот же идентификатор подписки и увеличение срока на 30 дней. Два сценария прошли с кодом 0. Статус материалов — проверены.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [cabinet/profile-form.png](cabinet/profile-form.png) | Кабинет · /cabinet/ · 896 × 413 | В разделе «Безопасность» открыта форма изменения имени. Поле содержит демонстрационное имя. | `84248123ec776dc959f23023dee6ac0b0139727f5f40e10552f5e7050af6be52` |
| [cabinet/profile-saved.png](cabinet/profile-saved.png) | Кабинет · /cabinet/ · 896 × 298 | Сохранённое имя видно в профиле. Сервер записал его в отдельную базу SQLite и вернул подтверждение. | `3d1a0fb7452ede83a93a652b622dc0d609d8d76bad847299d9d8f72ae2261d42` |
| [cabinet/renewal-selection.png](cabinet/renewal-selection.png) | Кабинет · /cabinet/ · 1280 × 720 | Из обзора открыты тарифы. Выбрано продление текущей подписки и видна кнопка оплаты с демонстрационного баланса. | `526552a203cfd3fb9ebb8e3ee7713a38d5e203df5adead35fea7b7bfb3bd5d81` |
| [cabinet/renewal-result.png](cabinet/renewal-result.png) | Кабинет · /cabinet/ · 896 × 307 | Кабинет показывает подтверждение и 40 дней вместо 10. Браузер сверяет формат даты на русском, английском и украинском. | `3fe741bda59364ff5a46844a233e952db3755c7d5c8cc30dc8e9b0cd7d62431e` |

## Android 1.10.6

17 декабря 2026 года на эмуляторе Android 14 (API 34) проверена сборка клиента `1.10.6-preview` (1106). [Ветка кандидата](https://github.com/booarkz-cpu/shop-by-boo/commit/3d600c4bcd32fe994924a4ab7159c17d5685b48d) и [пробное слияние](https://github.com/booarkz-cpu/shop-by-boo/commit/f0990f2c20b6e060b8f1f22ca14092f59d94519d) содержат одно дерево Git. В [прогоне Android](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/49984329381/job/154072673590) прошли 30 из 30 тестов на эмуляторе. Снимки показывают выбор языка и добавление плитки. Подключение на физическом телефоне по этим кадрам оценить нельзя.

[Архив снимков](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/49984329381/artifacts/17084637655) и [результаты JUnit](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/49984329381/artifacts/17083824228) доступны в течение срока хранения GitHub Actions. Пять исходных PNG сохранены в репозитории без изменений.

| Снимок | Экран и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [client/settings-ru.png](client/settings-ru.png) | Настройки · RU · 1080 × 2146 | После выбора русского языка видны «Настройки», «Оформление» и «Соединение». Баннер содержит русский текст. | `d63963c09a85074c6b69a800ae6cfeabfc3c3a11811174c89a9b1d720238e9d4` |
| [client/settings-en.png](client/settings-en.png) | Настройки · EN · 1080 × 2146 | После переключения на английский видны Settings, Appearance и Connection. На баннере нет русского текста. | `84e09017145bba3fcf019222dd45ade8df97a9cc9ab6f4e0854f13eaf1da91d7` |
| [client/settings-uk.png](client/settings-uk.png) | Настройки · UK · 1080 × 2146 | После переключения на украинский видны «Налаштування», «Оформлення» и «З’єднання». На баннере нет русского текста. | `fa968017b29a92547344b48f073056014abda3024b0f071c5747d438d6b29ac2` |
| [client/quick-tile-system-request.png](client/quick-tile-system-request.png) | Соединение → запрос Android · 1080 × 2400 | После нажатия кнопки добавления Android показывает запрос для Corgi VPN. Можно отказаться или добавить плитку. | `7ca33cfa7cbeb81d655377f99a051778470568d806825771f2dd54ffd0cb1923` |
| [client/quick-tile-added.png](client/quick-tile-added.png) | Быстрые настройки Android · 1080 × 2400 | После подтверждения система вернула код 2. На панели появилась плитка Corgi VPN в состоянии Off. | `a8a110226c7efc5b9876ec85b1d4ef456b7185b4fdbe6250999ad17a91d31ec8` |

Для повторной проверки запустите [сценарий интерфейса](../../scripts/mobile/client-ui-e2e.sh) в [окружении Android CI](../../.github/workflows/android-client.yml). Тест [settingsArtworkFollowsTheChosenLanguage](../../apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/ClientScreensTest.kt) меняет язык приложения. Тест [systemDialogAddsTheTileAndReportsTheResult](../../apps/vpn-client/android/app/src/androidTest/java/shop/corgi/client/QuickTileInstrumentedTest.kt) проверяет системный запрос, результат добавления и наличие плитки на панели. Команда `python3 scripts/audit/check_screenshots.py --check` из корня проекта сверяет размер и хеш каждого файла с таблицей.

## Подключённый VPN в мобильном VPN Shop

Сборка 3.9.5 (3950), 20 декабря 2026 года. Сценарий проверяет состояние встроенного VPN на демонстрационных данных. Пробное слияние [22373e2](https://github.com/booarkz-cpu/shop-by-boo/commit/22373e2d280e21fc50f076456b2b95b42108e98e), [снимки GitHub Actions](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/50671063724).

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
| --- | --- | --- | --- |
| [Android](mobile/android-vpn-on.png) | Android-эмулятор · VPN · 1080 × 2400 | После подключения видны сообщение «VPN подключён» и кнопка «Отключить». | `d068afda3bee909fcae2eba03f4fd6483cfc20c1dc497a288c3bf4ffbbbe792f` |
| [iOS](mobile/ios-vpn-on.png) | iOS-симулятор · VPN · 1206 × 2622 | После подключения видны сообщение «VPN подключён» и кнопка «Отключить». | `939c0b67d6f52cd7c30aeaac59abfe46caa943f173b2f5394058eecde5ec5bcd` |

## Платежи в мобильном Lucy Admin

Сборка 3.9.5 (3950), 20 декабря 2026 года. Сценарий открывает демонстрационный список заказов. Пробное слияние [e62eec0](https://github.com/booarkz-cpu/shop-by-boo/commit/e62eec09322cec01e7feaa6a73911b582e883b2d), [снимки GitHub Actions](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/50676599499).

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
| --- | --- | --- | --- |
| [Android](mobile/android-admin-payments.png) | Android-эмулятор · Платежи · 1080 × 2400 | В верхней части списка виден оплаченный и исполненный заказ. | `d572fddd94e871c0c6db4c411bdae69bf1f433c3a7b3ce0b5e368802da3f5642` |
| [iOS](mobile/ios-admin-payments.png) | iOS-симулятор · Платежи · 1206 × 2622 | В заказе № 1283 отдельно видны отметки «Оплачен» и «Исполнение: Ошибка». | `926f2502acdd4cbe0b0100f26fb3a944bcf37e3b0919ea2f4c57d5df14660754` |

## Воспроизведение веб-сценариев

Из корня репозитория подготовьте Python-окружение backend и соберите интерфейсы. Тестовый сервер Playwright создаст отдельную временную базу и удалит её по завершении. Для системного Chromium укажите путь в `E2E_CHROMIUM_PATH`. По умолчанию используется Chromium из Playwright.

```bash
python -m pip install -r services/backend/requirements.txt -r services/backend/requirements-test.txt
npm ci --prefix apps/lucy-admin/web
npm ci --prefix apps/user-cabinet
npm run build --prefix apps/lucy-admin/web
NEXT_BASE_PATH=/cabinet npm run build --prefix apps/user-cabinet
export DOCUMENTATION_SCREENSHOTS="$PWD/docs/screenshots"
export PASSKEY_TEST_PYTHON="$(command -v python)"
cd apps/lucy-admin/web
npx playwright install chromium
npx playwright test cabinet-design.spec.ts preferences-help.spec.ts --grep "mobile cabinet|theme and language menus|field help opens" --reporter=line
npx playwright test cabinet-design.spec.ts --grep "mobile payments|without partner access|partner can recover" --reporter=line
npx playwright test cabinet-design.spec.ts --grep "profile can be renamed|renews the selected subscription" --reporter=line
npx playwright test support-attachments.spec.ts --reporter=line
```

В прогоне 10 декабря три сценария кабинета и настроек прошли с кодом 0. Снимки сохранены в момент, когда браузер проверил ожидаемое состояние.
