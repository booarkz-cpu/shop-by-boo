# Backups

## What a full backup contains

| File in the bundle `.vpb` | Contents |
| --- | --- |
| `shop.dump` | Shop database with customers, subscriptions, payments and orders |
| `media.tar.gz` | Shop media, including avatars and banners |
| `app-packages.tar.gz` | App package files |
| `environment.tar.gz` | Deployment secrets and settings from environment files |
| `support.dump` | Tickets and conversations when integrated Support Pro is deployed |
| `support-uploads.tar.gz` | Attachments when integrated Support Pro is deployed |

`backup-manifest.json` records the SHA-256 checksums of these files and the runtime/API version. Check Redis and the external Remnawave panel separately.

## Create a full backup

On a standard installation, schedule a maintenance window and run the command below. Enter a password of 12 to 1024 characters and keep it separately.

```bash
cd /opt/vpn-shop && sudo bash scripts/backup.sh
```

Keep the distribution tag and full Git commit or the installation archive’s SHA-256 with the backup. The manifest’s `source_version` identifies the runtime/API version.

The script briefly stops running services that write data while it captures the databases and files. By default it writes `shop-*.vpb` and its `.sha256` file to `/var/backups/vpn-shop`. Set `BACKUP_DEST` to choose another directory. Keep both files off the server and retain the previous verified backup until you have checked the next one. Use the admin panel to restore its own `.enc` backups.

## Recover on a separate host

1. Prepare an isolated host with the same shop release and empty volumes. Keep services that write data stopped and retain the original databases and volumes. Rehearse the recovery monthly.
2. Verify the archive checksum. Decrypt the entire archive to a private file. If decryption fails, discard the incomplete file. After successful decryption, verify the recovered files against `backup-manifest.json`.
3. Restore the environment files before starting the databases. Check `shop.dump` and, if the backup contains Support Pro, `support.dump` with `pg_restore --list`. Restore each to its matching database with `pg_restore --exit-on-error`. Restore media, app packages and support uploads to their respective volumes.
4. Compare subscription and payment records with their values at backup time. Check admin sign-in, attachments and `bash scripts/doctor.sh` before switching traffic.

### Check the bundle before restoring

Use the hosting console or SSH to sign in as root on the isolated recovery host. Install the same distribution as the original server and prepare its Compose configuration and backend image. Put the encrypted bundle and its checksum file in `/var/backups/vpn-shop`. Make sure `/var/tmp` has space for the decrypted archive. In the following command, replace `shop-TIMESTAMP-RANDOM.vpb` with the exact bundle filename.

```bash
(
  set -eu
  umask 077
  cd /var/backups/vpn-shop
  bundle=shop-TIMESTAMP-RANDOM.vpb
  actual=$(sha256sum -- "$bundle")
  if ! printf '%s\n' "$actual" | cmp -s - "$bundle.sha256"; then
    printf 'The bundle name or SHA-256 differs from %s.sha256\n' "$bundle" >&2
    exit 1
  fi
  archive="$PWD/$bundle"
  cd /opt/vpn-shop
  read -rsp 'Backup password: ' BACKUP_BUNDLE_PASSWORD
  printf '\n'
  export BACKUP_BUNDLE_PASSWORD
  work=$(mktemp -d /var/tmp/shop-recovery.XXXXXXXX)
  if docker compose run --rm --no-deps -T -e BACKUP_BUNDLE_PASSWORD --entrypoint python backend /project/scripts/backup_bundle.py decrypt < "$archive" > "$work/recovery.tar" &&
      tar -tf "$work/recovery.tar"; then
    printf 'Archive for recovery: %s/recovery.tar\n' "$work"
  else
    rm -f "$work/recovery.tar"
    rmdir "$work"
    exit 1
  fi
)
```

Copy the path printed on the last line into the first line below. This step reads the archive in place. It checks every file against the format 1 manifest, including both Support Pro files when present. A valid shop-only backup also passes.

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
            sys.exit(f"Unexpected archive entry: {member.name}")
        members[name] = member
    if "backup-manifest.json" not in members:
        sys.exit("Missing backup-manifest.json")
    with bundle.extractfile(members.pop("backup-manifest.json")) as stream:
        manifest = json.load(stream)
    required = {"shop.dump", "media.tar.gz", "app-packages.tar.gz", "environment.tar.gz"}
    support = {"support.dump", "support-uploads.tar.gz"}
    if support.intersection(members):
        required.update(support)
    expected = manifest.get("files")
    if manifest.get("format") != 1 or not isinstance(expected, dict) or set(expected) != set(members) or not required.issubset(members):
        sys.exit("Archive contents differ from the format 1 manifest")
    for name, member in members.items():
        digest = hashlib.sha256()
        with bundle.extractfile(member) as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != expected[name]:
            sys.exit(f"SHA-256 mismatch: {name}")
    print("Verified files:", len(members), "Runtime/API version:", manifest["source_version"])
PY
```

Continue with the database and volume restore only after the verifier prints the file count and runtime/API version and exits successfully. Keep the decrypted archive in its private directory. It contains credentials and customer records. If a check fails, keep the original VPS and volumes intact and try another verified copy.

[Recovery commands (Russian)](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/BACKUP_CURRENT.md) · [Recovery after losing a server (Russian)](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/DISASTER_RECOVERY.md).

## Roll back an update

`scripts/rollback.sh` restores the files and main shop database captured before the update. Use the full backup to recover Support Pro and its files to the same point in time. [Updates and rollback](Updates.md).

## Secrets in copies

`.env` holds passwords and tokens. Never put a copy of `.env` into git, public storage or open attachments. If a
copy leaked, consider the secrets compromised and rotate them:

```bash
bash scripts/rotate-secrets.sh
```

Documentation: [BACKUP_CURRENT.md](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/BACKUP_CURRENT.md),
[module 30](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/modules/30-backups-recovery.md).

[← Back to home](Home.md)
