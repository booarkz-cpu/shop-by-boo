# Резервні копії

## Що містить повна копія

| Файл в архіві `.vpb` | Вміст |
| --- | --- |
| `shop.dump` | База магазину з клієнтами, підписками, платежами й замовленнями |
| `media.tar.gz` | Медіафайли магазину, зокрема аватари й банери |
| `app-packages.tar.gz` | Файли пакетів застосунків |
| `environment.tar.gz` | Секрети й налаштування з файлів середовища інсталяції |
| `support.dump` | Звернення й листування, якщо розгорнуто вбудований Support Pro |
| `support-uploads.tar.gz` | Вкладення, якщо розгорнуто вбудований Support Pro |

У `backup-manifest.json` записано контрольні суми SHA-256 цих файлів і версію runtime/API. Redis і зовнішню панель Remnawave перевіряйте окремо.

## Створити повну копію

Для стандартної інсталяції виконайте команду під час технічного обслуговування. Введіть пароль завдовжки від 12 до 1024 символів і збережіть його окремо.

```bash
cd /opt/vpn-shop && sudo bash scripts/backup.sh
```

Разом із копією збережіть тег дистрибутива та повний SHA коміту Git або SHA-256 інсталяційного архіву. Поле `source_version` у маніфесті вказує версію runtime/API.

Скрипт тимчасово зупиняє активні сервіси, які записують дані, поки копіює бази та файли. За замовчуванням у `/var/backups/vpn-shop` з’являться `shop-*.vpb` та його файл `.sha256`. Інший каталог задає `BACKUP_DEST`. Зберігайте обидва файли поза сервером і тримайте попередню перевірену копію до перевірки наступної. Копії `.enc` з адмінпанелі відновлюйте в самій панелі.

## Відновити на окремому сервері

1. Підготуйте ізольований сервер із тією самою версією магазину й порожніми томами. Сервіси, які записують дані, мають залишатися зупиненими. Збережіть вихідні бази та робочі томи. Проводьте такі навчання щомісяця.
2. Звірте контрольну суму архіву. Повністю розшифруйте його у файл із доступом лише для власника. У разі помилки видаліть неповний файл. Після успішного розшифрування звірте вміст із `backup-manifest.json`.
3. Відновіть файли середовища перед запуском баз. Перевірте `shop.dump` і, якщо копія містить Support Pro, `support.dump` командою `pg_restore --list`. Відновіть кожен дамп у відповідну базу через `pg_restore --exit-on-error`. Розпакуйте медіафайли, пакети застосунків і вкладення підтримки у відповідні томи.
4. Порівняйте записи підписок і платежів зі станом на момент копіювання. Перевірте вхід адміністратора, вкладення та результат `bash scripts/doctor.sh`, перш ніж перемикати трафік.

### Перевірити копію перед відновленням

Увійдіть як root на ізольований сервер відновлення через консоль хостингу або SSH. Установіть той самий випуск, що й на вихідному сервері, підготуйте конфігурацію Compose та образ backend. Скопіюйте зашифрований архів і файл контрольної суми до `/var/backups/vpn-shop`. Переконайтеся, що в `/var/tmp` вистачить місця для розшифрованого архіву. Замініть `shop-TIMESTAMP-RANDOM.vpb` точним іменем файлу.

```bash
(
  set -eu
  umask 077
  cd /var/backups/vpn-shop
  bundle=shop-TIMESTAMP-RANDOM.vpb
  actual=$(sha256sum -- "$bundle")
  if ! printf '%s\n' "$actual" | cmp -s - "$bundle.sha256"; then
    printf 'Ім’я архіву або його SHA-256 не збігається з %s.sha256\n' "$bundle" >&2
    exit 1
  fi
  archive="$PWD/$bundle"
  cd /opt/vpn-shop
  read -rsp 'Пароль копії: ' BACKUP_BUNDLE_PASSWORD
  printf '\n'
  export BACKUP_BUNDLE_PASSWORD
  work=$(mktemp -d /var/tmp/shop-recovery.XXXXXXXX)
  if docker compose run --rm --no-deps -T -e BACKUP_BUNDLE_PASSWORD --entrypoint python backend /project/scripts/backup_bundle.py decrypt < "$archive" > "$work/recovery.tar" &&
      tar -tf "$work/recovery.tar"; then
    printf 'Архів для відновлення: %s/recovery.tar\n' "$work"
  else
    rm -f "$work/recovery.tar"
    rmdir "$work"
    exit 1
  fi
)
```

Скопіюйте шлях з останнього рядка в перший рядок наступної команди. Перевірка читає файли без розпакування та звіряє кожен із маніфестом формату 1. Якщо копія містить дані Support Pro, потрібні обидва його файли. Копія самого магазину також допустима.

```bash
archive=/var/tmp/shop-recovery.XXXXXXXX/recovery.tar
python3 - "$archive" <<'PY'
import hashlib
import json
import sys
import tarfile

with tarfile.open(sys.argv[1], "r:") as bundle:
    members = {}
    for member in bundle:
        name = member.name[2:] if member.name.startswith("./") else member.name
        if member.isdir() and name in ("", "."):
            continue
        if not member.isfile() or not name or name in (".", "..") or "/" in name or name in members:
            sys.exit(f"Неочікуваний запис в архіві: {member.name}")
        members[name] = member
    if "backup-manifest.json" not in members:
        sys.exit("Відсутній backup-manifest.json")
    with bundle.extractfile(members.pop("backup-manifest.json")) as stream:
        manifest = json.load(stream)
    required = {"shop.dump", "media.tar.gz", "app-packages.tar.gz", "environment.tar.gz"}
    support = {"support.dump", "support-uploads.tar.gz"}
    if support.intersection(members):
        required.update(support)
    expected = manifest.get("files")
    if manifest.get("format") != 1 or not isinstance(expected, dict) or set(expected) != set(members) or not required.issubset(members):
        sys.exit("Вміст архіву не збігається з маніфестом формату 1")
    for name, member in members.items():
        digest = hashlib.sha256()
        with bundle.extractfile(member) as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != expected[name]:
            sys.exit(f"Не збігається SHA-256: {name}")
    print("Перевірено файлів:", len(members), "Версія runtime/API:", manifest["source_version"])
PY
```

Переходьте до відновлення баз і томів після успішного завершення перевірки. В останньому рядку з’являться кількість перевірених файлів та версія runtime/API. Залиште розшифрований архів у приватному каталозі: він містить облікові дані та записи клієнтів. Якщо виникла помилка, збережіть вихідний VPS і його томи та спробуйте іншу перевірену копію.

[Команди перевірки та відновлення російською](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/BACKUP_CURRENT.md) · [Порядок дій у разі втрати сервера](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/DISASTER_RECOVERY.md).

## Відкат оновлення

`scripts/rollback.sh` повертає файли та основну базу магазину зі знімка перед оновленням. Для узгодженого відновлення Support Pro і файлів скористайтеся повною копією. [Оновлення та відкат](Updates.md).

## Секрети в копіях

`.env` містить паролі й токени. Не кладіть копію `.env` у git, публічне сховище чи відкриті вкладення. Якщо
копія пішла назовні — вважайте секрети скомпрометованими й змініть їх:

```bash
bash scripts/rotate-secrets.sh
```

Документація: [BACKUP_CURRENT.md](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/BACKUP_CURRENT.md),
[модуль 30](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/modules/30-backups-recovery.md).

[← На головну](Home.md)
