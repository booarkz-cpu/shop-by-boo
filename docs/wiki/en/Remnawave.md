# Remnawave from the admin panel

The shop installs and maintains the Remnawave panel and nodes over SSH — no commands on the servers.

```mermaid
flowchart LR
    A[Shop admin panel] -->|SSH, plan with SHA-256| P[Panel server]
    A -->|SSH| N[Node servers]
    P -->|API| A
    N -->|node port open to the panel only| P
```

| Step | Where |
| --- | --- |
| Add a server, check the host key fingerprint, «Проверить» | «Серверы → Установка Remnawave» |
| Rotate to the shop's own key | «Сменить ключ» button |
| Pick a mode and domains, make and run the plan (with a 2FA code) | same place |
| Connect the shop to the panel | «Подключить магазин к этой панели» |
| Node modules: IPv6, Xray core, WARP, NetBird, Xray Checker | «Серверы → Расширения Remnawave» |
| Panel and node updates | «Обновления → Автообновление Remnawave» |

Step by step: [owner setup guide](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/en/OWNER_SETUP_GUIDE.md) (English), [installation guide](https://github.com/booarkz-cpu/shop-by-boo/blob/main/docs/ru/new/REMNAWAVE_INSTALLATION_GUIDE.md) (Russian).

## Check a node

Find the node by name in the servers section of Lucy Admin. Check its status, minutes offline and restart count. If it is disabled, ask the operator whether maintenance was planned. If it went offline, record the time and check the audit log for events around it. [Node monitoring guide (Russian)](../../NODE_MONITORING_RUNBOOK_RU.md).

## Check the automatic selection pool

In Lucy Admin, open the auto-selection pool under Servers. In v29.7.0, removing the tile preserves the selected hosts. Check whether the tile is available before interpreting the checkboxes. In the build from `main`, the [Xray JSON count](../../AUTO_SELECTION.md) reflects the published template. “No data” means the panel could not confirm its contents.
