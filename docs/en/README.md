# VPN Shop by Corgi Lucy guides

[Русский](../ru/README.md) · **English** · [Українська](../uk/README.md)

**[Interim distribution v29.6.0](../ru/RELEASE_V29_6_0.md)** The automatic selection tile follows host changes. Lucy Admin shows the selected host. The Android client rejects damaged backups before replacing saved profiles.

[Server archive](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.6.0/remnawave_vpn_shop_v29_6_0_full_release.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.6.0/remnawave_vpn_shop_v29_6_0_full_release.zip.sha256) · [Commit b67b970](https://github.com/booarkz-cpu/shop-by-boo/commit/b67b97061c95622b581820c4cce21eca152118e1)

The [v29.7.0](../ru/RELEASE_V29_7_0.md) source candidate explains Android VPN consent, improves error recovery and checks Android packages against the SBOM. The candidate source builds Client 1.10.6 (1106).

**[Interim distribution v29.5.0](../ru/RELEASE_V29_5_0.md)** After merging accounts, you can choose a primary email and remove individual sign-in methods. Lucy Admin shows monthly costs for external services. Database schemas are unchanged.

Use these guides to set up a new VPS or operate an existing shop.

## Download the mobile apps

[Choose an app and download it](../../README.en.md#download-the-mobile-apps). Android has separate apps for the shop, the standalone VPN client and Lucy Admin. The shop and Lucy Admin each have an unsigned IPA for an iOS device and a ZIP for the simulator. Every download has a SHA-256 checksum.

## Operator guides

| Task | Start here |
| --- | --- |
| Install the shop and connect a domain | [VPS installation](guides/INSTALLATION.md) · [DNS and HTTPS](../wiki/en/Domains.md) |
| Set up a plan and issue access | [Admin panel](guides/ADMIN_PANEL.md) · [Remnawave and nodes](guides/REMNAWAVE.md) |
| Accept payments | [Payment providers, Telegram Stars and Tribute](../wiki/en/Payments.md) |
| Update or restore a shop | [Update and rollback](../wiki/en/Updates.md) · [Backups](../wiki/en/Backup.md) · [Recovery commands in Russian](../ru/BACKUP_CURRENT.md) |
| Investigate a failure | [Troubleshooting](../wiki/en/Troubleshooting.md) · [Security](../wiki/en/Security.md) |

To try the shop locally, run `bash scripts/test-up.sh` from a checkout of the published tag with Docker and Compose installed. The services listen on `127.0.0.1`. The API uses port `18080`, Lucy Admin `18081`, the cabinet `18082` and the Mini App `18083`. The script starts the shop with sandbox payments.

## Release and reference

The published v29.6.0 distribution uses shop migration `0096_account_push_preferences`, Support Pro revision `0009` and runtime/API `21.5.1`. The shop migration in the main source tree is `0097_feedback_callback_receipts`. [Published downloads](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/v29.6.0) · [Release notes (Russian)](../ru/RELEASE_V29_6_0.md) · [Readiness matrix (Russian)](../ru/MATRIX_COMPLETION_21_5_1.md).

[All English guides](guides/README.md) · [API catalogue](../API_ENDPOINTS.md) · [License](../../LICENSE) · [Changelog](../../CHANGELOG.md) · [Previous guide index](https://github.com/booarkz-cpu/shop-by-boo/blob/923e5ab4eb7c57bfb4ee5dd9b1169df6246874c9/docs/en/README.md).
