# v29.3.0 — Поддержка, опросы и партнёрский кабинет

**Промежуточный выпуск от 12 декабря 2026 года.** [Поручение о публикации](https://github.com/booarkz-cpu/shop-by-boo/issues/576#issuecomment-7653196793) распространяется на этот дистрибутив. Полная приёмка проекта остаётся открытой.

Приложения и реестр соответствуют [коммиту aebc7f6](https://github.com/booarkz-cpu/shop-by-boo/commit/aebc7f64aae9a9fcb1054122600214b79585c8de). Полный перечень требований и ссылки на доказательства для коммита выпуска находятся в приложении `pass-v29.3.0.json`.

## Реестр

[Снимок реестра на исходном коммите](https://github.com/booarkz-cpu/shop-by-boo/blob/v29.3.0/docs/releases/v29.3.0-baseline.json) содержит 274 объявленных PASS из 657. В v29.2.0 их было 236. Добавилось 38 уникальных ID, потерь нет. В поле `declared_pass` перечислены ID и ссылки по ключам из `evidence_urls`. Проверка наличия файлов не подтверждает выполнение всех пользовательских сценариев.

Вне PASS остаются 319 PARTIAL, 49 NOT_TESTED, 13 NOT_IMPLEMENTED и по одному BLOCKED_EXTERNAL и BLOCKED_SECRETS. В поле `pending` перечислены все 383 ID. Для пересчёта на проверяемом коммите используйте полную историю с тегами.

```bash
python3 scripts/audit/run_full_audit.py
python3 scripts/audit/release_cadence.py --published-tag v29.2.0 --candidate HEAD --require-five --inventory
python3 scripts/audit/check_release_readiness.py --new-release-only --published-tag v29.2.0
python3 scripts/audit/check_release_readiness.py --require-ready
```

## Изменения с v29.2.0

| Область | Изменение и причина | Подробности | Влияние и действия | Проверка | PR / коммит |
| --- | --- | --- | --- | --- | --- |
| Выпуск | Уточнили состав дистрибутива | Счётчик сверяет уникальные ID с опубликованным тегом. Список включает все сохранённые PASS и ссылки на доказательства. | Сверьте SHA списка с тегом перед проверкой. | Тесты порога и привязки к коммиту, сборка с SBOM. | [#648](https://github.com/booarkz-cpu/shop-by-boo/pull/648) |
| Тарифы и продление | Сделали условия выбора видимыми до покупки | Кабинет сравнивает тарифы, учитывает доступность пробного периода и показывает политику лимита устройств при продлении. | Проверьте условия своего тарифа перед оплатой. | Тесты выбора тарифа и лимита устройств. | [#561](https://github.com/booarkz-cpu/shop-by-boo/pull/561), [#630](https://github.com/booarkz-cpu/shop-by-boo/pull/630) |
| Установка и сопровождение | Согласовали инструкции с доступным выпуском | Ссылки установщика ведут на опубликованный тег. Документация описывает проверки архитектуры и ограничения измерений доступности. | Сверяйте версию установщика с нужным тегом. | Проверка ссылок и карты архитектуры. | [#562](https://github.com/booarkz-cpu/shop-by-boo/pull/562), [#563](https://github.com/booarkz-cpu/shop-by-boo/pull/563), [#606](https://github.com/booarkz-cpu/shop-by-boo/pull/606) |
| Зависимости и сборки | Обновили библиотеки и стабилизировали тесты мобильных приложений | Обновления затрагивают FastAPI, Next.js, cryptography и Android. На iOS уточнили обработку тайм-аута перед первым тестом и ожидание кнопки VPN. | Для мобильных пакетов сохраняются отдельные теги. | Сборки веб-приложений и тесты обработки результатов XCTest. Нужна проверка на устройствах. | [#570](https://github.com/booarkz-cpu/shop-by-boo/pull/570), [#573](https://github.com/booarkz-cpu/shop-by-boo/pull/573), [#607](https://github.com/booarkz-cpu/shop-by-boo/pull/607), [#611](https://github.com/booarkz-cpu/shop-by-boo/pull/611), [#639](https://github.com/booarkz-cpu/shop-by-boo/pull/639) |
| Реестр и архив | Сверили происхождение требований и доказательств | Пересмотрены статусы функций магазина, платежей, клиентов и узлов. Архив задач сверяет авторство и метаданные. Добавлены ссылки на снимки экранов. | Для каждого требования доступна исходная запись. | Аудит сверяет реестр, пути, снимки и матрицы. | [#608](https://github.com/booarkz-cpu/shop-by-boo/pull/608), [#609](https://github.com/booarkz-cpu/shop-by-boo/pull/609), [#610](https://github.com/booarkz-cpu/shop-by-boo/pull/610), [#613](https://github.com/booarkz-cpu/shop-by-boo/pull/613), [#634](https://github.com/booarkz-cpu/shop-by-boo/pull/634), [#638](https://github.com/booarkz-cpu/shop-by-boo/pull/638), [#644](https://github.com/booarkz-cpu/shop-by-boo/pull/644) |
| Lucy Admin и сервер | Сохранили черновики при обновлении данных | Обновление данных панели сохраняет текст документа. Изменены очередь рассылок и проверка готовности сервера. | Перед повторной отправкой проверьте состояние очереди. | Проверки готовности API и редактора документов. | [#612](https://github.com/booarkz-cpu/shop-by-boo/pull/612), [#614](https://github.com/booarkz-cpu/shop-by-boo/pull/614) |
| Опросы и розыгрыши | Исправили повторную отправку и навигацию по страницам | Фокус переходит к пропущенному вопросу. При сбое обновления сохраняется подтверждённый ответ. Запрос страницы учитывает выбранную локаль. | Список можно обновить без повторного ответа. | Тесты фокуса, числа запросов и доступных названий оценок. | [#615](https://github.com/booarkz-cpu/shop-by-boo/pull/615), [#616](https://github.com/booarkz-cpu/shop-by-boo/pull/616), [#617](https://github.com/booarkz-cpu/shop-by-boo/pull/617), [#618](https://github.com/booarkz-cpu/shop-by-boo/pull/618), [#619](https://github.com/booarkz-cpu/shop-by-boo/pull/619), [#620](https://github.com/booarkz-cpu/shop-by-boo/pull/620), [#621](https://github.com/booarkz-cpu/shop-by-boo/pull/621) |
| Поддержка | Разделили черновики обращений и ограничили вложения | При повторной загрузке сообщений сохраняется контекст ответа. Список файлов показывает метаданные и доступные названия. | До отправки проверьте состав вложений в текущем обращении. | Сценарии повтора запроса, смены обращения и ограничения файлов. | [#622](https://github.com/booarkz-cpu/shop-by-boo/pull/622), [#623](https://github.com/booarkz-cpu/shop-by-boo/pull/623), [#624](https://github.com/booarkz-cpu/shop-by-boo/pull/624), [#625](https://github.com/booarkz-cpu/shop-by-boo/pull/625), [#626](https://github.com/booarkz-cpu/shop-by-boo/pull/626), [#627](https://github.com/booarkz-cpu/shop-by-boo/pull/627) |
| Подписки и чеки | Устранили конфликт обновлений | Поздний ответ сервера больше не замещает актуальные данные подписки. При повторном запросе чека кабинет восстанавливает фокус. | Чек можно запросить повторно с клавиатуры. | Регрессии порядка ответов и фокуса. Тестовая схема PostgreSQL создаётся атомарно. | [#628](https://github.com/booarkz-cpu/shop-by-boo/pull/628), [#631](https://github.com/booarkz-cpu/shop-by-boo/pull/631), [#632](https://github.com/booarkz-cpu/shop-by-boo/pull/632) |
| Telegram и магазин | Объяснили недоступность покупки | При технических работах команда /buy сообщает о паузе. Магазин учитывает настроенные владельцем описания и уведомления. | Проверьте тексты на языках магазина. | Проверки команд Telegram и текстов магазина. | [#629](https://github.com/booarkz-cpu/shop-by-boo/pull/629), [#637](https://github.com/booarkz-cpu/shop-by-boo/pull/637), [#640](https://github.com/booarkz-cpu/shop-by-boo/pull/640) |
| Партнёрский кабинет | Сохранили подтверждение заявки на выплату | После принятия заявки сбой чтения баланса оставляет подтверждение на экране. История учитывает язык кабинета и сохраняет идентификатор выплаты. | Повторите загрузку баланса без новой заявки. | Браузерные сценарии восстановления с клавиатуры и истории операций. | [#633](https://github.com/booarkz-cpu/shop-by-boo/pull/633), [#635](https://github.com/booarkz-cpu/shop-by-boo/pull/635), [#636](https://github.com/booarkz-cpu/shop-by-boo/pull/636), [#645](https://github.com/booarkz-cpu/shop-by-boo/pull/645) |
| Язык кабинета | Перевели сообщения и подсказки | Локализация охватывает реферальный граф, экспорт, отказ в удалении данных, публикации и восстановление после ошибки. | Выберите русский, английский или украинский язык. | Регрессии кабинета для трёх языков. | [#641](https://github.com/booarkz-cpu/shop-by-boo/pull/641), [#642](https://github.com/booarkz-cpu/shop-by-boo/pull/642), [#643](https://github.com/booarkz-cpu/shop-by-boo/pull/643), [#646](https://github.com/booarkz-cpu/shop-by-boo/pull/646), [#647](https://github.com/booarkz-cpu/shop-by-boo/pull/647) |

## Ломающие изменения

Версия runtime/API остаётся 21.5.1. Обновлять клиентские приложения для изменения языка кабинета не требуется.

## Миграции

Ревизии совпадают с v29.2.0. Для магазина это `0095_incident_workflow`, для Support Pro — `0009`. Новых миграций в сравнении с предыдущим тегом нет.

## Откат

На стенде остановите кандидат и верните проверенные образы v29.2.0 с прежними настройками. Проверьте /health, вход и список подписок. Понижение ревизий при таком откате не требуется.

## Известные ограничения

Строгий барьер не пройден. Нет подтверждения четырёх деклараций готовности и подписей. Для REQ-PAY-0025 нужен тестовый магазин CloudPayments, для REQ-INFRA-0026 нужны фактические показатели доступности и задержек. Изолированный тестовый стенд не даёт производственных замеров. Публикация требует приёмки точного коммита, проверок CI и Docker, SBOM, подписей и сверки всех файлов.

## Чем проверено

На [базе #648](https://github.com/booarkz-cpu/shop-by-boo/issues/576#issuecomment-7652730451) локально и на тестовом VPS Termalin прошли 153 теста кабинета, проверка типов, сборки и 111 браузерных сценариев. На стенде с PostgreSQL 16 и Redis при проверке файлов доказательств прошёл 1461 тест, 35 пропущены. [CI](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/48980658284) и [Docker](https://github.com/booarkz-cpu/shop-by-boo/actions/runs/48980658275) завершились успешно. Результаты для каждого следующего SHA публикуются отдельно в [протоколе № 576](https://github.com/booarkz-cpu/shop-by-boo/issues/576).
