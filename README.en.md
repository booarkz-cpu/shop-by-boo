# <img width="32" height="32" alt="" src="apps/vpn-shop/android/app/src/main/res/mipmap-xhdpi/ic_launcher.png"> VPN Shop by Corgi Lucy

[Русский](README.md) · **English** · [Українська](README.uk.md)

**[Interim distribution v29.8.0](docs/ru/RELEASE_V29_8_0.md)** Lucy Admin reports payment reconciliation and access delivery results. VPN Shop can cancel a connection in progress. This release verifies 303 of 657 requirements.

[Server archive](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/remnawave_vpn_shop_v29_8_0_full_release.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/remnawave_vpn_shop_v29_8_0_full_release.zip.sha256) · [Commit fd9754d](https://github.com/booarkz-cpu/shop-by-boo/commit/fd9754df653d81400d2fb587b220054a11c8de1c) · [Verified requirements](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/pass-v29.8.0.json)

SHA-256 · `77a1a4e145e1cccc5d43db0048b6491de585d5f6e0883cefce03b038a3e35db5`

**[What changes in v29.9.0](docs/ru/RELEASE_V29_9_0.md)**

- **The cabinet and Mini App** adapt headings to screen width and language. Custom shop names stay as entered.
- **YooKassa checkout** mentions SBP and Mir cards only after the [merchant confirms the methods](docs/BRAND_COPY.md). The hint is hidden by default.
- **Upgrading from v29.8.0** requires no database migration.

- **Lucy Admin** shows how many payments were selected and confirmed. If the table fails to refresh, reload it without running reconciliation again.
- **VPN Shop** lets you cancel a pending connection. The Android client shows when it checks the network or reconnects.
- **Operators** can follow the [recovery runbook in Russian](docs/ru/DISASTER_RECOVERY.md). Both database schemas stay unchanged from v29.7.0.

A VPN subscription shop for your Remnawave panel. Customers buy access in Telegram, on the web or in the app. Operators manage the shop with Lucy Admin.

**[Apps](#download-the-mobile-apps)** · [Installation](#install-the-shop) · [Recovery](#updates-and-recovery) · [Screenshots](#screenshots)

| Task | Release |
| --- | --- |
| Install the shop on a server | [Shop distribution v29.8.0](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/v29.8.0) |
| Buy a subscription in VPN Shop or manage a shop with Lucy Admin | [Mobile apps 3.9.6](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.6-3960-client-v1.10.7-1107) |
| Connect on Android using an existing subscription link | [Corgi Lucy Client 1.10.7](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/client-v1.10.7) |

Changes on `main` reach the distribution after acceptance and publication of a new tag. [Release criteria](docs/RELEASE_READINESS.md)

<details>
<summary>Previous releases</summary>

**[Interim distribution v29.7.0](docs/ru/RELEASE_V29_7_0.md)** The Android client explains why it needs VPN permission. You can retry loading your account after an error. The shop records which Telegram button presses it has handled. Back up both databases before upgrading.

**[Interim distribution v29.6.0](docs/ru/RELEASE_V29_6_0.md)** The automatic selection tile follows host changes. Lucy Admin shows the selected host. The Android client rejects damaged backups before replacing saved profiles.

**[Interim distribution v29.5.0](docs/ru/RELEASE_V29_5_0.md)** After merging accounts, you can choose a primary email and remove individual sign-in methods. Lucy Admin shows monthly costs for external services. Database schemas are unchanged.

**Partner dashboard in v29.3.0.** After a partner submits a withdrawal request, the confirmation stays visible even if the balance is temporarily unavailable. The partner can refresh the balance without resubmitting the request. Commission and withdrawal history use the selected dashboard language. [Partner dashboard changes (Russian)](docs/RELEASE_READINESS.md#partner-dashboard)

**What’s new in v29.2.0.** In Lucy Admin, operators can move an incident from detection through postmortem and review its activity history. The admin catalogue maps operations to permissions and interfaces. The release process verifies the distribution files and all three mobile apps before switching the update channel. [Changes, migration and rollback (Russian)](docs/ru/RELEASE_V29_2_0.md)

</details>

## Download the mobile apps

**[Download the Android and iOS apps](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.6-3960-client-v1.10.7-1107)**

Shop and Lucy Admin 3.9.6 (3960), standalone VPN client 1.10.7 (1107). Each file has a SHA-256 checksum.

### Android

| What you want to do | Download |
| --- | --- |
| **Shop** · buy or renew a plan and connect | [Download APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-android.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-android.apk.sha256) |
| **Corgi Lucy Client** · connect using a subscription link you already have | [Download APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-client.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-client.apk.sha256) |
| **Lucy Admin** · manage your shop | [Download APK](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-android-admin.apk) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi-lusi-android-admin.apk.sha256) |

Signed APKs for Android 8.0 and later. These links point at the current mobile release `mobile-v3.9.6-3960-client-v1.10.7-1107`.

Open the APK on your phone and confirm installation. To verify a download on Linux, save both files to the same directory and run, for example, `sha256sum -c corgi-lusi-client.apk.sha256`.

An installed Shop, Lucy Admin or Client compares its versionCode with the GitHub update manifest and installs this build itself. Keep the app installed to preserve its data. Android may ask you to confirm installation.

### iOS

[Mobile release 3.9.6](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/mobile-v3.9.6-3960-client-v1.10.7-1107) includes two builds per app. The iPhone and iPad IPA files are **unsigned**. Installing on a device requires iOS or iPadOS 16.0 or later, Apple signing and a suitable provisioning profile. The ZIP contains an app for the Xcode simulator on a Mac.

| App | Files |
| --- | --- |
| **Shop** | [Device IPA](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_user_3_9_6_unsigned.ipa) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_user_3_9_6_unsigned.ipa.sha256)<br>[Simulator ZIP](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_user_3_9_6_simulator.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_user_3_9_6_simulator.zip.sha256) |
| **Lucy Admin** | [Device IPA](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_admin_3_9_6_unsigned.ipa) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_admin_3_9_6_unsigned.ipa.sha256)<br>[Simulator ZIP](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_admin_3_9_6_simulator.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/corgi_lusi_ios_admin_3_9_6_simulator.zip.sha256) |

On an iPhone, you can also open your shop’s web account in Safari. [Mobile guide](docs/wiki/en/Mobile.md) · [Release signing status](https://github.com/booarkz-cpu/shop-by-boo/releases/download/mobile-v3.9.6-3960-client-v1.10.7-1107/mobile-channel.json).

## Install the shop

Prepare an Ubuntu 24.04 or Debian 12 VPS with root access. Allow roughly 4 vCPUs, 8 GB of RAM and 40 GB of disk to build all the images. Point the hostnames you choose to the server. The installer suggests `api`, `admin`, `app`, `cabinet` and `support`. The server needs inbound TCP ports 80 and 443 for web traffic and certificate issuance. [DNS setup](docs/wiki/en/Domains.md).

### First SSH connection

Connect to your VPS from a terminal. Replace the example IP with your own. On Android, Termux with the `openssh` package works as an SSH client. [Termux guide in Russian](docs/ru/new/TERMUX_GUIDE.md).

```bash
ssh root@203.0.113.10
```

For the first connection, open the VPS console in your hosting provider’s control panel. Display the public host key fingerprints there.

```bash
for key in /etc/ssh/ssh_host_*_key.pub; do
  ssh-keygen -l -E sha256 -f "$key"
done
```

Compare the SHA256 fingerprint for the same key type with the one shown in SSH. If they match, enter `yes`. If they differ, press Ctrl+C and check the server address and fingerprint in the hosting console.

### Install a stable release

Run the following command as root on the VPS. The installer sets up Docker Compose, asks for domains and credentials, and prints the URL and credentials for the first sign-in.

Copy both lines. Without `BRANCH`, the installer from tag v29.8.0 selects the previous release, v29.7.0.

```bash
curl -fsSL https://raw.githubusercontent.com/booarkz-cpu/shop-by-boo/v29.8.0/install.sh -o /root/shop-install.sh &&
  BRANCH=v29.8.0 bash /root/shop-install.sh
```

Check the API, admin panel, Mini App and customer account.

```bash
cd /opt/vpn-shop && bash scripts/doctor.sh
```

Sign in to Lucy Admin at the printed address and enable two-factor authentication. Connect your Remnawave panel and select an Internal Squad for the plan. To take payments, configure your provider and register its notification URL. [Installation](docs/wiki/en/Installation.md) · [Remnawave](docs/wiki/en/Remnawave.md) · [Payments](docs/wiki/en/Payments.md).

## Updates and recovery

**Before an update**, schedule a maintenance window. On a standard installation the following command creates a full encrypted backup. It briefly stops the services that write data.

```bash
cd /opt/vpn-shop && sudo bash scripts/backup.sh
```

On Android, open a second Termux session and run `pkg install openssh coreutils`. Installation and updates run on the VPS over SSH. Run the commands below on the phone to copy the backup. Replace the example IP with your VPS address and `shop-TIMESTAMP-RANDOM.vpb` with the exact filename printed by `backup.sh`. This example uses the default backup directory on the server.

```bash
server=203.0.113.10
bundle=shop-TIMESTAMP-RANDOM.vpb
(
  set -eu
  umask 077
  destination=$(mktemp -d "$HOME/shop-backup.XXXXXXXX")
  cd "$destination"
  scp "root@$server:/var/backups/vpn-shop/$bundle" .
  scp "root@$server:/var/backups/vpn-shop/$bundle.sha256" .
  LC_ALL=C sha256sum -c -- "$bundle.sha256"
  printf '%s\n' "$destination/$bundle"
)
```

The checksum command prints the archive name followed by `OK`. The last line shows the full path in the Termux home directory. If any command fails, keep the originals on the VPS, check the filename and repeat the transfer. Store the password separately. Record the installed tag and full commit, or the installation archive’s SHA-256. Then run the updater on the VPS with the published tag you want to install.

```bash
cd /opt/vpn-shop && sudo env RELEASE_TAG=v29.8.0 bash scripts/update-from-github.sh
```

**To recover**, prepare an isolated host at the same release with empty volumes. Check the SHA-256, decrypt the backup and verify the files against its manifest. Restore the environment, shop database, Support Pro database if included, and uploaded files. Check subscription records, attachments, admin sign-in and `doctor.sh` before switching traffic. [Verify and decrypt your backup](docs/wiki/en/Backup.md#check-the-bundle-before-restoring) · [Recovery commands in Russian](docs/ru/BACKUP_CURRENT.md) · [Updating and rolling back](docs/wiki/en/Updates.md).

## Screenshots

| Customer account | Lucy Admin |
| --- | --- |
| ![Customer account with a subscription overview](screenshots/storefront_user/03_overview.png) | ![Admin dashboard with shop metrics](screenshots/admin_panel/02_dashboard.png) |
| Subscription, devices and payments | Sales, customers and support |

[iPhone connection guide](docs/screenshots/cabinet/ios-connection.png) · [Language selection in Lucy Admin](docs/screenshots/admin/language-menu.png) · [Sign-in field help](docs/screenshots/admin/login-field-help.png).

The web screens show demonstration data. [Full gallery with Russian captions](screenshots/README.md) · [Android client screens](screenshots/client).

## How the shop works

In a standard deployment, Caddy routes HTTPS requests to the API and web apps. The shop stores orders and subscriptions in PostgreSQL, uses Redis for caching and locks and calls the Remnawave API to grant or renew access.

## Operating the shop

| Situation | First check |
| --- | --- |
| You want to test checkout | Place a test order on a separate test system and check its status in the customer account. [Testing without money](docs/wiki/en/Payments.md#testing-without-money) |
| A customer paid but has no access | Open the order in Lucy Admin and compare the payment status with the subscription fulfillment status. Then check the shop’s connection to the panel. [Subscription troubleshooting](docs/wiki/en/Troubleshooting.md#a-subscription-is-not-created) · [Remnawave](docs/wiki/en/Remnawave.md) |
| Customers report problems with one server | Find the node in Lucy Admin and check its status and time offline. Include the node name and the time of the incident when contacting support. [Node monitoring guide](docs/wiki/en/Remnawave.md#check-a-node) |
| An admin action returns `403` | Check whether the operator’s role grants the required permission. If the sign-in looks unfamiliar, review the security history. [Access permissions](docs/wiki/en/Admin.md#how-access-works) · [Security](docs/wiki/en/Security.md) |
| The cabinet or admin panel will not open | Run `bash scripts/doctor.sh` from the installation directory. Look up the service that failed its check. [Troubleshooting services](docs/wiki/en/Troubleshooting.md#services) |
| You need a guide for another task | Open the [English Wiki](https://github.com/booarkz-cpu/shop-by-boo/wiki/en-Home) ([repository copy](docs/wiki/en/Home.md)) and choose a topic. |

## Versions and documentation

| Product | Published v29.8.0 | Source on main |
| --- | --- | --- |
| Shop and Lucy Admin · Android and iOS | 3.9.6 | 3.9.7 |
| VPN client · Android | 1.10.7 | 1.10.8 |
| Backend · Python / PostgreSQL | 3.15 / 19.0 | 3.15 / 19.0 |
| VPN Shop · Alembic | `0097_feedback_callback_receipts` | `0097_feedback_callback_receipts` |
| Support Pro · Alembic | `0009` | `0009` |

The runtime/API version is `21.5.1`. Distribution v29.1.0 uses shop migration `0094_store_subscriptions`. Release v29.8.0 uses shop migration `0097_feedback_callback_receipts`. The available downloads are Shop and Lucy Admin 3.9.6 (3960) and Client 1.10.7 (1107). Their update manifests point to `mobile-v3.9.6-3960-client-v1.10.7-1107`. [Release manifest](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.8.0/remnawave_vpn_shop_v29_8_0_full_release_manifest.json) · [Changelog](CHANGELOG.md) · [Previous README](https://github.com/booarkz-cpu/shop-by-boo/blob/4c7b7ac756f49024e94fc541be50b5540b69beb9/README.en.md).

| Task | Where to go |
| --- | --- |
| Understand the deployment | [Architecture](docs/architecture/README.md) · [Docker services, networks and volumes](docs/architecture/CONTAINER_DIAGRAM.md) (Russian) |
| Set up customer services | [Telegram and Mini App](docs/wiki/en/Telegram.md) · [Admin panel](docs/wiki/en/Admin.md) |
| Diagnose an incident or review access | [Troubleshooting](docs/wiki/en/Troubleshooting.md) · [Security](docs/wiki/en/Security.md) · [Report a vulnerability](docs/SECURITY.md) |
| Find an operator guide or check readiness | [English guides](docs/en/guides/README.md) · [Readiness criteria in Russian](docs/ru/MATRIX_COMPLETION_21_5_1.md) |

The [Corgi Lusi VPN Shop Source License 2.9](LICENSE) covers use and distribution. [Third-party notices](docs/THIRD_PARTY_NOTICES.md).

The code and documentation are published for study and demonstration. Operators are responsible for server security, customer data and compliance with local law.
