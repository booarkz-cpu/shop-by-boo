# Проверенные экраны кабинета и Lucy Admin

Съёмка 10 декабря 2026 года. Версия приложения 21.5.1, [исходный коммит](https://github.com/booarkz-cpu/shop-by-boo/commit/018b687f16740337943bf81f65cd913bbef71a3a). Playwright 1.65.1, Chromium 158.0.8127.0, Node.js 26.15.0 и Python 3.15.2. Браузер подключался к тестовой базе SQLite с демонстрационными учётными записями. На экране подключения показан веб-кабинет на ширине телефона.

| Снимок | Поверхность, маршрут и размер | Действие и результат | SHA-256 |
|---|---|---|---|
| [cabinet/ios-connection.png](cabinet/ios-connection.png) | Кабинет · /cabinet/ · 390 × 844 | Тестовый пользователь открыл «Подключение» и выбрал iOS. Показаны три шага, инструкция для iOS на русском. Этот же тест переключает язык на английский, украинский и обратно и сверяет текст для iOS. | `2ec4f88ca10a82550c5d5f7c75b4206a23e370cbc28a5c98bdfc03b027b715c1` |
| [admin/language-menu.png](admin/language-menu.png) | Lucy Admin · / · 1280 × 720 | Администратор выбрал светлую тему и английский язык. Меню открыто повторно. English отмечен как текущий язык. | `15fcf17fe7d68fe52f0e2fd36236242f1bebe0d0d6fc3d64fb04c5610b2088a9` |
| [admin/login-field-help.png](admin/login-field-help.png) | Lucy Admin · / · 390 × 844 | Фокус на поле Email показывает подсказку на русском. Тот же сценарий проверяет закрытие и повторный вызов касанием. | `cb761cdc37fce4bf4aa63431c3d009f51ec88706fde2f0169efa2ad1b4a37b88` |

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

## Воспроизведение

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
npx playwright test support-attachments.spec.ts --reporter=line
```

В прогоне 10 декабря три сценария кабинета и настроек прошли с кодом 0. Снимки сохранены в момент, когда браузер проверил ожидаемое состояние.
