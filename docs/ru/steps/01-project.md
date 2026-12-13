# 1. Какую версию устанавливать

Откройте [страницу опубликованного выпуска](https://github.com/booarkz-cpu/shop-by-boo/releases/latest). Для сервера нужен дистрибутив магазина. У мобильных пакетов и API своя нумерация.

В скачанном дистрибутиве найдите `release-manifest.template.json`. Запишите тег из `distribution_tag`, версию API из `version` и ревизии баз из `migration_head` и `support_migration_head`. Сравнивайте их с установкой той же версии. В ветке разработки уже может быть следующая миграция.

[Как связаны службы](../WORKSPACE_ARCHITECTURE.md) · [Далее — локальная проверка](02-local-test.md)
