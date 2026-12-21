# Corgi Lucy — free internet without the extra woof!

A VPN subscription shop on top of your Remnawave panel: a customer pays and receives access at once, and you
run everything from one admin panel.

> Current release **[v29.9.0](https://github.com/booarkz-cpu/shop-by-boo/releases/tag/v29.9.0)**, runtime/API `21.5.1`, shop migration `0097_feedback_callback_receipts`, Support Pro `0009`.

## Where to start

| Task | Page |
| --- | --- |
| Install the shop on a server | [Installation](Installation.md) |
| Connect payments | [Payments](Payments.md) |
| Set up the bot and Mini App | [Telegram](Telegram.md) |
| Learn the admin panel | [Admin panel](Admin.md) |
| Detailed guides | [Installation, admin panel, Remnawave, Android apps](../../en/guides/README.md) |
| Keep the shop updated | [Updates](Updates.md) |
| Back up and restore data | [Backups](Backup.md) |
| Install Remnawave and nodes from the admin panel | [Remnawave](Remnawave.md) |
| Point domains and get certificates | [Domains and TLS](Domains.md) |
| Android and iOS apps | [Mobile apps](Mobile.md) |
| 2FA, sign-in history, secrets | [Security](Security.md) |
| Something is broken | [Troubleshooting](Troubleshooting.md) |

## What you need first

1. **Server.** Start with a clean Ubuntu 24.04 or Debian 12 VPS and root access. Allow roughly 4 vCPUs, 8 GB of RAM and 40 GB of disk to build all the images.
2. **DNS.** Point the hostnames you choose at the server. The installer suggests `api`, `admin`, `app`, `cabinet` and `support` for the API, admin panel, Mini App, customer account and support service.
3. **A Remnawave panel** — address and API token. Without it the shop cannot deliver access.
4. **A Telegram bot** — a token from [@BotFather](https://t.me/BotFather).
5. **A payment provider** — keys from any supported provider. Without keys the shop runs, but cannot take money.

## How it works

```mermaid
flowchart LR
    C[Customer] --> B[Telegram bot]
    C --> M[Mini App]
    C --> W[Web cabinet]
    C --> A[Android / iOS]
    B --> API[Backend API]
    M --> API
    W --> API
    A --> API
    API --> DB[(PostgreSQL)]
    API --> R[(Redis)]
    API --> RW[Remnawave]
    P[Payment provider] -->|webhook| API
    AU[Admin panel] --> API
```

The customer pays → the provider sends a webhook → the shop verifies the signature and re-reads the amount from
the provider → a worker grants access in Remnawave → the customer receives a subscription link.

## Full documentation

The repository holds all documentation: [README](https://github.com/booarkz-cpu/shop-by-boo#readme),
[guides by task, in Russian](../../INDEX.md#руководства-по-задачам),
[API catalogue](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/API_ENDPOINTS.md).

## Languages

[Русский](../ru/Home.md) · [English](Home.md) · [Українська](../uk/Home.md)
