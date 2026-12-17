# Troubleshooting

Symptom → cause → how to check → how to fix.

## GitHub Wiki does not open

Open the [English index](https://github.com/booarkz-cpu/shop-by-boo/wiki/en-Home). If you land on the repository file list, check the final address. An administrator can enable **Settings → General → Features → Wikis**, choose **Wiki → Create the first page**, enter `Home` and select **Save page**. Then [publish the translations](../README.md). For a 404, check repository access and the page name. If a link opens the wrong language, check the `en-` prefix and the article path under `docs/wiki/en`.

## Interface

### `Cannot read properties of undefined (reading 'trim')`

**Cause:** a field the editor expects as a label object `{ru, en, uk}` arrived as a string or `undefined`.

**Check:** open the browser console (F12 → Console), find the request that failed and inspect the field's structure.

**Fix:** as of v28.159.0 the shape is enforced by a server-side test. For older versions, follow the [backup and update instructions](Updates.md).

### `(s || []).map is not a function`

**Cause:** the API returned an object instead of a list.

**Check:** look at the endpoint response in the Network tab.

**Fix:** the panel normalises `items`, `results` and `data`. If the error persists, the request goes to the wrong
backend: check `NEXT_PUBLIC_API_URL` and `PUBLIC_BASE_URL`.

### Blank (black) admin or cabinet page

**Cause:** a React render failure without an error boundary unmounted the whole tree.

**Check:** the browser console shows the error message before the page fails.

**Fix:** as of v28.159.0 `app/error.tsx` and root boundaries are in place — an error screen with the reason and a
retry appears instead of an empty page.

### A section does not load

| Status | Meaning | What to do |
| --- | --- | --- |
| 401 | session expired | sign in again |
| 403 | the role has no permission | grant it under "Security" |
| 404 | the route is missing on the server | check the backend version |
| 422 | invalid form data | read the field name in the error text |
| 500 | server exception | `docker compose logs backend` |
| 503 | a dependency is down | check Remnawave, database, Redis |

## Services

Run Docker Compose commands from the shop installation directory, usually `/opt/vpn-shop`. For a custom installation, pass the actual directory to the scripts through `APP_DIR`.

### Docker Compose does not start

```bash
docker compose config --quiet
ls -la .env                    # the file must exist
```

### A container keeps restarting

```bash
docker compose ps                       # STATUS shows Restarting
docker compose logs --tail=100 backend  # the reason
free -h                                 # is there enough memory
```

### API is unreachable

Start on the shop server. `API health: OK` means the API answered `/health/ready` inside the backend container.

```bash
bash scripts/doctor.sh
```

Then test the public endpoint from another computer. Replace `api.example.com` with your API hostname. If the internal check passes and the public request fails, check DNS, the certificate and the Caddy logs.

```bash
curl -fsS https://api.example.com/health/ready
```

### No HTTPS certificate

Replace `admin.example.com` with your admin hostname.

```bash
dig +short admin.example.com     # must return the server IP
docker compose logs caddy | tail -30
```

The usual cause is a domain that does not point at the server yet, or a closed port 80.

## Data

### Migration error

```bash
docker compose exec -T backend alembic current
docker compose exec -T backend alembic heads
```

If `current` is ahead of `heads`, the database belongs to a newer version. Restore a copy and update through the
normal path.

### A subscription is not created

```bash
docker compose logs backend | grep -i remnawave | tail -20
```

Check `REMNAWAVE_URL`, `REMNAWAVE_TOKEN`, and that the plan has an Internal Squad.

## Money

### The webhook never arrives

1. Check the notification hostname and path configured for your provider. For example, YooKassa uses `/api/webhooks/yookassa`. [Provider setup](Payments.md).
2. Check the API domain from outside the server using the command under “API is unreachable”. A successful response confirms API reachability. Check the provider’s delivery log for the notification itself.
3. Read the incoming event log under "Payments".

### A payment is not confirmed

Amount, currency and order number must match. Read `docker compose logs backend` — it names the reason: signature,
amount, or the provider being unreachable for verification.

## Updates

### An update does not go through

```bash
sudo bash scripts/auto-update.sh status     # stage, result, log
df -h                                       # free space
```

Causes: insufficient root permissions, insufficient disk space, a checksum mismatch, or an incompatible migration.

## Backups

### A backup is not created

`scripts/backup.sh` writes encrypted `.vpb` files and `.vpb.sha256` checksums to `/var/backups/vpn-shop`. If the backup ran with `BACKUP_DEST` set, check that directory.

```bash
df -h
ls -ld -- "${BACKUP_DEST:-/var/backups/vpn-shop}"
```

## Quick full check

```bash
bash scripts/doctor.sh
```

The script validates the Compose configuration, lists containers and checks `/health/ready` inside the backend. It also checks HTTP responses from the admin panel, Mini App and customer account.

[← Back to home](Home.md)
