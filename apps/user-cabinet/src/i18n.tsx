import React, {createContext, useContext, useEffect, useLayoutEffect, useRef, useState} from "react";

export type Lang = "ru" | "en" | "uk";

export const EN: Record<string, string> = {
  "Загрузка чеков…": "Loading receipts…",
  "Не удалось загрузить чеки.": "Could not load receipts.",
  "Чеки": "Receipts",
  "возврат": "refund",
  "оплата": "payment",
  "Открыть чек": "Open receipt",
  "чек отправлен на почту": "receipt sent by email",
  "Восстановить загруженные файлы": "Restore uploaded files",
  "Убрать из сообщения": "Remove from message",
  "Вложения · PNG, JPEG, PDF, TXT · до 2 МБ": "Attachments · PNG, JPEG, PDF, TXT · up to 2 MB",
  "Загрузка вложений…": "Loading attachments…",
  "КБ": "KB",
  "Файл должен быть не более 2 МБ": "Files must be 2 MB or smaller.",
  "К сообщению можно прикрепить до трёх файлов": "You can attach up to three files to a message.",
  "Не удалось прочитать файл": "Could not read the file.",
  "Удалите лишние файлы: к сообщению можно прикрепить до трёх вложений": "Remove extra files. A message can have up to three attachments.",
  "Вы уже ответили на этот опрос": "You have already answered this survey.",
  "Опрос ещё не начался, завершён или достиг лимита": "This survey has not started yet, has ended, or has reached its response limit.",
  "Опрос не найден": "Survey not found.",
  "Введите текст ответа": "Enter your answer.",
  "Некорректные варианты ответа": "The selected answers are invalid.",
  "Выберите один вариант": "Select one option.",
  "Награда уже зафиксирована; требуется сверка истории": "The reward has already been recorded and its history needs to be checked.",
  "Акция не найдена": "Promotion not found.",
  "Аккаунт недоступен": "This account is unavailable.",
  "Доступ ограничен": "Access is restricted.",
  "Магазин на обслуживании": "The store is undergoing maintenance.",
  "Акция ещё не началась, завершена или достигла лимита": "This promotion has not started yet, has ended, or has reached its entry limit.",
  "Сначала подтвердите email": "Verify your email before entering.",
  "Для участия нужна действующая подписка": "You need an active subscription to enter.",
  "Валюта награды недоступна": "The reward currency is unavailable.",
  "Награда уже зафиксирована; требуется сверка": "The reward has already been recorded and needs to be checked.",
  "Бюджет акции исчерпан": "The promotion’s reward budget has been used up.",
  "Конкурсы и призы": "Contests and prizes",
  "Участие бесплатно, один раз на аккаунт. Награда зачисляется на внутренний баланс магазина. Для участия подтвердите email.": "Entry is free and limited to once per account. Rewards are credited to your store balance. Verify your email to enter.",
  "Опубликованных акций пока нет.": "There are no published promotions yet.",
  "Обновить результаты": "Refresh results",
  "Участие открыто": "Open for entries",
  "Скоро": "Coming soon",
  "Участие завершено": "Entries closed",
  "Лимит участников": "Entry limit reached",
  "Акция закрыта": "Promotion closed",
  "Розыгрыш завершён": "Draw complete",
  "Вы участвуете": "You have entered",
  "Вы выиграли": "You won",
  "Без награды": "No prize",
  "Участие недоступно": "Ineligible",
  "{count}/{max} участников": "Participants: {count}/{max}",
  "До {date}": "Ends {date}",
  "нужна действующая подписка": "active subscription required",
  "Победителей: не более {count}. Награда каждому: {amount} {currency}. После окончания оператор проведёт один розыгрыш среди доступных аккаунтов.": "Up to {count} winners. Each receives {amount} {currency}. After entries close, the operator holds one draw among eligible accounts.",
  "Колесо призов": "Prize wheel",
  "{amount} {currency} · вероятность {odds}%": "{amount} {currency} · chance {odds}%",
  "Награду определяет сервер. Повтор запроса возвращает тот же результат.": "The server determines the reward. Retrying returns the same result.",
  "начислено {amount} {currency}": "credited {amount} {currency}",
  "Отправка…": "Submitting…",
  "Получить результат колеса": "Spin the prize wheel",
  "Участвовать бесплатно": "Enter for free",
  "Опросы": "Surveys",
  "Ответы отправляются один раз. Условия участия и награда указаны в карточке.": "You can submit your answers once. Each survey lists its eligibility requirements and reward.",
  "Опубликованных опросов пока нет.": "There are no published surveys yet.",
  "Доступен": "Open",
  "Скоро начнётся": "Starts soon",
  "Завершён": "Closed",
  "до": "until",
  "ответов": "responses",
  "Награда: {amount} {currency} на баланс магазина.": "Reward: {amount} {currency} in store credit.",
  "Условия": "Requirements",
  "подтверждённый email": "verified email",
  "действующая подписка": "active subscription",
  "Ответ принят.": "Response received.",
  "Начислено {amount} {currency}.": "Credited {amount} {currency}.",
  "Ваш ответ": "Your answer",
  "Отправить ответы": "Submit answers",
  "Ответьте на каждый вопрос": "Answer every question",
  "Результаты опроса": "Survey results",
  "Результаты": "Results",
  "Текстовых ответов: {count}. Тексты доступны только оператору.": "Text responses: {count}. Only the operator can read them.",
  "Показать ещё": "Show more",
  "Оцените ответ по обращению #{id}": "Rate the reply to ticket #{id}",
  "Оценка {score} из {max}": "Rating {score} out of {max}",
  "Порекомендуете нас другу?": "Would you recommend us to a friend?",
  "0 — точно нет, 10 — обязательно.": "0 means definitely not, 10 means definitely yes.",
  "Комментарий (необязательно)": "Comment (optional)",
  "Спасибо за оценку!": "Thank you for your rating!",
  "Не получилось сохранить оценку": "Could not save your rating",
  "Шаги подключения": "Connection steps",
  "Платформа": "Platform",
  "Установите приложение": "Install the app",
  "Добавьте подписку": "Add your subscription",
  "Подключитесь": "Connect",
  "Скопируйте ссылку или отсканируйте QR-код, затем импортируйте профиль из буфера обмена.": "Copy the link or scan the QR code, then import the profile from the clipboard.",
  "Выберите сервер и включите соединение. Обновляйте подписку в клиенте после продления.": "Choose a server and connect. Refresh the subscription in your app after renewal.",
  "Ссылка личная: не публикуйте её — по ней подключаются ваши устройства.": "Keep this link private. Your devices use it to connect.",
  "QR-код вашей подписки": "Your subscription QR code",
  "Сканируйте в VPN-клиенте": "Scan with your VPN app",
  "Сменить язык": "Change language",
  "Коротко о тарифах": "Plans at a glance",
  "Лимит устройств по настройке сервиса": "Device limit set by the service",
  "устройство": "device",
  "устройства": "devices",
  "устройств": "devices",
  "ГБ трафика": "GB of traffic",
  "Безлимитный трафик": "Unlimited traffic",
  "Проверьте подключение до покупки подписки.": "Try the connection before buying a subscription.",
  "Одна подписка для нескольких телефонов и компьютеров.": "One subscription for several phones and computers.",
  "Подключите телефон и ноутбук по одной подписке.": "Connect your phone and laptop with one subscription.",
  "За устройство дешевле, чем Lucy Max.": "Costs less per device than Lucy Max.",
  "Самая низкая цена за день": "Lowest price per day",
  "Перейти к пробному периоду": "View free trial",
  "Сравнить тарифы": "Compare plans",
  "Сравнение тарифов": "Plan comparison",
  "Тариф": "Plan",
  "Срок, дни": "Duration, days",
  "Трафик, ГБ": "Traffic, GB",
  "Цена за срок": "Price for the term",
  "За устройство за срок": "Per device for the term",
  "Бесплатно": "Free",
  "Цены указаны до применения промокода.": "Prices are shown before promo codes.",
  "Личный кабинет": "Account",
  "Реферальная программа": "Referral program",
  "Магазин VPN": "VPN shop",
  "Вход": "Sign in",
  "Регистрация": "Sign up",
  "Электронная почта": "Email",
  "Пароль": "Password",
  "Войти": "Sign in",
  "Создать аккаунт": "Create account",
  "Уже есть аккаунт? Войти": "Already have an account? Sign in",
  "Нет аккаунта? Зарегистрироваться": "No account? Sign up",
  "Войти через Telegram": "Sign in with Telegram",
  "Войти через Яндекс": "Sign in with Yandex",
  "Войти через VK": "Sign in with VK",
  "Обзор": "Overview",
  "Тарифы": "Plans",
  "Пробный период": "Trial",
  "Пробный период уже использован": "You have already used your free trial.",
  "Пробный период недоступен при действующей подписке": "The free trial is unavailable while you have an active subscription.",
  "Подключение": "Connection",
  "Поддержка": "Support",
  "Серверы": "Servers",
  "Конструктор тарифов": "Plan builder",
  "Устройства": "Devices",
  "Трафик": "Traffic",
  "Срок": "Duration",
  "Безлимит": "Unlimited",
  "Онлайн": "Online",
  "Офлайн": "Offline",
  "Отключён": "Disabled",
  "Неизвестно": "Unknown",
  "Нет узлов": "No nodes",
  "Remnawave недоступен": "Remnawave is unavailable",
  "Статус узлов без адресов и служебных данных": "Node status without addresses or internal data",
  "Соберите тариф: устройства, трафик и срок": "Build a plan: devices, traffic and duration",
  "Подписка": "Subscription",
  "Статус": "Status",
  "Активна": "Active",
  "Неактивна": "Inactive",
  "Нет активной подписки": "No active subscription",
  "Истекает": "Expires",
  "Кошелёк": "Wallet",
  "Реферальный баланс": "Referral balance",
  "Баланс кошелька": "Wallet balance",
  "Промокод": "Promo code",
  "Оплатить": "Pay",
  "С баланса": "Pay from balance",
  "Платёж создан": "Payment created",
  "Оплачено с баланса": "Paid from balance",
  "Активировать пробный период": "Activate trial",
  "Пробный период активирован": "Trial activated",
  "дней": "days",
  "Ссылка подписки": "Subscription link",
  "Копировать ссылку": "Copy link",
  "Скопировано": "Copied",
  "Инструкции по устройствам": "Device guides",
  "Тема": "Subject",
  "Сообщение": "Message",
  "Создать тикет": "Create ticket",
  "Тикет создан": "Ticket created",
  "Выйти": "Sign out",
  "Язык": "Language",
  "Загрузка…": "Loading…",
  "Выберите тариф": "Choose a plan",
  "Провайдер оплаты": "Payment provider",
  "Сохранить": "Save",
  "Отмена": "Cancel",
  "Ошибка": "Error",
  "Разделы кабинета": "Account sections",
  "Telegram WebApp initData недоступен": "Telegram WebApp initData is unavailable",
  "Добро пожаловать": "Welcome",
  "Управляйте подпиской, тарифами и подключением": "Manage your subscription, plans and connection",
  "Безопасный доступ к сети": "Secure network access",
  "Пользовательский раздел": "Custom section",
  "Ссылка подписки пока недоступна": "Subscription link is not available yet",
  "Выберите тариф для пробного периода": "Select a plan for the trial",
  "дней бесплатно": "free days",
  "Подписка и балансы вашего аккаунта": "Your subscription and balances",
  "Выберите тариф и способ оплаты": "Choose a plan and payment method",
  "Создайте обращение в службу поддержки": "Create a support request",
  "Ссылка подписки и инструкции по устройствам": "Subscription link and device guides",
  "или": "or",
  "Код": "Code",
  "Установите совместимый VPN-клиент, импортируйте ссылку подписки и подключитесь.": "Install a compatible VPN client, import the subscription URL, then connect.",
  "Установите совместимый VPN-клиент из App Store, импортируйте ссылку подписки и подключитесь.": "Install a compatible VPN client from the App Store, import the subscription URL, then connect.",
  "Откройте VPN-клиент на ТВ, добавьте подписку по ссылке или QR и активируйте профиль.": "Open the VPN client on your TV, add the subscription via link or QR, then activate the profile.",
  "Установите клиент для Windows, импортируйте ссылку подписки и включите соединение.": "Install a Windows VPN client, import the subscription URL, then enable the connection.",
  "Установите клиент для macOS, импортируйте ссылку подписки и подключитесь.": "Install a macOS VPN client, import the subscription URL, then connect.",
  "Установите клиент для Linux, импортируйте ссылку подписки через конфиг или URI.": "Install a Linux VPN client and import the subscription URL via config or URI.",
  "Use your compatible VPN client and import the subscription URL.": "Use your compatible VPN client and import the subscription URL.",
  "Приложения": "Apps",
  "Для Android и iOS есть отдельные приложения магазина.": "Separate shop apps are available for Android and iOS.",
  "Открыть": "Open",
  "Скачать": "Download",
  "Скачать по ссылке": "Download from link",
  "Скачать подписку": "Download subscription",
  "Контрольная сумма": "Checksum",
};

export const UK: Record<string, string> = {
  "Загрузка чеков…": "Завантаження чеків…",
  "Не удалось загрузить чеки.": "Не вдалося завантажити чеки.",
  "Чеки": "Чеки",
  "возврат": "повернення",
  "оплата": "оплата",
  "Открыть чек": "Відкрити чек",
  "чек отправлен на почту": "чек надіслано електронною поштою",
  "Восстановить загруженные файлы": "Відновити завантажені файли",
  "Убрать из сообщения": "Прибрати з повідомлення",
  "Вложения · PNG, JPEG, PDF, TXT · до 2 МБ": "Вкладення · PNG, JPEG, PDF, TXT · до 2 МБ",
  "Загрузка вложений…": "Завантаження вкладень…",
  "КБ": "КБ",
  "Файл должен быть не более 2 МБ": "Розмір файлу має бути не більше 2 МБ.",
  "К сообщению можно прикрепить до трёх файлов": "До повідомлення можна прикріпити щонайбільше три файли.",
  "Не удалось прочитать файл": "Не вдалося прочитати файл.",
  "Удалите лишние файлы: к сообщению можно прикрепить до трёх вложений": "Видаліть зайві файли. До повідомлення можна прикріпити щонайбільше три вкладення.",
  "Вы уже ответили на этот опрос": "Ви вже відповіли на це опитування.",
  "Опрос ещё не начался, завершён или достиг лимита": "Опитування ще не почалося, уже завершилося або досягло ліміту відповідей.",
  "Опрос не найден": "Опитування не знайдено.",
  "Введите текст ответа": "Введіть текст відповіді.",
  "Некорректные варианты ответа": "Вибрано неприпустимі варіанти відповіді.",
  "Выберите один вариант": "Виберіть один варіант.",
  "Награда уже зафиксирована; требуется сверка истории": "Винагороду вже зареєстровано, потрібно звірити історію нарахувань.",
  "Акция не найдена": "Акцію не знайдено.",
  "Аккаунт недоступен": "Цей обліковий запис недоступний.",
  "Доступ ограничен": "Доступ обмежено.",
  "Магазин на обслуживании": "У магазині тривають технічні роботи.",
  "Акция ещё не началась, завершена или достигла лимита": "Акція ще не почалася, уже завершилася або досягла ліміту учасників.",
  "Сначала подтвердите email": "Підтвердьте електронну адресу, щоб взяти участь.",
  "Для участия нужна действующая подписка": "Для участі потрібна чинна підписка.",
  "Валюта награды недоступна": "Валюта винагороди недоступна.",
  "Награда уже зафиксирована; требуется сверка": "Винагороду вже зареєстровано, потрібна звірка.",
  "Бюджет акции исчерпан": "Бюджет винагород цієї акції вичерпано.",
  "Конкурсы и призы": "Конкурси та призи",
  "Участие бесплатно, один раз на аккаунт. Награда зачисляется на внутренний баланс магазина. Для участия подтвердите email.": "Участь безкоштовна, один раз на обліковий запис. Винагороду зараховують на баланс магазину. Для участі підтвердьте електронну пошту.",
  "Опубликованных акций пока нет.": "Опублікованих акцій поки немає.",
  "Обновить результаты": "Оновити результати",
  "Участие открыто": "Участь відкрита",
  "Скоро": "Незабаром",
  "Участие завершено": "Участь завершено",
  "Лимит участников": "Досягнуто ліміту учасників",
  "Акция закрыта": "Акцію закрито",
  "Розыгрыш завершён": "Розіграш завершено",
  "Вы участвуете": "Ви берете участь",
  "Вы выиграли": "Ви виграли",
  "Без награды": "Без винагороди",
  "Участие недоступно": "Участь недоступна",
  "{count}/{max} участников": "Учасників: {count}/{max}",
  "До {date}": "До {date}",
  "нужна действующая подписка": "потрібна чинна підписка",
  "Победителей: не более {count}. Награда каждому: {amount} {currency}. После окончания оператор проведёт один розыгрыш среди доступных аккаунтов.": "Переможців: до {count}. Винагорода кожному: {amount} {currency}. Після завершення оператор проведе один розіграш серед учасників, які відповідають умовам.",
  "Колесо призов": "Колесо призів",
  "{amount} {currency} · вероятность {odds}%": "{amount} {currency} · імовірність {odds}%",
  "Награду определяет сервер. Повтор запроса возвращает тот же результат.": "Винагороду визначає сервер. Повторний запит повертає той самий результат.",
  "начислено {amount} {currency}": "нараховано {amount} {currency}",
  "Отправка…": "Надсилання…",
  "Получить результат колеса": "Крутити колесо призів",
  "Участвовать бесплатно": "Взяти участь безкоштовно",
  "Опросы": "Опитування",
  "Ответы отправляются один раз. Условия участия и награда указаны в карточке.": "Відповіді можна надіслати один раз. Умови участі та винагороду зазначено в картці опитування.",
  "Опубликованных опросов пока нет.": "Опублікованих опитувань поки немає.",
  "Доступен": "Доступне",
  "Скоро начнётся": "Скоро почнеться",
  "Завершён": "Завершено",
  "до": "до",
  "ответов": "відповідей",
  "Награда: {amount} {currency} на баланс магазина.": "Винагорода: {amount} {currency} на баланс магазину.",
  "Условия": "Умови",
  "подтверждённый email": "підтверджена електронна пошта",
  "действующая подписка": "чинна підписка",
  "Ответ принят.": "Відповідь прийнято.",
  "Начислено {amount} {currency}.": "Нараховано {amount} {currency}.",
  "Ваш ответ": "Ваша відповідь",
  "Отправить ответы": "Надіслати відповіді",
  "Ответьте на каждый вопрос": "Дайте відповідь на кожне запитання",
  "Результаты опроса": "Результати опитування",
  "Результаты": "Результати",
  "Текстовых ответов: {count}. Тексты доступны только оператору.": "Текстових відповідей: {count}. Їх може прочитати лише оператор.",
  "Повторить загрузку": "Повторити завантаження",
  "Показать ещё": "Показати ще",
  "Не удалось загрузить раздел": "Не вдалося завантажити розділ",
  "Оцените ответ по обращению #{id}": "Оцініть відповідь на звернення №{id}",
  "Оценка {score} из {max}": "Оцінка {score} з {max}",
  "Порекомендуете нас другу?": "Чи порекомендуєте ви нас другу?",
  "0 — точно нет, 10 — обязательно.": "0 — точно ні, 10 — обов’язково.",
  "Комментарий (необязательно)": "Коментар (необов’язково)",
  "Спасибо за оценку!": "Дякуємо за оцінку!",
  "Не получилось сохранить оценку": "Не вдалося зберегти оцінку",
  "Шаги подключения": "Кроки підключення",
  "Платформа": "Платформа",
  "Установите приложение": "Установіть застосунок",
  "Добавьте подписку": "Додайте підписку",
  "Подключитесь": "Підключіться",
  "Скопируйте ссылку или отсканируйте QR-код, затем импортируйте профиль из буфера обмена.": "Скопіюйте посилання або відскануйте QR-код, а потім імпортуйте профіль із буфера обміну.",
  "Выберите сервер и включите соединение. Обновляйте подписку в клиенте после продления.": "Виберіть сервер і підключіться. Після продовження оновіть підписку в застосунку.",
  "Ссылка личная: не публикуйте её — по ней подключаются ваши устройства.": "Зберігайте це посилання в таємниці. Ваші пристрої використовують його для підключення.",
  "QR-код вашей подписки": "QR-код вашої підписки",
  "Сканируйте в VPN-клиенте": "Відскануйте у VPN-клієнті",
  "Сменить язык": "Змінити мову",
  "Коротко о тарифах": "Коротко про тарифи",
  "Лимит устройств по настройке сервиса": "Ліміт пристроїв визначає сервіс",
  "устройство": "пристрій",
  "устройства": "пристрої",
  "устройств": "пристроїв",
  "ГБ трафика": "ГБ трафіку",
  "Безлимитный трафик": "Трафік без обмежень",
  "Проверьте подключение до покупки подписки.": "Перевірте підключення перед покупкою підписки.",
  "Одна подписка для нескольких телефонов и компьютеров.": "Одна підписка для кількох телефонів і комп’ютерів.",
  "Подключите телефон и ноутбук по одной подписке.": "Підключіть телефон і ноутбук за однією підпискою.",
  "За устройство дешевле, чем Lucy Max.": "За пристрій дешевше, ніж Lucy Max.",
  "Самая низкая цена за день": "Найнижча ціна за день",
  "Перейти к пробному периоду": "Перейти до пробного періоду",
  "Сравнить тарифы": "Порівняти тарифи",
  "Сравнение тарифов": "Порівняння тарифів",
  "Тариф": "Тариф",
  "Срок, дни": "Строк, дні",
  "Трафик, ГБ": "Трафік, ГБ",
  "Цена за срок": "Ціна за строк",
  "За устройство за срок": "За пристрій за строк",
  "Бесплатно": "Безкоштовно",
  "Цены указаны до применения промокода.": "Ціни вказано до застосування промокоду.",
  "Личный кабинет": "Особистий кабінет",
  "Реферальная программа": "Реферальна програма",
  "Магазин VPN": "Магазин VPN",
  "Вход": "Вхід",
  "Регистрация": "Реєстрація",
  "Электронная почта": "Електронна пошта",
  "Пароль": "Пароль",
  "Войти": "Увійти",
  "Создать аккаунт": "Створити акаунт",
  "Уже есть аккаунт? Войти": "Вже є акаунт? Увійти",
  "Нет аккаунта? Зарегистрироваться": "Немає акаунта? Зареєструватися",
  "Войти через Telegram": "Увійти через Telegram",
  "Войти через Яндекс": "Увійти через Яндекс",
  "Войти через VK": "Увійти через VK",
  "Обзор": "Огляд",
  "Тарифы": "Тарифи",
  "Пробный период": "Пробний період",
  "Пробный период уже использован": "Ви вже використали пробний період.",
  "Пробный период недоступен при действующей подписке": "Пробний період недоступний, поки у вас діє підписка.",
  "Подключение": "Підключення",
  "Поддержка": "Підтримка",
  "Серверы": "Сервери",
  "Конструктор тарифов": "Конструктор тарифів",
  "Устройства": "Пристрої",
  "Трафик": "Трафік",
  "Срок": "Термін",
  "Безлимит": "Безліміт",
  "Онлайн": "Онлайн",
  "Офлайн": "Офлайн",
  "Отключён": "Вимкнено",
  "Неизвестно": "Невідомо",
  "Нет узлов": "Немає вузлів",
  "Remnawave недоступен": "Remnawave недоступний",
  "Статус узлов без адресов и служебных данных": "Статус вузлів без адрес і службових даних",
  "Соберите тариф: устройства, трафик и срок": "Зберіть тариф: пристрої, трафік і термін",
  "Подписка": "Підписка",
  "Статус": "Статус",
  "Активна": "Активна",
  "Неактивна": "Неактивна",
  "Нет активной подписки": "Немає активної підписки",
  "Истекает": "Спливає",
  "Кошелёк": "Гаманець",
  "Реферальный баланс": "Реферальний баланс",
  "Баланс кошелька": "Баланс гаманця",
  "Промокод": "Промокод",
  "Оплатить": "Оплатити",
  "С баланса": "З балансу",
  "Платёж создан": "Платіж створено",
  "Оплачено с баланса": "Сплачено з балансу",
  "Активировать пробный период": "Активувати пробний період",
  "Пробный период активирован": "Пробний період активовано",
  "дней": "днів",
  "Ссылка подписки": "Посилання підписки",
  "Копировать ссылку": "Копіювати посилання",
  "Скопировано": "Скопійовано",
  "Инструкции по устройствам": "Інструкції для пристроїв",
  "Тема": "Тема",
  "Сообщение": "Повідомлення",
  "Создать тикет": "Створити тікет",
  "Тикет создан": "Тікет створено",
  "Выйти": "Вийти",
  "Язык": "Мова",
  "Загрузка…": "Завантаження…",
  "Выберите тариф": "Виберіть тариф",
  "Провайдер оплаты": "Провайдер оплати",
  "Сохранить": "Зберегти",
  "Отмена": "Скасувати",
  "Ошибка": "Помилка",
  "Разделы кабинета": "Розділи кабінету",
  "Telegram WebApp initData недоступен": "Telegram WebApp initData недоступний",
  "Добро пожаловать": "Ласкаво просимо",
  "Управляйте подпиской, тарифами и подключением": "Керуйте підпискою, тарифами та підключенням",
  "Безопасный доступ к сети": "Безпечний доступ до мережі",
  "Пользовательский раздел": "Користувацький розділ",
  "Ссылка подписки пока недоступна": "Посилання підписки поки недоступне",
  "Выберите тариф для пробного периода": "Виберіть тариф для пробного періоду",
  "дней бесплатно": "днів безкоштовно",
  "Подписка и балансы вашего аккаунта": "Підписка та баланси вашого акаунта",
  "Выберите тариф и способ оплаты": "Виберіть тариф і спосіб оплати",
  "Создайте обращение в службу поддержки": "Створіть звернення до служби підтримки",
  "Ссылка подписки и инструкции по устройствам": "Посилання підписки та інструкції для пристроїв",
  "или": "або",
  "Код": "Код",
  "Установите совместимый VPN-клиент, импортируйте ссылку подписки и подключитесь.": "Встановіть сумісний VPN-клієнт, імпортуйте посилання підписки та підключіться.",
  "Установите совместимый VPN-клиент из App Store, импортируйте ссылку подписки и подключитесь.": "Встановіть сумісний VPN-клієнт з App Store, імпортуйте посилання підписки та підключіться.",
  "Откройте VPN-клиент на ТВ, добавьте подписку по ссылке или QR и активируйте профиль.": "Відкрийте VPN-клієнт на ТБ, додайте підписку за посиланням або QR і активуйте профіль.",
  "Установите клиент для Windows, импортируйте ссылку подписки и включите соединение.": "Встановіть клієнт для Windows, імпортуйте посилання підписки та увімкніть з'єднання.",
  "Установите клиент для macOS, импортируйте ссылку подписки и подключитесь.": "Встановіть клієнт для macOS, імпортуйте посилання підписки та підключіться.",
  "Установите клиент для Linux, импортируйте ссылку подписки через конфиг или URI.": "Встановіть клієнт для Linux, імпортуйте посилання підписки через конфіг або URI.",
  "Use your compatible VPN client and import the subscription URL.": "Використайте сумісний VPN-клієнт і імпортуйте посилання підписки.",
  "Приложения": "Застосунки",
  "Для Android и iOS есть отдельные приложения магазина.": "Для Android і iOS є окремі застосунки магазину.",
  "Открыть": "Відкрити",
  "Скачать": "Завантажити",
  "Скачать по ссылке": "Завантажити за посиланням",
  "Скачать подписку": "Завантажити підписку",
  "Контрольная сумма": "Контрольна сума",
};


let activeLang: Lang = "ru";

Object.assign(EN, {"Открыть переписку": "Open conversation", "Закрыть переписку": "Close conversation", "Загрузка переписки…": "Loading conversation…", "Ожидает ответа поддержки": "Waiting for support", "Ответ получен": "Reply received", "Поддержка": "Support", "Вы": "You", "Клиент": "Customer", "Повторить загрузку": "Retry loading", "Загрузить следующие сообщения": "Load next messages", "Сообщение отправлено": "Message sent", "Отправить сообщение": "Send message", "Ваш ответ снова откроет обращение. Переписка сохранится.": "Your reply will reopen the ticket. The conversation is saved.", "Последний ответ поддержки": "Latest support reply"});
Object.assign(EN, {
  "Кошелёк": "Wallet",
  "Моя подписка": "My subscription",
  "Подарки": "Gifts",
  "Уведомления": "Notifications",
  "Баланс кошелька": "Wallet balance",
  "Сумма пополнения": "Top-up amount",
  "Способ оплаты": "Payment method",
  "Пополнить": "Top up",
  "История платежей": "Payment history",
  "Операции кошелька": "Wallet transactions",
  "Активировать подарок": "Redeem a gift",
  "Подарочный код": "Gift code",
  "Подарить подписку": "Give a subscription",
  "Купить в подарок": "Buy as a gift",
  "Мои подарки": "My gifts",
  "Скопировать код": "Copy code",
  "Ваш код приглашения": "Your referral code",
  "Запросить выплату": "Request a withdrawal",
  "Реквизиты": "Payment details",
  "Мои выплаты": "My withdrawals",
  "Начисления": "Rewards",
  "Активные сессии": "Active sessions",
  "Выйти на всех устройствах": "Sign out everywhere",
  "История входов": "Sign-in history",
  "События безопасности": "Security events",
  "Прочитано": "Mark as read",
  "Новое обращение": "New support request",
  "Мои обращения": "My requests",
  "Тема": "Subject",
  "Сообщение": "Message",
  "Отправить": "Send",
  "Ответ поддержки": "Support reply",
  "Обновить данные": "Reload data",
  "Изменения сохранены": "Changes saved",
  "Ваш личный кабинет": "Your account",
  "Сервис временно недоступен": "Service temporarily unavailable",
  "Активировать подарочную карту": "Redeem a gift card",
  "Код карты": "Card code",
  "Зачислить на баланс": "Credit to wallet",
  "Скопировать ссылку приглашения": "Copy referral link",
  "Ожидает выдачи": "Awaiting access",
  "Выдан": "Access granted",
  "Ошибка выдачи": "Access delivery failed",
  "Активирована": "Redeemed",
  "Готов к передаче": "Ready to share",
  "Решено": "Resolved",
  "Записей пока нет": "No records yet",
  "Главная": "Home",
  "Найти раздел…": "Find a section…",
  "Найти раздел": "Find a section",
  "Клиенты магазина": "Shop customers",
  "Пользователи VPN": "VPN users",
  "Обращения клиентов": "Customer requests",
  "Платёжные агенты": "Payment agents",
  "Функции и модули": "Features and modules",
  "Защита и 2FA": "Security and 2FA",
  "Роли и администраторы": "Roles and administrators",
  "Резервные копии": "Backups",
  "Настройка магазина": "Shop setup",
  "Обслуживание": "Maintenance",
  "Открыть": "Open",
  "К списку": "Back to list",
  "Клиенты не найдены": "No customers found",
  "Найти": "Search",
  "Открытые": "Open",
  "Решённые": "Resolved",
  "Все": "All",
  "Отправить ответ": "Send reply",
  "Не удалось загрузить раздел": "Unable to load this section",
  "Повторить загрузку": "Retry",
  "Клиент": "Customer",
  "Статус": "Status",
  "Показать": "Show"
});

Object.assign(EN, {
  "Объединение аккаунтов": "Merge accounts",
  "Сначала создайте код в аккаунте, данные которого нужно перенести. Затем войдите в основной аккаунт, вставьте код и проверьте план переноса. Запись выполняется только после подтверждения обеих сторон.": "First create a code in the account whose data you want to transfer. Then sign in to the primary account, paste the code, and review the transfer plan. Nothing is written until both sides are confirmed.",
  "1. Создать код в исходном аккаунте": "1. Create a code in the source account",
  "Текущий пароль исходного аккаунта": "Current source-account password",
  "Для аккаунта без пароля оставьте поле пустым и войдите заново не более пяти минут назад.": "For an account without a password, leave this empty and make sure you signed in within the last five minutes.",
  "Создать одноразовый код": "Create one-time code",
  "Одноразовый код": "One-time code",
  "Скопировать код": "Copy code",
  "2. Проверить код в основном аккаунте": "2. Review the code in the primary account",
  "Код исходного аккаунта": "Source-account code",
  "Вставьте код после входа в аккаунт, который должен остаться основным.": "Paste the code after signing in to the account that should remain primary.",
  "Показать план переноса": "Show transfer plan",
  "Исходный аккаунт": "Source account",
  "Основной аккаунт": "Primary account",
  "Ключи доступа": "Passkeys",
  "Способы входа": "Sign-in methods",
  "Конфликты": "Conflicts",
  "Текущий пароль основного аккаунта": "Current primary-account password",
  "Для аккаунта без пароля оставьте поле пустым и используйте свежий вход.": "For an account without a password, leave this empty and use a recent sign-in.",
  "Я проверил план и подтверждаю необратимый перенос данных в текущий аккаунт.": "I reviewed the plan and confirm the irreversible transfer into the current account.",
  "Объединить аккаунты": "Merge accounts",
  "Объединение пока невозможно. Устраните перечисленные конфликты.": "The accounts cannot be merged yet. Resolve the listed conflicts first.",
  "Не удалось создать код объединения": "Could not create a merge code",
  "Не удалось проверить объединение": "Could not validate the merge",
  "Не удалось объединить аккаунты": "Could not merge the accounts"
});

Object.assign(EN, {
  "Переписка по обращению {id}": "Conversation for ticket {id}",
  "Ответ в обращение #{id}": "Reply to ticket #{id}",
  "Обращение объединено с #{id}. Вернитесь к списку и откройте итоговое обращение.": "This ticket was merged into #{id}. Return to the list and open that ticket."
});

Object.assign(UK, {
  "Переписка по обращению {id}": "Листування за зверненням {id}",
  "Ответ в обращение #{id}": "Відповідь на звернення №{id}",
  "Обращение объединено с #{id}. Вернитесь к списку и откройте итоговое обращение.": "Це звернення об’єднано зі зверненням №{id}. Поверніться до списку та відкрийте його.",
  "Загрузка переписки…": "Завантаження листування…",
  "Ожидает ответа поддержки": "Очікує відповіді підтримки",
  "Ответ получен": "Відповідь отримано",
  "Вы": "Ви",
  "Загрузить следующие сообщения": "Завантажити наступні повідомлення",
  "Сообщение отправлено": "Повідомлення надіслано",
  "Отправить сообщение": "Надіслати повідомлення",
  "Ваш ответ снова откроет обращение. Переписка сохранится.": "Ваша відповідь знову відкриє звернення. Листування збережеться."
});

const TABLES: Record<Exclude<Lang, "ru">, Record<string, string>> = {en: EN, uk: UK};

// BACKLOG A4 (v28.88.0): the owner's versions of the texts, from «Личный кабинет → Тексты кабинета» in the admin panel.
let OVERRIDES: Partial<Record<Lang, Record<string, string>>> = {};

export function setOverrides(next: Partial<Record<Lang, Record<string, string>>>) {
  OVERRIDES = next || {};
}

export function translate(lang: Lang, value: string): string {
  const own = value ? OVERRIDES[lang]?.[value] : undefined;
  if (own) return own;
  if (!value || lang === "ru") return value;
  const table = TABLES[lang];
  if (table && table[value]) return table[value];
  if (lang === "uk") {
    // Ukrainian shares the Russian source strings; fall back to English only when
    // no Ukrainian entry exists, so an untranslated label never renders as Russian.
    if (EN[value]) return EN[value];
    return value;
  }
  const active = value.match(/^Активна до (.+)$/);
  if (active) return `Active until ${active[1]}`;
  const days = value.match(/^(.*) · (.*) дней$/);
  if (days) return `${days[1]} · ${days[2]} days`;
  const status = value.match(/^Статус: (.+)$/);
  if (status) return `Status: ${status[1]}`;
  const balance = value.match(/^Баланс: (.+)$/);
  if (balance) return `Balance: ${balance[1]}`;
  const wallet = value.match(/^Баланс кошелька: (.+)$/);
  if (wallet) return `Wallet balance: ${wallet[1]}`;
  const expires = value.match(/^Истекает: (.+)$/);
  if (expires) return `Expires: ${expires[1]}`;
  const trial = value.match(/^Пробный период · (.+) дней$/);
  if (trial) return `Trial · ${trial[1]} days`;
  const online = value.match(/^Онлайн (\d+) из (\d+)$/);
  if (online) return `Online ${online[1]} of ${online[2]}`;
  return value;
}

export function t(value: string): string {
  return translate(activeLang, value);
}

const LangContext = createContext<{lang: Lang; setLang: (lang: Lang) => void}>({lang: "ru", setLang: () => undefined});

export function detectLang(serverDefault?: string): Lang {
  const stored = localStorage.getItem("rw_lang");
  if (stored === "en" || stored === "ru" || stored === "uk") return stored;
  if (serverDefault === "en" || serverDefault === "ru" || serverDefault === "uk") return serverDefault;
  const browser = navigator.language?.toLowerCase() ?? "";
  // uk/ua before en: a Ukrainian browser locale ("uk-UA") must not fall through to ru.
  if (browser.startsWith("uk") || browser.startsWith("ua")) return "uk";
  return browser.startsWith("en") ? "en" : "ru";
}

export function LangProvider({children, textsUrl}: {children: React.ReactNode; textsUrl?: string}) {
  const [lang, setLangState] = useState<Lang>(detectLang());
  const [, setTextsVersion] = useState(0);
  useEffect(() => {
    activeLang = lang;
    document.documentElement.lang = lang;
  }, [lang]);
  useEffect(() => {
    if (!textsUrl) return;
    // The owner's texts; without them (or on an error) the cabinet keeps its own.
    fetch(textsUrl).then((r) => r.ok ? r.json() : {}).then((data) => { setOverrides(data || {}); setTextsVersion((v) => v + 1); }).catch(() => undefined);
  }, [textsUrl]);
  function setLang(next: Lang) {
    activeLang = next;
    localStorage.setItem("rw_lang", next);
    setLangState(next);
  }
  return <LangContext.Provider value={{lang, setLang}}>{children}</LangContext.Provider>;
}

export function useLang() {
  return useContext(LangContext);
}

function sourceOf(current: string, stored: string | undefined, lang: Lang): string {
  if (stored && (current === stored || current === translate("en", stored) ||
      current === translate("uk", stored) || current === translate("ru", stored) ||
      Object.values(OVERRIDES).some((table) => table?.[stored] === current))) return stored;
  return current;
}

export function DomLocalizer({children}: {children: React.ReactNode}) {
  const ref = useRef<HTMLDivElement>(null);
  const {lang} = useLang();
  useLayoutEffect(() => {
    const root = ref.current;
    if (!root) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const nodes: Text[] = [];
    let current: Node | null = walker.nextNode();
    while (current) {
      nodes.push(current as Text);
      current = walker.nextNode();
    }
    for (const node of nodes) {
      if (node.parentElement?.closest("[translate]")?.getAttribute("translate") === "no") continue;
      const value = node.nodeValue ?? "";
      const extra = node as Text & {__i18nSource?: string};
      const source = sourceOf(value, extra.__i18nSource, lang);
      extra.__i18nSource = source;
      const next = translate(lang, source);
      if (node.nodeValue !== next) node.nodeValue = next;
    }
    for (const [attribute, sourceKey] of [["aria-label", "i18nAria"], ["alt", "i18nAlt"]] as const) {
      root.querySelectorAll<HTMLElement>(`[${attribute}]`).forEach((el) => {
        const label = el.getAttribute(attribute) ?? "";
        if (!label) return;
        const source = sourceOf(label, el.dataset[sourceKey], lang);
        el.dataset[sourceKey] = source;
        const next = translate(lang, source);
        if (label !== next) el.setAttribute(attribute, next);
      });
    }
    root.querySelectorAll<HTMLInputElement | HTMLTextAreaElement>("input,textarea").forEach((el) => {
      const source = sourceOf(el.placeholder || "", el.dataset.i18nPlaceholder, lang);
      el.dataset.i18nPlaceholder = source;
      const next = translate(lang, source);
      if (el.placeholder !== next) el.placeholder = next;
    });
  });
  return <div ref={ref} style={{display: "contents"}}>{children}</div>;
}
