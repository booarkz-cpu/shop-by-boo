/**
 * Map of the admin panel: every section, its group, its menu name and a
 * one-sentence description of what the administrator does there.
 *
 * The menu, the "All sections" hub, page headers and quick search all read
 * from this list, so a section's name and description are written once.
 * Groups follow the order an operator works in: numbers first, then
 * customers, sales, marketing, the bot and cabinet, servers, system and
 * security.
 */
export type SectionItem<T extends string = string> = {
  tab: T;
  label: string;
  description: string;
  /** Extra words for search: synonyms, old names, provider names. */
  keywords?: string;
};

export type SectionGroup<T extends string = string> = {
  id: string;
  title: string;
  description: string;
  items: SectionItem<T>[];
};

export const SECTION_GROUPS = [
  {
    id: "analytics",
    title: "Аналитика",
    description: "Продажи, выручка и состояние магазина",
    items: [
      {tab: "dashboard", label: "Главная", description: "Сводка за сутки и месяц: клиенты, подписки, выручка, серверы и то, что требует внимания.", keywords: "обзор дашборд"},
      {tab: "analytics", label: "Аналитика продаж", description: "Выручка, конверсия, средний чек и динамика продаж по периодам.", keywords: "статистика отчёты"},
      {tab: "retention", label: "Удержание клиентов", description: "Когорты по месяцу первой оплаты, повторные покупки, LTV и причины отмены подписки.", keywords: "ltv когорты отток churn retention"},
      {tab: "financial", label: "Финансовый журнал", description: "Неизменяемый журнал всех денежных операций: оплаты, возвраты, бонусы и выплаты.", keywords: "ledger бухгалтерия"},
      {tab: "opsReadiness", label: "Запуск и оповещения", description: "Что осталось настроить перед приёмом оплат и куда приходят оповещения о сбоях.", keywords: "готовность запуск алерты оповещения telegram"},
      {tab: "health", label: "Состояние системы", description: "Состояние всех частей: backend, интерфейсы, база и миграции, Redis, Remnawave, узлы, Caddy и сертификаты, платежи, бот, фоновые задачи, резервные копии и обновления.", keywords: "health здоровье system control center tls caddy сертификаты"},
      {tab: "incidents", label: "Инциденты", description: "Сбои и проблемы: открыть инцидент, отметить решение, посмотреть историю.", keywords: "аварии"},
    ],
  },
  {
    id: "users",
    title: "Пользователи",
    description: "Клиенты, их устройства и обращения",
    items: [
      {tab: "crm", label: "Клиенты магазина", description: "Поиск клиента по ID, Telegram, имени или email и полная карточка: подписка, баланс, платежи, действия.", keywords: "crm пользователи карточка"},
      {tab: "users", label: "Пользователи VPN", description: "Учётные записи в Remnawave: статус, имя пользователя и дата создания.", keywords: "remnawave"},
      {tab: "devices", label: "Устройства", description: "Устройства клиентов (HWID): сколько подключено и какие можно отключить.", keywords: "hwid"},
      {tab: "customerOperations", label: "Импорт и массовые операции", description: "Перенос клиентов из другого бота и действия сразу над группой клиентов.", keywords: "импорт миграция массовые"},
      {tab: "support", label: "Обращения клиентов", description: "Вопросы клиентов из бота и кабинета: ответить, назначить, закрыть.", keywords: "тикеты поддержка"},
      {tab: "supportPro", label: "Support Pro", description: "Состояние отдельного центра поддержки: очереди, операторы, каналы и SLA.", keywords: "поддержка email"},
    ],
  },
  {
    id: "tariffs",
    title: "Тарифы и оплата",
    description: "Что продаём, за сколько и как принимаем оплату",
    items: [
      {tab: "plans", label: "Тарифы", description: "Готовые тарифы: название, срок, цена, трафик и число устройств.", keywords: "планы цены"},
      {tab: "constructor", label: "Конструктор тарифов", description: "Тариф, который клиент собирает сам: устройства, трафик и срок с ценой за каждый пункт.", keywords: "калькулятор"},
      {tab: "fiscal", label: "Чеки в налоговую", description: "Автоматические чеки после оплаты: самозанятым — «Мой налог», ИП и ООО — АТОЛ Онлайн или чеки ЮKassa по 54-ФЗ; журнал и повтор.", keywords: "чек налог фнс самозанятый нпд мой налог ип 54-фз атол касса ofd офд"},
      {tab: "trafficPackages", label: "Пакеты трафика", description: "Дополнительные гигабайты, которые клиент докупает к действующей подписке.", keywords: "гигабайты докупка"},
      {tab: "subscriptionOperations", label: "Изменения подписок", description: "Продления, смены тарифа и докупки: что запросил клиент и чем закончилось.", keywords: "апгрейд продление"},
      {tab: "payments", label: "Платежи", description: "Все оплаты клиентов со статусом, суммой и платёжной системой.", keywords: "транзакции"},
      {tab: "providers", label: "Платёжные агенты", description: "Подключённые платёжные системы, их доступность и доля успешных оплат.", keywords: "провайдеры yookassa stripe"},
      {tab: "refunds", label: "Возвраты", description: "Заявки на возврат денег: проверить, одобрить или отклонить.", keywords: "refund"},
      {tab: "family", label: "Семейные подписки", description: "Семьи владельцев тарифов с местами: участники и их синхронизация с Remnawave.", keywords: "семья family приглашение"},
      {tab: "gifts", label: "Подарки", description: "Подарочные коды на подписку: создать код, задать срок и число активаций.", keywords: "подарочные коды"},
      {tab: "staging", label: "Проверка платежей", description: "Тестовые оплаты в sandbox платёжных систем перед запуском магазина.", keywords: "sandbox тест e2e"},
    ],
  },
  {
    id: "marketing",
    title: "Маркетинг",
    description: "Акции, рассылки и вовлечение клиентов",
    items: [
      {tab: "marketing", label: "Акции и рассылки", description: "Скидочные акции, промокоды, рекламные блоки и рассылки в Telegram.", keywords: "промокоды реклама broadcast"},
      {tab: "offers", label: "Группы и предложения", description: "Группы клиентов по условиям и персональные предложения для каждой группы.", keywords: "сегменты аудитории"},
      {tab: "giveaways", label: "Конкурсы и призы", description: "Розыгрыши и призы: условия участия, победители и выдача наград.", keywords: "розыгрыш"},
      {tab: "surveys", label: "Опросы", description: "Вопросы клиентам в боте и кабинете и сводка ответов.", keywords: "анкеты"},
      {tab: "payouts", label: "Рефералы и партнёры", description: "Реферальная программа (уровни и проценты), партнёры со своей ставкой, сверка балансов и заявки на вывод вознаграждения.", keywords: "партнёры рефералы реферальная программа уровни вывод выплаты"},
      {tab: "notifications", label: "Уведомления", description: "Отправленные клиентам уведомления и состояние push для Android и iOS.", keywords: "push fcm apns"},
      {tab: "pages", label: "Новости и страницы", description: "Новости, инструкции и правовые страницы для бота и кабинета.", keywords: "контент статьи оферта"},
    ],
  },
  {
    id: "storefront",
    title: "Бот и кабинет",
    description: "Что видит клиент в Telegram, кабинете и приложениях",
    items: [
      {tab: "telegramBot", label: "Telegram-бот", description: "Связь бота с Telegram, токен без перезапуска, меню команд на трёх языках, тестовое сообщение, статистика и ошибки бота.", keywords: "telegram бот токен botfather команды webhook polling связь"},
      {tab: "content", label: "Меню бота и Mini App", description: "Тексты бота, кнопки главного меню, экран Mini App и инструкции по подключению.", keywords: "тексты кнопки telegram"},
      {tab: "menuTree", label: "Дерево кнопок", description: "Вложенные меню бота: порядок кнопок, подменю и действия по нажатию.", keywords: "меню"},
      {tab: "documents", label: "Документы", description: "Частые вопросы, правила, политика конфиденциальности и публичная оферта: свой текст и баннер для Mini App, кабинета, бота и приложений Android и iOS.", keywords: "faq вопросы правила политика конфиденциальность оферта документы"},
      {tab: "appConfig", label: "Конфигурация Mini App", description: "Тема, акции, серверы, способы пополнения, рефералы, поддержка, документы и оферта Mini App.", keywords: "mini app конфиг тема stars оферта сбп"},
      {tab: "mobileLayout", label: "Приложения: экраны и кнопки", description: "Разделы, нижняя панель, все кнопки, баннеры, тексты и цвета приложений Android и iOS.", keywords: "android ios приложение кнопки разделы баннеры макет экран"},
      {tab: "pushStyle", label: "Приложения: стиль push-уведомлений", description: "Цвет, значок магазина, картинки, заголовки, тексты, кнопки, группы и звук push-уведомлений Android и iOS по типам, с предпросмотром.", keywords: "push пуш стиль уведомление кнопки картинка баннер цвет канал"},
      {tab: "pushCampaigns", label: "Приложения: push-кампании", description: "Сообщение и push сегменту клиентов: подписка заканчивается, закончилась, не покупали, давно не заходили.", keywords: "push пуш рассылка кампания сегмент уведомление"},
      {tab: "appAnalytics", label: "Приложения: аналитика", description: "Установки, вход, «Подключить», оплата и конверсия по экранам приложений Android и iOS.", keywords: "аналитика воронка установки конверсия экраны android ios"},
      {tab: "botBanners", label: "Баннеры бота", description: "Картинки над разделами бота, Mini App и приложений Android и iOS: стандартные с корги Люси или свои.", keywords: "баннер картинка изображение start"},
      {tab: "cabinet", label: "Личный кабинет", description: "Вкладки веб-кабинета клиента: порядок, названия и собственные страницы.", keywords: "веб-кабинет вкладки"},
      {tab: "apps", label: "Android и iOS", description: "Приложения магазина: версии, файлы для загрузки и ссылки на сторы.", keywords: "apk мобильные"},
      {tab: "branding", label: "Оформление", description: "Название магазина, логотип, иконка сайта, цвета и тема по умолчанию.", keywords: "брендинг логотип тема"},
    ],
  },
  {
    id: "servers",
    title: "Серверы",
    description: "Узлы Remnawave, сеть и нагрузка",
    items: [
      {tab: "nodes", label: "Серверы", description: "Узлы Remnawave: онлайн, нагрузка, трафик и число подключённых клиентов.", keywords: "ноды узлы remnawave"},
      {tab: "remnawave", label: "Remnawave: панель", description: "Профили конфигурации, хосты и внутренние сквады панели, режим обслуживания при её недоступности и статистика вызовов API.", keywords: "хосты сквады профили inbounds панель api"},
      {tab: "install", label: "Установка", description: "Все операции с серверами в одном каталоге: выбор сервера, простой и экспертный режим, поиск; защита и ускорение, протоколы и маскировка, порт ноды, MSS clamp, защита ноды, подкачка, бот и кабинет. Внизу — «Порты сервера»: что открыто, что нужно, открыть или закрыть порт.", keywords: "порты брандмауэр firewall ufw firewalld iptables nftables открыть порт установка каталог операции сервер hysteria2 hysteria 2 ssh защита ускорение bbr mss swap подкачка nftables hubguard мультипротокол selfsteal обслуживание"},
      {tab: "rwInstaller", label: "Установка Remnawave", description: "Мастер установки панели, нод и страницы подписки на свои VPS по SSH: проверка сервера, план, запуск, журнал, обновление и удаление.", keywords: "установка мастер vps ssh панель нода caddy docker deployment agent"},
      {tab: "rwExtensions", label: "Расширения Remnawave", description: "Профили конфигурации нод с конструктором VLESS + REALITY и SelfSteal, плагины нод (TorrentBlocker, фильтры), правила ответов подписки, лимит устройств, страница и шаблоны подписки, клиентский балансировщик.", keywords: "сверка расхождение drift профиль reality selfsteal xray плагин torrentblocker srr hwid балансировщик шаблон подписки"},
      {tab: "autoselect", label: "Пул автовыбора", description: "Плитка «Автовыбор» в списке серверов клиента: узлы пула, алгоритм (по задержке, по нагрузке, по кругу, случайно), скрытие узлов, состояние по данным панели.", keywords: "автовыбор балансировщик leastPing leastLoad roundRobin random пул плитка"},
      {tab: "protocolSwitch", label: "Смена протокола", description: "Починка блока: перевод inbound на другой транспорт (TCP, XHTTP, gRPC) в четыре этапа с журналом, проверкой нод и возвратом прежнего транспорта. Ниже — MASQUE: установка на ноды за сайтом SelfSteal и своя подписка.", keywords: "смена протокола транспорт grpc xhttp tcp inbound починка блокировка реконнект masque connect-ip http3 http2 selfsteal подписка json haproxy"},
      {tab: "selfsteal", label: "SelfSteal", description: "Сайты-маскировки нод: что стоит на каждой ноде, проверка снаружи (11 пунктов), свой сайт из архива и каталог из 22 шаблонов — у каждой ноды своя сборка.", keywords: "selfsteal reality маскировка сайт заглушка шаблон сайт ноды проверка снаружи hsts robots sitemap"},
      {tab: "domains", label: "Домены и сертификаты", description: "Домены портала подписки и серверов Remnawave: проверка DNS и сертификатов, записи в Cloudflare, адрес подписки клиентов, маршруты Caddy.", keywords: "домен dns tls ssl сертификат caddy cloudflare letsencrypt reverse proxy"},
      {tab: "subscriptionPortal", label: "Портал подписки", description: "Подписка на своём домене: страница клиента со статусом, QR-кодом и инструкциями, правила для приложений, защита от перебора, блокировка устройств, смена ссылки, журнал.", keywords: "sub proxy зеркало hwid ссылка подписки"},
      {tab: "availability", label: "Доступность и качество", description: "Проверки доступности из разных сетей и провайдеров, измерения RIPE Atlas, качество подключений и скорость у клиентов.", keywords: "блокировки ркн ripe скорость качество"},
      {tab: "networkIntel", label: "Сеть узлов: ASN и репутация", description: "В чьих сетях стоят узлы и не попали ли их адреса в списки злоупотреблений.", keywords: "asn abuseipdb ripestat ip"},
      {tab: "nodeTerminal", label: "Терминал узлов", description: "Командная оболочка на VPN-сервере через агент: с подтверждением 2FA и записью сессии.", keywords: "ssh shell консоль терминал сниппеты"},
      {tab: "routing", label: "Маршрутизация", description: "Выбор узла для клиента по задержке и нагрузке.", keywords: "smart routing балансировка"},
      {tab: "capacity", label: "Планирование мощности", description: "Прогноз нагрузки: когда узлам не хватит ресурсов и сколько добавить.", keywords: "capacity прогноз"},
      {tab: "orchestrator", label: "Оркестратор", description: "Автоматическое включение и вывод узлов по правилам нагрузки.", keywords: "orchestrator"},
      {tab: "torrents", label: "Торренты на узлах", description: "Кто из клиентов качает торренты: счётчики срабатываний Xray без адресов, отметка в антиабузе и уведомление. Временный бан адреса на ноде одной кнопкой.", keywords: "bittorrent p2p dht utp торрент бан блокировка torrent blocker"},
      {tab: "platform", label: "Антиабуз и агенты", description: "Агенты на узлах, блокировка устройств-нарушителей и вебхуки событий.", keywords: "abuse hwid агенты"},
      {tab: "monitoring", label: "Мониторинг", description: "Проверки доступности, версии компонентов, рабочие процессы и журналы контейнеров в браузере.", keywords: "журналы логи docker logs uptime"},
    ],
  },
  {
    id: "system",
    title: "Система",
    description: "Настройки, фоновые задачи и обновления",
    items: [
      {tab: "controlCenter", label: "Админ-центр: 30 модулей", description: "Все модули платформы в одной таблице: какие разделы ими управляют, какие операции доступны и каких модулей пока нет.", keywords: "модули операции права матрица контроль"},
      {tab: "runtimeSettings", label: "Настройки без перезапуска", description: "Параметры магазина, платёжных систем и интеграций, которые применяются сразу.", keywords: "конфигурация env"},
      {tab: "features", label: "Функции и модули", description: "Включение и выключение отдельных возможностей магазина.", keywords: "флаги feature"},
      {tab: "plugins", label: "Плагины", description: "Установка подписанных плагинов, их права и журнал работы.", keywords: "расширения"},
      {tab: "automationCenter", label: "Automation Center", description: "Всё, что магазин делает сам: автообновление магазина и Remnawave, релизы на GitHub, версия панели, резервные копии, worker, оповещения и сводка состояния системы.", keywords: "автоматика автообновление расписание cron планировщик automation center"},
      {tab: "automation", label: "Автоматизация", description: "Правила «событие → действие» и автоматические кампании.", keywords: "campaign rules"},
      {tab: "workers", label: "Фоновые процессы", description: "Worker и планировщик: работают ли, когда последний раз отвечали.", keywords: "worker"},
      {tab: "jobs", label: "Очередь задач", description: "Фоновые задачи: ожидают, выполняются, завершились ошибкой; повтор вручную.", keywords: "очередь jobs"},
      {tab: "mailDomain", label: "Почтовый домен: SPF, DKIM, DMARC", description: "Доходят ли письма магазина: DNS-записи домена и отчёты DMARC о том, кто отправляет почту от его имени.", keywords: "почта email mx spf dkim dmarc доставляемость"},
      {tab: "operations", label: "Диагностика", description: "Проверка конфигурации, подключений и готовности к работе с подсказками по исправлению.", keywords: "проверка"},
      {tab: "releases", label: "Обновления", description: "Вся экосистема одной таблицей: что обновляется с GitHub само, что выключено; автообновление магазина и Remnawave, история.", keywords: "релизы версии github автообновление экосистема приложения"},
      {tab: "deployments", label: "Развёртывания", description: "Постепенный выпуск новой версии: доля трафика и ошибки.", keywords: "canary"},
      {tab: "enterprise", label: "Корпоративный контур", description: "Проверки, кампании и правила автоматизации для крупных установок.", keywords: "enterprise"},
      {tab: "intelligence", label: "Рекомендации", description: "Подсказки по росту продаж и снижению нагрузки на основе данных магазина.", keywords: "советы"},
    ],
  },
  {
    id: "security",
    title: "Безопасность",
    description: "Доступ к панели, защита и резервные копии",
    items: [
      {tab: "security", label: "Защита и 2FA", description: "Двухфакторный вход, смена пароля и правила доступа к панели.", keywords: "пароль totp"},
      {tab: "passkeys", label: "Ключи доступа", description: "Вход в панель по ключу доступа (passkey) вместо пароля.", keywords: "webauthn"},
      {tab: "admins", label: "Роли и администраторы", description: "Кто имеет доступ к панели и с какими правами.", keywords: "доступ права сотрудники"},
      {tab: "sessions", label: "Сессии", description: "Активные входы в панель, завершение чужой или всех сессий, история безопасности: входы, неудачные попытки, подтверждения опасных действий.", keywords: "входы история безопасности логины"},
      {tab: "fraud", label: "Антифрод", description: "Подозрительные оплаты и аккаунты: проверить и принять решение.", keywords: "мошенничество"},
      {tab: "audit", label: "Журнал действий", description: "Кто из администраторов, когда и что изменил. Целостность журнала: изменённая или удалённая запись видна при проверке.", keywords: "аудит лог целостность печать"},
      {tab: "backups", label: "Резервные копии", description: "Расписание и хранение копий базы, ручной запуск и проверка.", keywords: "backup"},
      {tab: "recovery", label: "Восстановление", description: "Восстановление из копии и проверка готовности к аварии.", keywords: "restore"},
    ],
  },
] as const satisfies readonly SectionGroup[];

export type SectionTab = (typeof SECTION_GROUPS)[number]["items"][number]["tab"];

/** Sections that open from other pages but have no menu item of their own. */
export const EXTRA_SECTIONS: SectionItem[] = [
  {tab: "panel", label: "Все разделы", description: "Все функции панели по группам с описанием. Начните вводить название, чтобы найти раздел."},
  {tab: "v3", label: "Центр управления", description: "Сводка по узлам, устройствам и автоматизации."},
  {tab: "customer360", label: "Карточка клиента", description: "Подробные данные клиента."},
  {tab: "command360", label: "Командный центр", description: "Сводка всех систем магазина в реальном времени."},
  {tab: "commercial", label: "Коммерческие показатели", description: "Выручка и удержание клиентов."},
  {tab: "integrations", label: "Интеграции", description: "Подключённые внешние сервисы и их состояние."},
  {tab: "events", label: "События", description: "Поток событий магазина."},
  {tab: "soc", label: "Центр безопасности", description: "Сигналы безопасности и реакции на них."},
  {tab: "status", label: "Статус сервиса", description: "Состояние компонентов для страницы статуса."},
];

export function sectionInfo(tab: string): {item?: SectionItem; group?: SectionGroup} {
  for (const group of SECTION_GROUPS as readonly SectionGroup[]) {
    const item = group.items.find((entry) => entry.tab === tab);
    if (item) return {item, group};
  }
  return {item: EXTRA_SECTIONS.find((entry) => entry.tab === tab)};
}

export function matchesSection(item: SectionItem, query: string): boolean {
  const needle = query.trim().toLowerCase();
  if (!needle) return true;
  return `${item.label} ${item.description} ${item.keywords || ""}`.toLowerCase().includes(needle);
}
