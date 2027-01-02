> Текущий магазин v21.5.1: [общая документация](../../../docs/DOCUMENTATION.md). Следуйте текущему регламенту установки и границам готовности.

# VPN Shop by Corgi — Admin Panel

## Remna Dark interface (v28.4.0+)

Панель — приложение **Next.js 16** (App Router, `output: "export"`): `npm run build` создаёт статический `dist/`, который отдаёт прежний nginx-образ. Весь интерфейс рендерится в браузере (`src/app/page.tsx` подключает `src/main.tsx` без SSR): cookie-сессия, CSRF и WebAuthn работают как раньше. После сборки `../../user-cabinet/scripts/csp-externalize.mjs` переносит inline-скрипты Next.js в `_next/static/csp/`, чтобы CSP `script-src 'self'` оставалась строгой. Браузерные тесты запускаются под той же политикой.

Палитра Remna Dark: фон `#090D16`, карточки `#0F172A`, границы slate, ярко-синие основные кнопки с белым текстом, полупрозрачные вторичные. Светлая тема сохранена. Шрифты Inter и JetBrains Mono поставляются из npm-пакетов (без внешних CDN).

- `src/admin-shell.tsx` — фиксированный sidebar на ПК со сворачиванием в icon-rail (выбор запоминается), drawer на экранах до 1050 px по кнопке ☰, backdrop, Escape, блокировка прокрутки, командная палитра ⌘K с клавиатурной навигацией, skeleton разделов.
- `src/dashboard.tsx` — плашка состояния, плитки метрик (2×2 на телефоне, 4×1 на ПК), KPI-полоса, «Обновить» и выпадающее меню «Действия», поиск с лупой и сегментированный фильтр серверов, состояние API/БД/Redis/Remnawave, быстрые действия.
- `src/components/ui/` — `Button`, `DropdownMenu` (+ `Item`/`Separator`), `Select`, `Tooltip`, `Skeleton`, `Segmented`, `StatusDot`/`StatusBadge`, `SearchInput`; strict TypeScript (`tsconfig.ui.json`).
- `src/sections.ts` — карта панели: группы, названия и описания всех разделов; из неё строятся меню, страница «Все разделы» (`src/admin-hub.tsx`), заголовки разделов и быстрый поиск.
- `src/history-import.tsx` — перенос истории подписок и платежей со сверкой и откатом ([регламент](../../../docs/ru/HISTORY_IMPORT_CURRENT.md)).

`SelectField` сохраняет скрытый нативный элемент и существующие обработчики форм. Видимый элемент — Radix combobox.

`FieldHints` добавляет `aria-description`, `title` и кнопку помощи каждому видимому редактируемому полю. Подсказки доступны на русском и английском, а на экране входа также на украинском. Они открываются при фокусе или нажатии, закрываются Escape и помещаются в границах экрана.

Раздел **Система → Настройки без перезапуска** использует `src/runtime-settings.tsx` ([операторская инструкция](../../../docs/ru/RUNTIME_SETTINGS_CURRENT.md)).

Команды: `npm run dev` (порт 5173), `npm run typecheck`, `npm run build`, `npm run test:e2e`. Браузерные регрессии: `e2e/remna-design.spec.ts`, `e2e/cabinet-design.spec.ts` (кабинет и Telegram Mini App), `e2e/history-import.spec.ts`, `e2e/preferences-help.spec.ts` и сценарии редакторов. Для e2e кабинет собирается с `NEXT_BASE_PATH=/cabinet`.

## Проверенный внешний вид

Скриншоты сняты с изолированного браузерного стенда текущего кода, без production-данных:

- [Все разделы](../../../screenshots/admin_panel/00_all_sections.png), [поиск по задаче](../../../screenshots/admin_panel/74_command_search.png), [быстрый поиск Ctrl+K](../../../screenshots/admin_panel/74_command_search.png), [светлая тема](../../../screenshots/admin_panel/variants/light-panel.png)
- [Главная](../../../screenshots/admin_panel/02_dashboard.png), [Тарифы](../../../screenshots/admin_panel/15_plans.png), [Конструктор тарифов](../../../screenshots/admin_panel/16_constructor.png), [Акции и рассылки](../../../screenshots/admin_panel/26_marketing.png), [Меню бота и Mini App](../../../screenshots/admin_panel/33_content.png), [Настройки без перезапуска](../../../screenshots/admin_panel/54_runtimeSettings.png), [Роли и администраторы](../../../screenshots/admin_panel/68_admins.png), [Сеть узлов](../../../screenshots/admin_panel/46_networkIntel.png)
- Телефон: [Все разделы](../../../screenshots/admin_panel/variants/phone-all-sections.png), [выдвижное меню](../../../screenshots/admin_panel/variants/phone-menu.png), [форма](../../../screenshots/admin_panel/variants/phone-runtimeSettings.png)
- [Вход](../../../screenshots/admin_panel/01_login.png)
- [Кабинет: обзор](../../../screenshots/storefront_user/03_overview.png), [тарифы](../../../screenshots/storefront_user/04_plans.png)
- [Mini App](../../../docs/img/miniapp-overview.png)

Разделы, кнопки и подписи полей описаны в [руководстве по админ-панели](../../../docs/ru/ADMIN_PANEL_CURRENT.md). Скриншоты снимает `node scripts/screenshots-catalog.mjs "$PWD/.."` на тестовом стенде ([как](../../../docs/ru/ADMIN_PANEL_CURRENT.md)).

## Branding

В разделе **Брендинг панели** администратор с permission `manage_content` может задать:

- название веб-панели;
- логотип PNG/JPEG/WEBP;
- favicon PNG/JPEG/WEBP;
- тему по умолчанию: светлая или тёмная.

Изображения проходят bounded upload, декодирование и повторное кодирование в PNG на сервере. Исходное имя файла не используется для storage.

## Theme

Тема выбирается в выпадающем меню верхней панели. Выбор пользователя хранится локально в браузере; server-side `theme_default` используется как default для новых/очищенных browser sessions.

## Language

Меню языка в шапке предлагает русский, английский и «Українська (частково)». Украинский перевод доступен для входа, настроек языка и темы, главной страницы и раздела «Платежи», включая таблицу, сверку, повторное подтверждение и повтор выдачи доступа. В «Журнале ошибок» переведены таблица, раскрытие стека и повтор загрузки. Тексты записей показаны в исходном виде. В «Пуле автовыбора» переведены таблица узлов, настройки плитки, сводка и подтверждения сброса шаблона и удаления плитки. В разделе «Состояние системы» переведены статусы проверок, время, кнопки и сводка. Подробности диагностики отображаются в исходном виде. Даты используют формат выбранного языка и часовой пояс браузера. Остальные непереведённые строки отображаются на русском. Явный выбор сохраняется в браузере (ключ `rw_lang`). Пока выбор не сделан, панель открывается на английском в англоязычном браузере и на русском в остальных. Серверный `DEFAULT_LANGUAGE` задаёт запасной язык Mini App и бота.

The header language menu offers Russian, English and “Українська (частково)”. Ukrainian covers sign-in, language and theme settings, the dashboard and the Payments section, including the table, reconciliation, step-up confirmation and fulfilment retry. The error journal localizes the table, stack trace controls and the retry action. Log entries retain their original text. The auto-selection pool localizes the node table, tile settings, summary and confirmation prompts for resetting the template or removing the tile. System health localizes check states, timestamps, buttons and the summary. Diagnostic details retain their original text. Dates follow the selected language and the browser time zone. Untranslated strings remain in Russian. The browser stores an explicit choice under `rw_lang`. Without a saved choice, the console opens in English in English-language browsers and in Russian elsewhere.

Меню мови пропонує російську, англійську та «Українська (частково)». Українською доступні вхід, налаштування мови й теми, головна сторінка й розділ «Платежі», зокрема таблиця, звірка, повторне підтвердження та повтор надання доступу. У журналі помилок перекладено таблицю, керування стеком викликів і повторне завантаження. Текст записів показано без змін. У пулі автовибору перекладено таблицю вузлів, налаштування плитки, зведення й підтвердження скидання шаблону та видалення плитки. У розділі «Стан системи» перекладено стани перевірок, час, кнопки й зведення. Подробиці діагностики показано без змін. Дати використовують формат вибраної мови й часовий пояс браузера. Решта неперекладених рядків відображається російською.

## 3.1.6

Контейнер панели отвечает на HTTP. `https://admin.<домен>` больше не остаётся на 502 из-за read-only корня nginx.

The panel container answers HTTP. `https://admin.<domain>` no longer stays on 502 because of the nginx read-only root.

## 3.1.5

Панель 3.1.5 не меняет экраны. Контейнер nginx больше не падает на `Read-only file system`, поэтому `https://admin.<домен>` открывается после установки.

The 3.1.5 panel does not change the screens. The nginx container no longer crashes on `Read-only file system`, so `https://admin.<domain>` opens after install.

## 3.1.4

Установщик 3.1.4 не меняет панель. Первый запуск больше не роняет API из-за двух одновременных миграций.

Installer 3.1.4 does not change the panel. The first boot no longer drops the API because of two migrations at once.

## 3.1.3

Установщик 3.1.3 не меняет панель. Команда `curl | bash` на сервере снова задаёт вопросы с терминала SSH.

Installer 3.1.3 does not change the panel. `curl | bash` on the server asks questions from the SSH terminal again.

## 3.1.2

Обзор показывает только общее число пользователей Remnawave. Карточка пользователя не содержит ссылку подписки и пароли протоколов. Подписка и ключи открываются ролям с правом `users.keys`. Поля ошибок в заданиях, копиях и состоянии показывают `unavailable`. Журнал аудита не отдаёт текст исключения из JSON.

Overview shows only the Remnawave user total. The user card omits the subscription URL and protocol passwords. The subscription and keys open for roles with `users.keys`. Error fields on jobs, backups, and status show `unavailable`. The audit log does not return exception text from JSON.

## 3.1.1

Вкладка **Проверка тестового контура** требует флажок **Подтверждаю sandbox-ключи**. Пустое поле секрета, Shop ID или Merchant ID при повторном сохранении оставляет записанное значение. Журнал показывает строку `[CHECKOUT]`. Реальные платежи открыты с момента установки; на вкладке **Безопасность** есть аварийные кнопки **Остановить приём платежей** и **Открыть реальные платежи**.

**Проверка тестового контура** (Staging checks) requires **Подтверждаю sandbox-ключи** (I confirm these are sandbox keys). A blank secret, Shop ID, or Merchant ID on a later save keeps the stored value. The log shows a `[CHECKOUT]` line. Real payments are open from the first start; **Безопасность** (Security) has the emergency buttons **Остановить приём платежей** (stop payments) and **Открыть реальные платежи** (open real payments).

## 3.1.0

Карточка приложения показывает контрольную сумму SHA-256, когда файл загружен. Публичный список тарифов её не касается: идентификатор профиля Remnawave в ответе покупателя отсутствует.

An app card shows the SHA-256 checksum when a file is uploaded. The public plan list is separate: the buyer response does not include the Remnawave profile id.

## 3.0.1

Повторная оплата с баланса в течение 30 секунд не создаёт второе списание. Загрузка пакета по-прежнему проверяет `manage_content` до чтения файла.

A second wallet payment within 30 seconds does not create another debit. A package upload still checks `manage_content` before the file is read.

## 3.0.0-realise

Загрузка APK или IPA на карточку принимает файл до 80 МБ при `Content-Length`. Сессия без `manage_content` получает отказ до чтения файла.

An APK or IPA upload accepts a file up to 80 MB when `Content-Length` is set. A session without `manage_content` is rejected before the file is read.

## Скачивание / Downloads

Вкладка **Приложения** загружает APK и IPA, меняет тексты карточек и показывает ссылку на приложение администратора. Кабинет покупателя получает ссылку только на включённые карточки покупателя.

The **Приложения** tab uploads an APK or IPA, edits the card texts and shows the administrator app link. The buyer cabinet receives a link only for enabled buyer cards.

## Рассылка / Broadcast

Раздел **Маркетинг** ставит HTML-рассылку в очередь бота. Аудитория: все с Telegram, активная подписка или без активной подписки. Кнопка и картинка — HTTPS. Повтор продолжает счётчик. Подробности — `INSTRUCTION.md`, раздел 9.10.

The **Marketing** section queues an HTML broadcast for the bot. The audience is everyone with Telegram, an active subscription, or no active subscription. A button and an image use HTTPS. Retry continues the counter. Details are in `INSTRUCTION.md`, section 9.10.

## Стиль push-уведомлений / Push notification style

В группе **Бот и кабинет** откройте **Приложения: стиль push-уведомлений**, нажмите **Стандартный стиль** и подтвердите сброс. Панель показывает результат после ответа сервера. При отказе кнопки снова доступны, а черновик остаётся в форме.

In **Bot and cabinet**, open **Apps: push notification style**, choose **Restore default style**, and confirm. The panel reports the result when the server responds. If the request fails, the controls are available again and your draft stays in the form.
