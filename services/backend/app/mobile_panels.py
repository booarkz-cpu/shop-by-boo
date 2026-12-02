"""Module panels for the Android and iOS admin apps: one generic screen instead of a native screen per module.

``GET /api/admin/mobile/panels`` returns cards built by the modules themselves::

    {"id": "payment_methods", "title": "Способы оплаты",
     "rows": [{"label": "СБП", "value": "ЮKassa → RollyPay", "tone": "ok"}],
     "actions": [{"label": "Выключить", "method": "PUT", "path": "/api/admin/payments/methods", "body": {...},
                  "confirm": "…"}]}

The apps show the rows and turn each action into a button that sends exactly that request to an ``/api/admin/``
path with the admin's own session — the server checks the permission of every action as for the web admin. A new
module adds its builder to ``BUILDERS``; the apps need no update.
"""
from __future__ import annotations

import logging
from uuid import uuid4

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from .db import get_db
from .security import PERMISSIONS, require_permission

logger = logging.getLogger("vpnshop.mobile_panels")
router = APIRouter()

NAMES = {"yookassa": "ЮKassa", "rollypay": "RollyPay", "platega": "Platega", "cryptobot": "CryptoBot", "freekassa": "Freekassa", "cloudpayments": "CloudPayments", "lava": "Lava", "pal24": "Pal24", "mulenpay": "Mulen Pay", "wata": "WATA", "antilopay": "Antilopay", "aurapay": "AuraPay", "anore": "Anore", "cashera": "Cashera", "paritypay": "ParityPay", "tribute": "Tribute"}


def row(label: str, value, tone: str = "") -> dict:
    return {"label": label, "value": str(value), "tone": tone}


def action(label: str, method: str, path: str, body: dict | None = None, confirm: str = "") -> dict:  # noqa: D401
    assert path.startswith("/api/admin/")
    return {"label": label, "method": method, "path": path, "body": body or {}, "confirm": confirm}


async def payment_methods_panel(db: AsyncSession) -> dict:
    from .payment_methods import METHODS, load
    from .payments_api import provider_configured
    config = await load(db)
    ready = provider_configured()
    rows = [row("Выбор способа клиентом", "включён" if config["enabled"] else "выключен", "ok" if config["enabled"] else "")]
    actions = [action("Выключить выбор способа" if config["enabled"] else "Включить выбор способа", "PUT", "/api/admin/payments/methods",
                      {"enabled": not config["enabled"], "routes": config["routes"]})]
    for method, title in METHODS.items():
        order = config["routes"][method]
        working = [p for p in order if ready.get(p)]
        rows.append(row(title, " → ".join(NAMES.get(p, p) for p in order) or "нет касс", "ok" if working else "warn"))
        for index, provider in enumerate(order[1:], 1):
            moved = list(order)
            moved[index - 1], moved[index] = moved[index], moved[index - 1]
            actions.append(action(f"{title}: {NAMES.get(provider, provider)} выше", "PUT", "/api/admin/payments/methods",
                                  {"enabled": config["enabled"], "routes": {**config["routes"], method: moved}}))
    return {"id": "payment_methods", "title": "Способы оплаты", "rows": rows, "actions": actions}


async def hot_standby_panel(db: AsyncSession) -> dict:
    from .hot_standby import get_standby
    data = await get_standby(db, None)
    repl, beat = data["replication"], data["heartbeat"] or {}
    rows = [row("Резерв ожидается", "да" if data["config"].get("enabled") else "нет")]
    if repl.get("supported"):
        rows.append(row("Роль этого сервера", "резерв" if repl.get("in_recovery") else "основной"))
        for r in repl.get("replicas", []):
            rows.append(row(f"Реплика {r['address']}", f"{r['state']}, отставание {r['lag_seconds']} с", "ok" if r["state"] == "streaming" else "warn"))
    rows.append(row("Агент резерва", ("на связи" if data["heartbeat_fresh"] else "молчит") if beat.get("at") else "не установлен",
                    "ok" if data["heartbeat_fresh"] else "warn"))
    if beat.get("drill"):
        d = beat["drill"]
        rows.append(row("Учебное повышение", f"прошло {str(d.get('at'))[:10]}" if d.get("ok") else f"не прошло: {str(d.get('error'))[:120]}",
                        "ok" if d.get("ok") else "bad"))
    if beat.get("files"):
        rows.append(row("Файлы на резерве", f"скопированы {str(beat['files'].get('at'))[:16]}" if beat["files"].get("ok") else "ошибка копирования",
                        "ok" if beat["files"].get("ok") else "warn"))
    for p in data["problems"]:
        rows.append(row(p["title"], p["detail"], "bad" if p["severity"] == "critical" else "warn"))
    return {"id": "hot_standby", "title": "Горячий резерв", "rows": rows, "actions": [
        action("Выключить оповещения резерва" if data["config"].get("enabled") else "Резерв настроен — следить", "PUT", "/api/admin/standby",
               {"enabled": not data["config"].get("enabled"), "lag_alert_seconds": data["config"].get("lag_alert_seconds", 300)})]}


async def autoscale_panel(db: AsyncSession) -> dict:
    from .node_autoscale import get_autoscale
    data = await get_autoscale(db, None)
    cfg, last = data["config"], data["last"] or {}
    rows = [row("Включено", "да" if cfg["enabled"] else "нет"), row("Режим", "авто (Hetzner)" if cfg["mode"] == "auto" else "рекомендации")]
    if last:
        rows.append(row("Нагрузка", f"{last.get('load')} на ноду, нод онлайн {last.get('online')}",
                        "warn" if last.get("action") else "ok"))
        if last.get("reason"):
            rows.append(row("Решение", last["reason"]))
    for c in data["created"]:
        rows.append(row(f"Создана {c['name']}", c["ip"]))
    toggle = {k: v for k, v in cfg.items()}
    return {"id": "node_autoscale", "title": "Автомасштабирование нод", "rows": rows, "actions": [
        action("Выключить" if cfg["enabled"] else "Включить", "PUT", "/api/admin/nodes/autoscale", {**toggle, "enabled": not cfg["enabled"]}),
        action("Режим: рекомендации" if cfg["mode"] == "auto" else "Режим: авто (Hetzner)", "PUT", "/api/admin/nodes/autoscale",
               {**toggle, "mode": "recommend" if cfg["mode"] == "auto" else "auto"},
               "" if cfg["mode"] == "auto" else "Магазин будет сам создавать и удалять серверы в Hetzner. Включить?")]}


async def block_monitor_panel(db: AsyncSession) -> dict:
    from .block_monitor import get_monitor
    data = await get_monitor(db, None)
    rows = [row("Реагировать на блокировки", "да" if data["config"].get("enabled") else "нет"),
            row("Пробы", ", ".join(f"{p['name']} ({p['region']})" for p in data.get("probes", [])) or "нет")]
    for target, info in (data.get("blocked") or {}).items():
        rows.append(row(f"Заблокировано: {info.get('label', target)}", ", ".join(info.get("regions", [])), "bad"))
    return {"id": "block_monitor", "title": "Монитор блокировок", "rows": rows, "actions": []}


def toggle(label_on: str, label_off: str, on: bool, method: str, path: str, body_on: dict, body_off: dict, confirm: str = "") -> dict:
    return action(label_off if on else label_on, method, path, body_off if on else body_on, "" if on else confirm)


async def moderation_panel(db: AsyncSession) -> dict:
    from .moderation import get_moderation
    data = await get_moderation(db, None)
    cfg, scan = data["config"], data["scan"]
    rows = [row("Регистрация по приглашениям", "да" if cfg.get("invite_only") else "нет"),
            row("Временные почтовые ящики", "запрещены" if cfg.get("block_disposable", True) else "разрешены"),
            row("Чёрный список", f"Telegram ID {data['blacklist'].get('telegram_ids', 0)}, email {data['blacklist'].get('emails', 0)}, "
                                 f"доменов {data['blacklist'].get('domains', 0)}"),
            row("Заблокировали бота", f"{scan.get('blocked', 0)} (проверено {scan.get('checked', 0)} из {scan.get('total', 0)})"
                if scan else "проверка не запускалась"),
            row("Можно удалить неактивных", data["cleanup_candidates"])]
    base = {"block_disposable": cfg.get("block_disposable", True), "disposable_extra": cfg.get("disposable_extra", []),
            "invite_only": cfg.get("invite_only", False)}
    return {"id": "moderation", "title": "Модерация", "rows": rows, "actions": [
        toggle("Включить регистрацию по приглашениям", "Выключить регистрацию по приглашениям", cfg.get("invite_only", False),
               "PUT", "/api/admin/moderation", {**base, "invite_only": True}, {**base, "invite_only": False},
               "Новые клиенты смогут зарегистрироваться только по приглашению. Включить?"),
        action("Проверить, кто заблокировал бота", "POST", "/api/admin/moderation/blocked-scan"),
        action("Удалить неактивных, заблокировавших бота", "POST", "/api/admin/moderation/blocked-cleanup", None,
               f"Будут закрыты аккаунты: {data['cleanup_candidates']}. Это необратимо. Продолжить?")]}


async def guard_panel(db: AsyncSession) -> dict:
    from .grace_access import get_grace
    from .panel_guard import get_guard
    guard = await get_guard(db, None)
    grace = await get_grace(db, None)
    g, c = guard["config"], grace["config"]
    rows = [row("Техработы при падении панели", "включено" if g["enabled"] else "выключено"),
            row("Сейчас", "техработы включены защитой" if guard["state"].get("active") else "панель отвечает", "bad" if guard["state"].get("active") else "ok"),
            row("Льготный доступ после окончания", f"{c['hours']} ч" if c["enabled"] else "выключен"),
            row("Сейчас в льготном доступе", grace["in_grace"]),
            row("Сброс трафика при оплате", "да" if c.get("reset_traffic_on_payment") else "нет")]
    grace_body = {k: c.get(k) for k in ("enabled", "hours", "cooldown_days", "reset_traffic_on_payment", "mode", "squad")}
    return {"id": "access_guard", "title": "Доступ и защита", "rows": rows, "actions": [
        toggle("Включить техработы при падении панели", "Выключить техработы при падении панели", g["enabled"], "PUT", "/api/admin/panel-guard",
               {**g, "enabled": True}, {**g, "enabled": False}),
        toggle("Включить льготный доступ", "Выключить льготный доступ", c["enabled"], "PUT", "/api/admin/grace",
               {**grace_body, "enabled": True}, {**grace_body, "enabled": False}),
        toggle("Сбрасывать трафик при оплате", "Не сбрасывать трафик при оплате", bool(c.get("reset_traffic_on_payment")), "PUT", "/api/admin/grace",
               {**grace_body, "reset_traffic_on_payment": True}, {**grace_body, "reset_traffic_on_payment": False})]}


async def errors_panel(db: AsyncSession) -> dict:
    from .error_log import list_errors
    data = await list_errors(False, db, None)
    rows = [row("Открытых ошибок", data["open"], "bad" if data["open"] else "ok")]
    for e in data["items"][:5]:
        rows.append(row(f"{e['logger']} ×{e['count']}", e["message"][:160], "warn"))
    return {"id": "errors", "title": "Журнал ошибок", "rows": rows,
            "actions": [action("Отметить все решёнными", "POST", "/api/admin/errors/resolve-all")] if data["open"] else []}


async def growth_panel(db: AsyncSession) -> dict:
    from .daily_billing import enabled as daily_on
    from .guest_checkout import enabled as guest_on
    from .pinned_message import get_pinned
    from .referral_contests import current
    from .support_autoreply import get_autoreply
    contest = await current(db)
    pinned = (await get_pinned(db, None))["message"]
    auto = await get_autoreply(db, None)
    daily, guest = await daily_on(db), await guest_on(db)
    rows = [row("Конкурс рефералов", contest.title if contest else "нет активного"),
            row("Закреплённое сообщение", (pinned.get("progress") or {}).get("sent", 0) if pinned.get("active") else "нет"),
            row("Автоответы поддержки", f"включены, отправлено {auto.get('sent', 0)}" if auto["enabled"] else "выключены"),
            row("Суточные тарифы", "включены" if daily else "выключены"),
            row("Покупка по email без Telegram", "включена" if guest else "выключена")]
    auto_body = {k: auto[k] for k in ("min_score", "use_llm")}
    return {"id": "growth", "title": "Продажи и поддержка", "rows": rows, "actions": [
        toggle("Включить автоответы", "Выключить автоответы", auto["enabled"], "PUT", "/api/admin/support/autoreply",
               {**auto_body, "enabled": True}, {**auto_body, "enabled": False}),
        toggle("Включить суточные тарифы", "Выключить суточные тарифы", daily, "PUT", "/api/admin/daily-billing", {"enabled": True}, {"enabled": False}),
        toggle("Включить покупку по email", "Выключить покупку по email", guest, "PUT", "/api/admin/guest-checkout", {"enabled": True}, {"enabled": False})]
        + ([action("Снять закреплённое сообщение", "DELETE", "/api/admin/pinned-message", None, "Сообщение открепится у всех клиентов. Продолжить?")]
           if pinned.get("active") else [])}


async def quality_panel(db: AsyncSession) -> dict:
    from .connection_quality import admin_quality
    data = await admin_quality(db, None)
    rows = [row("Операторов в отчётах", len(data["carriers"])), row("Проблемных пар", len(data["flagged"]), "bad" if data["flagged"] else "ok")]
    for c in data["flagged"][:6]:
        rows.append(row(f"{c['carrier']} → {c['server']}", f"успешно {int(c['success'] * 100)} % из {c['attempts']}", "bad"))
    return {"id": "connection_quality", "title": "Качество связи", "rows": rows, "actions": []}


async def churn_panel(db: AsyncSession) -> dict:
    from .churn import churn
    data = await churn(db, None)
    rows = [row("Под угрозой ухода", len(data["at_risk"]), "warn" if data["at_risk"] else "ok"),
            row("Автопредложение", f"{data['config']['percent']} %, порог {data['config']['threshold']}" if data["config"]["auto"] else "выключено")]
    actions = []
    for r in data["at_risk"][:5]:
        rows.append(row(f"{r['name']} — {r['score']}", "; ".join(r["reasons"])[:160], "warn"))
        actions.append(action(f"Скидка: {r['name']}", "POST", f"/api/admin/churn/{r['user_id']}/offer", None,
                              f"Отправить персональную скидку {data['config']['percent']} %?"))
    return {"id": "churn", "title": "Риск оттока", "rows": rows, "actions": actions}


async def pnl_panel(db: AsyncSession) -> dict:
    from .pnl import report
    data = await report(db, 2)
    last = data["months"][-1]
    rows = [row("Месяц", last["month"]), row("Выручка", last["revenue"]), row("Комиссии касс", last["fees"]),
            row("Расходы", sum(float(v) for v in last["costs"].values())), row("Реклама", last["ads"]),
            row("Прибыль", last["profit"], "ok" if float(last["profit"]) >= 0 else "bad"),
            row("Прибыль на клиента", data["profit_per_customer"] or "—")]
    return {"id": "pnl", "title": "Прибыль и расходы", "rows": rows, "actions": []}


async def sub_proxy_panel(db: AsyncSession) -> dict:
    from .sub_proxy import get_proxy
    data = await get_proxy(db, None)
    cfg = data["config"]
    day = data["last_24h"]
    rows = [row("Прослойка подписки", "включена" if cfg["enabled"] else "выключена", "ok" if cfg["enabled"] else ""),
            row("Адрес зеркала", cfg.get("public_base") or "не задан"),
            row("Запросов за сутки", sum(day.values())), row("Заглушек устройствам", day.get("blocked", 0)),
            row("Ошибок панели", day.get("error", 0), "bad" if day.get("error") else "ok"),
            row("Заблокировано устройств", len(cfg.get("blocked_hwids") or []))]
    body = {k: v for k, v in cfg.items() if k != "blocked_hwids"}
    actions = [] if not cfg.get("public_base") else [toggle("Включить прослойку", "Выключить прослойку", cfg["enabled"], "PUT", "/api/admin/sub-proxy",
                                                            {**body, "enabled": True}, {**body, "enabled": False},
                                                            "Клиенты начнут получать ссылку подписки на домене зеркала. Включить?")]
    return {"id": "sub_proxy", "title": "Прослойка подписки", "rows": rows, "actions": actions}


async def sessions_panel(db: AsyncSession) -> dict:
    from .vpn_sessions import CONFIG_KEY, DEFAULT, _load, get_anomalies
    cfg = await _load(db, CONFIG_KEY, DEFAULT)
    items = (await get_anomalies(db, None))["anomalies"]
    rows = [row("Сбор сессий", f"каждые {cfg['interval_min']} мин" if cfg["enabled"] else "выключен"),
            row("Аномалий сейчас", len(items), "bad" if any(a["level"] == "red" for a in items) else ("warn" if items else "ok"))]
    for a in items[:6]:
        rows.append(row(f"#{a.get('user_id') or a.get('panel_user')}", "; ".join(f"{h['name']}: {h['value']}" for h in a["hits"]), "bad" if a["level"] == "red" else "warn"))
    from .vpn_sessions import geography
    geo = await geography(7, db, None)
    if geo["countries"]:
        rows.append(row("Страны за 7 дней", ", ".join(f"{c['country']} {c['users']}" for c in geo["countries"][:6])))
    actions = [toggle("Включить сбор сессий", "Выключить сбор сессий", cfg["enabled"], "PUT", "/api/admin/sessions/config",
                      {**cfg, "enabled": True}, {**cfg, "enabled": False})]
    actions += [action(f"Сбросить соединения #{a['user_id']}", "POST", f"/api/admin/users/{a['user_id']}/drop-connections", None,
                       "Все соединения клиента будут разорваны. Продолжить?") for a in items[:3] if a.get("user_id")]
    return {"id": "sessions", "title": "Сессии и аномалии", "rows": rows, "actions": actions}


async def gateways_panel(db: AsyncSession) -> dict:
    """v28.45 «Здоровье касс»: the last probe of every configured extra gateway and the notifications that never came."""
    from .gateway_ops import DEFAULT, STATE_KEY, _load, notifications_report
    from .gateways import GATEWAYS
    state = await _load(db, STATE_KEY, {})
    rows = []
    for g in GATEWAYS.values():
        if not g.configured():
            continue
        p = state.get(g.name)
        if not p:
            rows.append(row(g.title, "ещё не проверялась"))
        elif p.get("ok"):
            rows.append(row(g.title, f"работает · {p.get('latency_ms')} мс", "ok"))
        else:
            rows.append(row(g.title, f"{p.get('error')}{' · вне очереди' if p.get('taken_out') else ''}", "bad"))
    if not rows:
        rows.append(row("Дополнительные кассы", "не настроены"))
    notes = await notifications_report(db, 7, notify_minutes=int(DEFAULT["notify_minutes"]))
    for n in notes["providers"]:
        if n["without_notification"]:
            rows.append(row(f"{n['provider']}: без уведомления", f"{n['without_notification']} из {n['paid']}", "warn"))
    return {"id": "gateways", "title": "Здоровье касс", "rows": rows,
            "actions": [action("Проверить кассы сейчас", "POST", "/api/admin/gateways/probe")]}


async def status_page_panel(db: AsyncSession) -> dict:
    """v28.47 «Страница статуса»: what customers see now, subscribers, outage news on/off."""
    from sqlalchemy import func, select
    from .models import StatusSubscriber
    from .status_page import CONFIG_KEY, DEFAULT, _load, build
    cfg = {**DEFAULT, **(await _load(db, CONFIG_KEY, DEFAULT))}
    page = await build(db)
    subs = int(await db.scalar(select(func.count()).select_from(StatusSubscriber)) or 0)
    tone = {"operational": "ok", "degraded": "warn", "outage": "bad"}.get(page["overall"], "")
    rows = [row("Сейчас", page["overall_label"], tone), row("Подписчиков на новости о сбоях", subs)]
    rows += [row(r["country"], f"{r['label']} · {r['online']}/{r['total']}", "bad" if r["status"] == "outage" else "warn") for r in page["regions"] if r["status"] != "operational"][:6]
    actions = [toggle("Сообщать подписчикам о сбоях", "Не сообщать подписчикам", cfg["notify"], "PUT", "/api/admin/status-page/config",
                      {**cfg, "notify": True}, {**cfg, "notify": False})]
    return {"id": "status_page", "title": "Страница статуса", "rows": rows, "actions": actions}


async def corporate_panel(db: AsyncSession) -> dict:
    """v28.48 «Компании»: seats in use, companies awaiting payment, invoices to mark paid."""
    from sqlalchemy import select
    from .corporate import paid, users_of
    from .models import CorporateAccount, CorporateInvoice
    companies = (await db.execute(select(CorporateAccount).where(CorporateAccount.plan_id.is_not(None)).order_by(CorporateAccount.id))).scalars().all()
    rows = [row("Компаний", len(companies))]
    for c in companies[:8]:
        used = len(await users_of(db, c))
        rows.append(row(c.name, f"{used}/{c.seats} мест · {'до ' + c.paid_until.strftime('%d.%m') if c.paid_until else 'не оплачено'}", "ok" if paid(c) else "warn"))
    issued = (await db.execute(select(CorporateInvoice).where(CorporateInvoice.status == "issued").order_by(CorporateInvoice.id))).scalars().all()
    actions = [action(f"Счёт № {i.number} оплачен ({i.amount})", "POST", f"/api/admin/corporate/invoices/{i.id}/paid", None,
                      f"Деньги по счёту № {i.number} пришли? Доступ сотрудников продлится.") for i in issued[:4]]
    if issued:
        rows.append(row("Счетов ждут оплаты", len(issued), "warn"))
    return {"id": "corporate", "title": "Компании", "rows": rows, "actions": actions}


async def payment_fraud_panel(db: AsyncSession) -> dict:
    """v28.49 «Антифрод платежей»: reviews and refusals of the week, rules on/off."""
    from .payment_fraud import load, reviews
    cfg = await load(db)
    r = await reviews(7, db, None)
    rows = [row("Правила", "включены" if cfg.get("enabled") else "выключены", "ok" if cfg.get("enabled") else "warn"),
            row("На проверке за 7 дней", len(r["reviews"]), "warn" if r["reviews"] else "ok"),
            row("Отклонено за 7 дней", len(r["blocked"]), "warn" if r["blocked"] else "ok")]
    rows += [row(f"#{x['user_id']} · риск {x['score']}", ", ".join(sorted((x.get("signals") or {}).keys())) or "—", "warn") for x in r["reviews"][:4]]
    body = {k: v for k, v in cfg.items()}
    return {"id": "payment_fraud", "title": "Антифрод платежей", "rows": rows,
            "actions": [toggle("Включить правила", "Выключить правила", bool(cfg.get("enabled")), "PUT", "/api/admin/fraud/payment-rules",
                               {**body, "enabled": True}, {**body, "enabled": False}, "Без правил платежи проверяются только базовой оценкой. Выключить?")]}

async def freeze_panel(db: AsyncSession) -> dict:
    """v28.50 «Заморозка подписки»: frozen now, rules on/off, thaw of the nearest ones."""
    from datetime import datetime
    from .subscription_freeze import load
    from .models import SubscriptionFreeze
    from sqlalchemy import select
    cfg = await load(db)
    current = (await db.execute(select(SubscriptionFreeze).where(SubscriptionFreeze.ended_at.is_(None)).order_by(SubscriptionFreeze.until).limit(50))).scalars().all()
    rows = [row("Заморозка", "доступна клиентам" if cfg.get("enabled") else "выключена", "ok" if cfg.get("enabled") else ""),
            row("Правила", f"{cfg['min_days']}–{cfg['max_days']} дн. за раз, {cfg['year_days']} дн. и {cfg['year_times']} раз в год"),
            row("Заморожено сейчас", len(current))]
    now = datetime.utcnow()
    rows += [row(f"Подписка #{f.subscription_id}", f"до {f.until:%d.%m} ({max(0, (f.until - now).days)} дн.)") for f in current[:5]]
    actions = [toggle("Разрешить заморозку", "Запретить заморозку", bool(cfg.get("enabled")), "PUT", "/api/admin/freeze",
                      {**cfg, "enabled": True}, {**cfg, "enabled": False}, "Новые заморозки станут недоступны (текущие доработают). Выключить?")]
    actions += [action(f"Разморозить #{f.subscription_id}", "POST", f"/api/admin/freeze/{f.subscription_id}/thaw", None,
                       "Разморозить сейчас? Неиспользованные дни заморозки вычтутся из срока.") for f in current[:3]]
    return {"id": "freeze", "title": "Заморозка подписки", "rows": rows, "actions": actions}


async def dunning_panel(db: AsyncSession) -> dict:
    """v28.50 «Повторные попытки автопродления»: declined renewals and the rules."""
    from .dunning import load, stats
    cfg = await load(db)
    st = await stats(db)
    rows = [row("Правила", "включены" if cfg.get("enabled") else "прежняя схема", "ok" if cfg.get("enabled") else "warn"),
            row("Повторы через, ч", ", ".join(str(h) for h in cfg.get("retry_hours") or [])),
            row("Ждут повторного списания", st["past_due"], "warn" if st["past_due"] else "ok"),
            row("Автопродление выключено после отказов", st["switched_off"], "warn" if st["switched_off"] else "ok"),
            row("Продлено с баланса за 30 дней", st["wallet_30d"])]
    return {"id": "dunning", "title": "Повторные попытки автопродления", "rows": rows,
            "actions": [toggle("Включить правила", "Выключить правила", bool(cfg.get("enabled")), "PUT", "/api/admin/dunning",
                               {**cfg, "enabled": True}, {**cfg, "enabled": False}, "Вернуть прежнюю схему без сообщений клиентам?")]}



async def loyalty_panel(db: AsyncSession) -> dict:
    """v28.51 «Уровни лояльности»: customers per level, cashback of the month, on/off."""
    from .loyalty import admin_loyalty, load
    cfg = await load(db)
    d = await admin_loyalty(db, None)
    rows = [row("Уровни", "включены" if cfg.get("enabled") else "выключены", "ok" if cfg.get("enabled") else "")]
    rows += [row(lv["title"], f"{d['members'].get(lv['key'], 0)} клиентов · кешбэк {lv.get('cashback_percent', 0)}% · скидка {lv.get('discount_percent', 0)}%") for lv in cfg["levels"]]
    rows.append(row("Кешбэк за 30 дней", f"{d['cashback_30d']} ₽"))
    body = {"enabled": True, "hold_days": cfg["hold_days"], "levels": cfg["levels"]}
    return {"id": "loyalty", "title": "Уровни лояльности", "rows": rows,
            "actions": [toggle("Включить уровни", "Выключить уровни", bool(cfg.get("enabled")), "PUT", "/api/admin/loyalty",
                               body, {**body, "enabled": False}, "Кешбэк и скидки уровней перестанут действовать. Выключить?")]}


async def feedback_panel(db: AsyncSession) -> dict:
    """v28.52 «Оценки и NPS»: support rating and NPS of 90 days, by operator."""
    from .feedback import load, report
    cfg = await load(db)
    r = await report(db, 90)
    rows = [row("Оценка поддержки", f"{r['csat']['average']} из 5 ({r['csat']['count']})" if r["csat"]["count"] else "оценок нет",
                "warn" if r["csat"]["average"] is not None and r["csat"]["average"] < 4 else "ok"),
            row("NPS", f"{r['nps']['score']} ({r['nps']['count']} ответов)" if r["nps"]["count"] else "ответов нет",
                "warn" if r["nps"]["score"] is not None and r["nps"]["score"] < 0 else "ok")]
    rows += [row(o["operator"], f"{o['average']} из 5 · {o['count']}") for o in r["csat"]["operators"][:5]]
    return {"id": "feedback", "title": "Оценки поддержки и NPS", "rows": rows,
            "actions": [toggle("Просить оценку ответа", "Не просить оценку ответа", bool(cfg["csat_enabled"]), "PUT", "/api/admin/feedback",
                               {**cfg, "csat_enabled": True}, {**cfg, "csat_enabled": False}),
                        toggle("Включить опрос NPS", "Выключить опрос NPS", bool(cfg["nps_enabled"]), "PUT", "/api/admin/feedback",
                               {**cfg, "nps_enabled": True}, {**cfg, "nps_enabled": False})]}


async def cohorts_panel(db: AsyncSession) -> dict:
    """v28.52 «Когорты»: the last six months of first payments, still with us after 1 and 3 months."""
    from .cohorts import build
    data = await build(db, 6)
    cell = lambda v: "—" if v is None else f"{v}%"  # noqa: E731
    rows = [row(c["month"], f"{c['size']} кл. · 1 мес. {cell(c['m1'])} · 3 мес. {cell(c['m3'])} · {c['revenue']} ₽") for c in data["cohorts"][-6:]]
    return {"id": "cohorts", "title": "Когорты", "rows": rows or [row("Когорт", "оплат пока нет")], "actions": []}


async def digest_panel(db: AsyncSession) -> dict:
    """v28.52 «Еженедельная сводка»: on/off and «Отправить сейчас»."""
    from .weekly_digest import DAYS, load
    cfg = await load(db)
    body = {"enabled": True, "weekday": cfg["weekday"], "time": cfg["time"]}
    return {"id": "digest", "title": "Еженедельная сводка",
            "rows": [row("Сводка", f"{DAYS[int(cfg['weekday'])]}, {cfg['time']} МСК" if cfg["enabled"] else "выключена", "ok" if cfg["enabled"] else ""),
                     row("Последняя", cfg.get("last_day") or "—")],
            "actions": [toggle("Присылать каждую неделю", "Не присылать сводку", bool(cfg["enabled"]), "PUT", "/api/admin/digest", body, {**body, "enabled": False}),
                        action("Отправить сводку сейчас", "POST", "/api/admin/digest/send")]}


async def speed_panel(db: AsyncSession) -> dict:
    """v28.53 «Скорость у клиентов»: median speed per server from the apps (7 days), slow ones first."""
    from .speed_test import load, quality
    cfg = await load(db)
    servers = await quality(db, cfg=cfg)
    rows = [row(s["server"], f"{s['median_mbps']} Мбит/с · {s['runs']} замеров" + (f" · {s['median_ping_ms']} мс" if s["median_ping_ms"] is not None else ""),
                "warn" if s["slow"] else "ok") for s in servers[:8]]
    return {"id": "speedtest", "title": "Скорость у клиентов", "rows": rows or [row("Замеров", "пока нет")],
            "actions": [toggle("Включить проверку скорости", "Выключить проверку скорости", bool(cfg["enabled"]), "PUT", "/api/admin/speedtest",
                               {**cfg, "enabled": True}, {**cfg, "enabled": False})]}


async def forecast_panel(db: AsyncSession) -> dict:
    """v28.53 «Прогноз нагрузки нод»: days to the limit, flagged nodes first."""
    from .node_forecast import report
    r = await report(db)
    rows = [row(n["name"], f"{n['peak']}/{n['capacity']} ({n['load_percent']}%) · " + (f"~{n['days_left']} дн. до лимита" if n["days_left"] is not None else "рост не виден"),
                "warn" if n["flagged"] else "ok") for n in r["nodes"][:8]]
    cfg = r["config"]
    return {"id": "forecast", "title": "Прогноз нагрузки нод", "rows": rows or [row("Данных", "пока нет")],
            "actions": [toggle("Включить прогноз", "Выключить прогноз", bool(cfg["enabled"]), "PUT", "/api/admin/nodes/forecast",
                               {**cfg, "enabled": True}, {**cfg, "enabled": False})]}


async def dns_filter_panel(db: AsyncSession) -> dict:
    """v28.54 «Фильтр рекламы и детский режим»: squads set, customers per filter."""
    from sqlalchemy import func, select
    from .dns_filter import MODES, load
    from .models import Subscription
    cfg = await load(db)
    counts = dict((await db.execute(select(Subscription.dns_filter, func.count()).where(Subscription.dns_filter.is_not(None))
                                    .group_by(Subscription.dns_filter))).all())
    rows = [row("Фильтры", "доступны клиентам" if cfg.get("enabled") else "выключены", "ok" if cfg.get("enabled") else ""),
            row("Сквадов настроено", len(cfg.get("squads") or {}), "" if cfg.get("squads") else "warn")]
    rows += [row(title, f"{int(counts.get(key, 0))} подписок") for key, title in MODES.items()]
    return {"id": "dns_filter", "title": "Фильтр рекламы и детский режим", "rows": rows,
            "actions": [toggle("Открыть фильтры клиентам", "Скрыть фильтры", bool(cfg.get("enabled")), "PUT", "/api/admin/dns-filter",
                               {**cfg, "enabled": True}, {**cfg, "enabled": False})]}


async def geoip_panel(db: AsyncSession) -> dict:
    """v28.54 «Регионы клиентов» (GeoLite2): the database and the top regions of the week."""
    from .geoip import load, status
    from .vpn_sessions import geography
    st = status(await load(db))
    geo = await geography(7, db, None)
    rows = [row("База GeoLite2", f"от {st['updated_at'][:10]}, {st['size_mb']} МБ" if st["database"] and st["updated_at"] else ("загружена" if st["database"] else "не загружена"),
                "ok" if st["database"] else "warn")]
    if st["error"]:
        rows.append(row("Ошибка", st["error"], "bad"))
    rows += [row(f"{r['country']} · {r['region']}", r["users"]) for r in geo.get("regions", [])[:6]]
    return {"id": "geoip", "title": "Регионы клиентов", "rows": rows,
            "actions": [action("Обновить базу регионов", "POST", "/api/admin/geoip/update")] if st["key_set"] else []}


async def ripe_panel(db: AsyncSession) -> dict:
    """v28.54 «RIPE Atlas — доступность из России»: last verdicts and «Проверить сейчас»."""
    from .ripe_atlas import CONFIG_KEY, DEFAULT, _load, public
    cfg = public(await _load(db, CONFIG_KEY, DEFAULT))
    rows = [row("Автопроверка", f"раз в {cfg['interval_hours']} ч, {cfg['probes']} зондов {cfg['country']}" if cfg["enabled"] else "выключена",
                "ok" if cfg["enabled"] else ""),
            row("Последний запуск", (cfg.get("last_run") or "—")[:16].replace("T", " "), "bad" if cfg.get("last_error") else "")]
    rows += [row(r.get("label") or t, f"{r['ok']} из {r['total']}", "ok" if r["reachable"] else "bad") for t, r in list((cfg.get("last_results") or {}).items())[:6]]
    return {"id": "ripe_atlas", "title": "RIPE Atlas — доступность из России", "rows": rows,
            "actions": [action("Проверить сейчас", "POST", "/api/admin/ripe-atlas/run")] if cfg["key_set"] else []}


async def payment_journal_panel(db: AsyncSession) -> dict:
    """v28.73 «Уведомления касс»: accepted and refused gateway notifications of the week."""
    from .payment_journal import journal
    j = await journal(db, "", 7, 20)
    s = j["summary"]
    rows = [row("Обработано за 7 дней", s["processed"], "ok"), row("Ждут повтора", s["retry"], "warn" if s["retry"] else "ok"),
            row("Отклонено", s["refused"], "warn" if s["refused"] else "ok")]
    rows += [row(f"{r['provider']} · HTTP {r['status']}", r["reason"], "warn") for r in j["refused"][:4]]
    rows += [row(f"{e['provider']} · {e['order_id'] or e['payment_id']}", e["error"] or "", "bad") for e in j["accepted"] if e["status"] == "retry"][:3]
    return {"id": "payment_journal", "title": "Уведомления касс", "rows": rows, "actions": []}


async def legal_panel(db: AsyncSession) -> dict:
    """v28.73 «Юридические документы»: seller details filled in and the state of the three documents."""
    from .info_pages import load as load_page
    from .legal_docs import KINDS, load, missing
    seller = await load(db)
    gaps = missing(seller)
    rows = [row("Реквизиты", "заполнены" if not gaps else "не заполнено: " + ", ".join(gaps), "ok" if not gaps else "warn")]
    titles = {"offer": "Оферта", "privacy": "Политика конфиденциальности", "rules": "Правила пользования"}
    for kind in KINDS:
        page = await load_page(db, kind)
        state = "нет" if not page else ("опубликован" if page.get("enabled", True) else "выключен")
        rows.append(row(titles[kind], state, "ok" if state == "опубликован" else "warn"))
    return {"id": "legal", "title": "Юридические документы", "rows": rows,
            "actions": [action("Заполнить документы из шаблона", "POST", "/api/admin/legal/apply", {"kinds": list(KINDS), "overwrite": False},
                               "Документы запишутся выключенными, изменённые вручную не тронутся. Продолжить?")]}


async def panel_api_panel(db: AsyncSession) -> dict:
    from .panel_api_stats import flush, report
    await flush(db)
    data = await report(db, 24)
    rows = [row("Запросов к панели за сутки", data["total"]),
            row("Ошибок", data["errors"], "bad" if data["total"] and data["errors"] * 20 > data["total"] else "ok"),
            row("Пиковый час", f"{data['peak_hour'][11:16] or '—'} — {data['peak_calls']}")]
    rows += [row(s["source"], f"{s['calls']} · {s['avg_ms']} мс") for s in data["sources"][:5]]
    return {"id": "panel_api", "title": "Запросы к панели", "rows": rows, "actions": []}


BUILDERS = [payment_methods_panel, hot_standby_panel, autoscale_panel, block_monitor_panel, moderation_panel, guard_panel,
            errors_panel, growth_panel, quality_panel, churn_panel, pnl_panel, sub_proxy_panel, sessions_panel, panel_api_panel, gateways_panel, status_page_panel, corporate_panel, payment_fraud_panel, freeze_panel, dunning_panel, loyalty_panel, feedback_panel, cohorts_panel, digest_panel, speed_panel, forecast_panel, dns_filter_panel, geoip_panel, ripe_panel, payment_journal_panel, legal_panel]


# These labels are rendered directly by existing RU/EN/UK native clients.
# User-authored incident content is kept verbatim and is never translated here.
_INCIDENT_TEXT = {
    "ru": {
        "center": "Центр инцидентов", "latest": "Последние инциденты", "editing": "Редактирование",
        "web": "Создание, заметки и разбор — в полной web-панели приложения.",
        "empty": "Инцидентов пока нет", "phase": "Стадия", "owner": "Владелец", "unassigned": "Не назначен",
        "severity": "Уровень", "impact": "Влияние", "none": "Не указано", "created": "Создан",
        "resolved_at": "Устранён", "report": "Разбор", "draft": "Черновик: отчёт не заполнен",
        "documented": "Отчёт заполнен", "history": "История", "history_empty": "Подтверждённых записей пока нет",
        "historical": "историческая ссылка / источник недоступен", "alerts": "Оповещения", "actions": "Действия",
        "saved_state": "Сохранённое состояние", "linked_at": "Время привязки",
        "more": "Остальные записи — в полной web-панели", "unknown": "Неизвестно",
        "error": "Ошибка", "unavailable": "Не удалось загрузить инциденты. Обновите данные.",
        "confirm": "Подтвердить переход? При изменении карточки сначала обновите данные.",
        "detected": "Обнаружен", "acknowledged": "Принят в работу", "investigating": "Расследуется",
        "mitigated": "Влияние снижено", "resolved": "Устранён", "postmortem": "Разбор инцидента",
        "to_acknowledged": "Принять в работу", "to_investigating": "Начать расследование",
        "to_mitigated": "Подтвердить снижение влияния", "to_resolved": "Подтвердить устранение",
        "to_postmortem": "Начать разбор", "low": "Низкий", "medium": "Средний", "high": "Высокий", "critical": "Критический",
        "created_event": "Создание", "phase_changed": "Переход стадии", "metadata_changed": "Изменение карточки",
        "note_added": "Внутренняя заметка", "postmortem_saved": "Разбор сохранён", "link_added": "Связь добавлена",
        "link_removed": "Связь удалена", "legacy_status_observed": "Наблюдение прежнего статуса", "observation": "Наблюдение",
    },
    "en": {
        "center": "Incident center", "latest": "Latest incidents", "editing": "Editing",
        "web": "Create incidents, add notes and edit postmortems in the app's full web panel.",
        "empty": "No incidents yet", "phase": "Phase", "owner": "Owner", "unassigned": "Unassigned",
        "severity": "Severity", "impact": "Impact", "none": "Not specified", "created": "Created",
        "resolved_at": "Resolved at", "report": "Postmortem", "draft": "Draft: report is empty",
        "documented": "Report has content", "history": "Timeline", "history_empty": "No recorded events yet",
        "historical": "historical / unavailable", "alerts": "Alerts", "actions": "Actions",
        "saved_state": "Saved state", "linked_at": "Linked at",
        "more": "More records are available in the full web panel", "unknown": "Unknown",
        "error": "Error", "unavailable": "Could not load incidents. Refresh the data.",
        "confirm": "Confirm this transition? Refresh first if the incident has changed.",
        "detected": "Detected", "acknowledged": "Acknowledged", "investigating": "Investigating",
        "mitigated": "Mitigated", "resolved": "Resolved", "postmortem": "Postmortem",
        "to_acknowledged": "Acknowledge", "to_investigating": "Investigate",
        "to_mitigated": "Confirm mitigation", "to_resolved": "Resolve incident", "to_postmortem": "Start postmortem",
        "low": "Low", "medium": "Medium", "high": "High", "critical": "Critical",
        "created_event": "Created", "phase_changed": "Phase transition", "metadata_changed": "Details updated",
        "note_added": "Internal note", "postmortem_saved": "Postmortem saved", "link_added": "Record linked",
        "link_removed": "Link removed", "legacy_status_observed": "Legacy status observed", "observation": "Observation",
    },
    "uk": {
        "center": "Центр інцидентів", "latest": "Останні інциденти", "editing": "Редагування",
        "web": "Створення, нотатки та розбір — у повній web-панелі застосунку.",
        "empty": "Інцидентів поки немає", "phase": "Стадія", "owner": "Власник", "unassigned": "Не призначено",
        "severity": "Рівень", "impact": "Вплив", "none": "Не вказано", "created": "Створено",
        "resolved_at": "Усунуто", "report": "Розбір", "draft": "Чернетка: звіт не заповнено",
        "documented": "Звіт заповнено", "history": "Історія", "history_empty": "Підтверджених записів поки немає",
        "historical": "історичне посилання / джерело недоступне", "alerts": "Сповіщення", "actions": "Дії",
        "saved_state": "Збережений стан", "linked_at": "Час прив’язки",
        "more": "Інші записи — у повній web-панелі", "unknown": "Невідомо",
        "error": "Помилка", "unavailable": "Не вдалося завантажити інциденти. Оновіть дані.",
        "confirm": "Підтвердити перехід? Якщо інцидент змінився, спочатку оновіть дані.",
        "detected": "Виявлено", "acknowledged": "Прийнято в роботу", "investigating": "Розслідується",
        "mitigated": "Вплив зменшено", "resolved": "Усунуто", "postmortem": "Розбір інциденту",
        "to_acknowledged": "Прийняти в роботу", "to_investigating": "Почати розслідування",
        "to_mitigated": "Підтвердити зменшення впливу", "to_resolved": "Підтвердити усунення", "to_postmortem": "Почати розбір",
        "low": "Низький", "medium": "Середній", "high": "Високий", "critical": "Критичний",
        "created_event": "Створення", "phase_changed": "Перехід стадії", "metadata_changed": "Зміна картки",
        "note_added": "Внутрішня нотатка", "postmortem_saved": "Розбір збережено", "link_added": "Зв’язок додано",
        "link_removed": "Зв’язок видалено", "legacy_status_observed": "Спостереження попереднього статусу", "observation": "Спостереження",
    },
}


def _incident_excerpt(value, limit=500):
    value = str(value or "")
    return value if len(value) <= limit else value[:limit] + "…"


async def incident_panels(db: AsyncSession, admin, language: str = "ru") -> list[dict]:
    """Native V1 supports bounded summaries and fixed, versioned POST actions.

    Editing uses the existing full-panel SSO path. No new input schema is sent to
    clients that cannot render it, and none of these reads changes incident state.
    """
    from . import incidents

    permissions = PERMISSIONS.get(getattr(admin, "role", ""), set())
    if "ops.incidents" not in permissions:
        return []
    labels = _INCIDENT_TEXT.get(language, _INCIDENT_TEXT["ru"])
    summaries = await incidents.list_incidents(db, limit=5)
    panels = [{"id": "incidents", "title": labels["center"], "rows": [
        row(labels["latest"], len(summaries) if summaries else labels["empty"]),
        row(labels["editing"], labels["web"]),
    ], "actions": []}]
    for summary in summaries:
        card = await incidents.incident_detail(db, summary["id"], limit=3, permissions=permissions)
        phase = card["phase"]
        rows = [row(labels["phase"], labels.get(phase, labels["unknown"])),
                row(labels["severity"], labels.get(card["severity"], card["severity"])),
                row(labels["owner"], (card.get("owner") or {}).get("label") or labels["unassigned"]),
                row(labels["impact"], _incident_excerpt(card.get("impact")) or labels["none"]),
                row(labels["created"], card["created_at"])]
        if card.get("resolved_at"):
            rows.append(row(labels["resolved_at"], card["resolved_at"]))
        rows.append(row(labels["report"], labels["documented"] if card["postmortem_state"] == "documented" else labels["draft"]))
        if card.get("postmortem"):
            rows.append(row(labels["report"], _incident_excerpt(card["postmortem"])))
        if not card["timeline"]:
            rows.append(row(labels["history"], labels["history_empty"]))
        for entry in card["timeline"]:
            kind = "created_event" if entry["kind"] == "created" else entry["kind"]
            value = f"{entry['recorded_at']} · {labels.get(kind, labels['observation'])}"
            if entry["actor"].get("label"):
                value += " · " + entry["actor"]["label"]
            data = entry.get("data") or {}
            if entry["kind"] == "phase_changed":
                value += f" · {labels.get(data.get('from'), labels['unknown'])} → {labels.get(data.get('to'), labels['unknown'])}"
            if data.get("note"):
                value += " · " + _incident_excerpt(data["note"], 200)
            rows.append(row(labels["history"], value))
        if card.get("timeline_next_before_id"):
            rows.append(row(labels["history"], labels["more"]))
        for collection, label in ((card["linked_alerts"], "alerts"), (card["actions"], "actions")):
            for link in collection[:3]:
                value = f"{_incident_excerpt(link['label'], 180)} · {_incident_excerpt(link['source_ref'], 80)}"
                if link["snapshot"].get("status"):
                    value += f" · {labels['saved_state']}: {_incident_excerpt(link['snapshot']['status'], 64)}"
                value += f" · {labels['linked_at']}: {link['created_at']}"
                if not link["source_available"]:
                    value += " · " + labels["historical"]
                rows.append(row(labels[label], value, "warn" if not link["source_available"] else ""))
            if len(collection) > 3:
                rows.append(row(labels[label], labels["more"]))
        actions = []
        for phase in card["allowed_transitions"]:
            if "to_" + phase not in labels:
                continue
            actions.append(action(labels["to_" + phase], "POST", f"/api/admin/v41/incidents/{card['id']}/transition", {
                "phase": phase, "note": "", "expected_version": card["version"],
                "expected_state_token": card["state_token"], "operation_key": str(uuid4()),
            }, labels["confirm"]))
        panels.append({"id": f"incident-{card['id']}", "title": f"#{card['id']} · {card['title']}",
                       "rows": rows, "actions": actions})
    return panels


@router.get("/api/admin/mobile/panels")
async def mobile_panels(db: AsyncSession = Depends(get_db), admin=Depends(require_permission("ops.diagnostics")), request: Request = None):
    panels = []
    for build in BUILDERS:
        try:
            panels.append(await build(db))
        except Exception as exc:  # noqa: BLE001 — one broken module must not hide the others
            logger.warning("mobile panel %s failed: %s", build.__name__, exc)
            await db.rollback()
            panels.append({"id": build.__name__, "title": build.__name__, "rows": [row("Ошибка", str(exc)[:200], "bad")], "actions": []})
    if "ops.incidents" in PERMISSIONS.get(getattr(admin, "role", ""), set()):
        from .incidents import pick_language
        language = pick_language(request.headers.get("accept-language") if request else None)
        try:
            panels.extend(await incident_panels(db, admin, language))
        except Exception:  # an unavailable history must not become an empty, healthy card
            logger.exception("mobile incident panels failed")
            await db.rollback()
            labels = _INCIDENT_TEXT[language]
            panels.append({"id": "incidents", "title": labels["center"],
                           "rows": [row(labels["error"], labels["unavailable"], "bad")], "actions": []})
    return {"panels": panels}
