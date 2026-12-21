# VPN Shop by Corgi Lucy guides

[Русский](../ru/README.md) · **English** · [Українська](../uk/README.md) · [GitHub Wiki](https://github.com/booarkz-cpu/shop-by-boo/wiki/en-Home)

**[Interim distribution v29.9.0](../ru/RELEASE_V29_9_0.md)** The cabinet and Mini App show headings in three languages. YooKassa hints reflect the methods the merchant has confirmed. 308 of 657 requirements accepted.

[Server archive](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.9.0/remnawave_vpn_shop_v29_9_0_full_release.zip) · [SHA-256](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.9.0/remnawave_vpn_shop_v29_9_0_full_release.zip.sha256) · [Commit 813a348](https://github.com/booarkz-cpu/shop-by-boo/commit/813a348c5749a42ebfc322da38a606f52066f495) · [Verified requirements](https://github.com/booarkz-cpu/shop-by-boo/releases/download/v29.9.0/pass-v29.9.0.json)

SHA-256 · `17b4aee5fd5a80eb10d8ae27fdac6bd484ff71c11c26d13bb8f8b3fce1eb8b69`

- **The cabinet and Mini App** adapt headings to screen width and language. Custom shop names stay as entered.
- **YooKassa checkout** mentions SBP and Mir cards only after the [merchant confirms the methods](../BRAND_COPY.md). The hint is hidden by default.
- **Upgrading from v29.8.0** requires no database migration.

Use these guides to set up a new VPS or operate an existing shop.

<details>
<summary>Previous releases</summary>

**[Interim distribution v29.8.0](../ru/RELEASE_V29_8_0.md)** Lucy Admin reports payment reconciliation and access delivery results. VPN Shop can cancel a connection in progress. This release verifies 303 of 657 requirements.

**[Interim distribution v29.7.0](../ru/RELEASE_V29_7_0.md)** The Android client explains why it needs VPN permission. You can retry loading your account after an error. The shop records which Telegram button presses it has handled. Back up both databases before upgrading.

**[Interim distribution v29.6.0](../ru/RELEASE_V29_6_0.md)** The automatic selection tile follows host changes. Lucy Admin shows the selected host. The Android client rejects damaged backups before replacing saved profiles.

**[Interim distribution v29.5.0](../ru/RELEASE_V29_5_0.md)** After merging accounts, you can choose a primary email and remove individual sign-in methods. Lucy Admin shows monthly costs for external services. Database schemas are unchanged.

</details>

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

The published v29.9.0 distribution uses shop migration `0097_feedback_callback_receipts`, Support Pro revision `0009` and runtime/API `21.5.1`. [Published downloads](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/v29.9.0) · [Release notes (Russian)](../ru/RELEASE_V29_9_0.md) · [Readiness matrix (Russian)](../ru/MATRIX_COMPLETION_21_5_1.md).

[All English guides](guides/README.md) · [API catalogue](../API_ENDPOINTS.md) · [License](../../LICENSE) · [Changelog](../../CHANGELOG.md) · [Previous guide index](https://github.com/booarkz-cpu/shop-by-boo/blob/0eedcef9d09389b7080232c4e1e7bfc28f27846f/docs/en/README.md).
