"""Operator alerts and launch readiness.

Every five minutes the worker looks for problems an operator must act on and sends them to the
alert recipients (``ALERT_TELEGRAM_CHAT_ID``, falling back to ``ADMIN_TELEGRAM_ID``, and
``ALERT_EMAIL``): a paid order whose VPN access failed or is stuck, a payment agent with an open
circuit breaker, a background worker without a heartbeat, Remnawave unreachable, a monitoring
check failing three times in a row, a failed backup. Each problem is sent once and repeated at
most every ``REPEAT`` hours while it lasts; when it disappears a short "resolved" note follows.

``GET /api/admin/ops/readiness`` lists what a live launch still needs (bot, Mini App address,
Remnawave and its webhook, payment agents, plans, backups, alert recipients).
"""
from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .config import settings
from .db import get_db
from .models import (AppSetting, BackupJob, MonitoringCheck, Payment, PaymentProviderHealth, Plan, RemnawaveEvent,
                     User, WorkerState)
from .security import require_permission

logger = logging.getLogger(__name__)
router = APIRouter()
PREFIX = "ops_alert:"
REPEAT = timedelta(hours=6)
TICK_SECONDS = 300
STUCK_AFTER = timedelta(minutes=15)
STALE_WORKER = timedelta(minutes=3)


@dataclass
class Problem:
    key: str
    title: str
    detail: str
    severity: str = "high"


def recipients() -> dict:
    chat = str(settings.alert_telegram_chat_id or "") or (str(settings.admin_telegram_id) if settings.admin_telegram_id else "")
    return {"telegram": bool(chat and settings.bot_token), "telegram_chat": chat,
            "email": bool(settings.alert_email and settings.smtp_host)}


def rich_card(text: str) -> dict:
    """A Telegram «rich card» for an operator alert: the title in bold, the details as a quote, «key: value» lines as
    an aligned table and buttons into the admin panel (sections named in the text) — plain text stays the e-mail."""
    from html import escape
    lines = [x for x in text.splitlines()]
    title, rest = (lines[0] if lines else ""), [x for x in lines[1:] if x.strip()]
    pairs = [x.split(":", 1) for x in rest if ":" in x and len(x.split(":", 1)[0]) <= 28 and not x.startswith("http")]
    prose = [x for x in rest if not (":" in x and len(x.split(":", 1)[0]) <= 28 and not x.startswith("http"))]
    parts = [f"<b>{escape(title)}</b>"]
    if prose:
        parts.append("<blockquote>" + escape("\n".join(prose))[:2500] + "</blockquote>")
    if pairs:
        width = min(28, max(len(k.strip()) for k, _ in pairs))
        table = "\n".join(f"{k.strip()[:width].ljust(width)}  {v.strip()}" for k, v in pairs[:15])
        parts.append("<pre>" + escape(table)[:1200] + "</pre>")
    admin = f"https://{settings.admin_domain}" if settings.admin_domain and settings.admin_domain != "localhost" else ""
    buttons = []
    if admin:
        low = text.lower()
        for token, label, tab in (("нод", "Ноды", "nodes"), ("касс", "Кассы", "providers"), ("резерв", "Резервные копии", "backups"),
                                  ("платеж", "Платежи", "payments"), ("подписк", "Прослойка подписки", "nodes")):
            if token in low and not any(b["text"] == label for b in buttons):
                buttons.append({"text": label, "url": f"{admin}/#{tab}"})
        buttons = buttons[:2] + [{"text": "Админ-панель", "url": admin}]
    body = {"text": "\n\n".join(parts)[:4096], "parse_mode": "HTML", "disable_web_page_preview": True}
    if buttons:
        body["reply_markup"] = {"inline_keyboard": [buttons[i:i + 2] for i in range(0, len(buttons), 2)]}
    return body


async def send(text: str) -> bool:
    """Telegram (alert chat, else the owner) and e-mail; never raises."""
    sent = False
    target = recipients()
    if target["telegram"]:
        try:
            import httpx
            async with httpx.AsyncClient(timeout=10, trust_env=False) as client:
                r = await client.post(f"https://api.telegram.org/bot{settings.bot_token}/sendMessage",
                                      json={"chat_id": target["telegram_chat"], **rich_card(text)})
                if not r.is_success:  # an HTML detail Telegram refuses: the plain text still arrives
                    r = await client.post(f"https://api.telegram.org/bot{settings.bot_token}/sendMessage",
                                          json={"chat_id": target["telegram_chat"], "text": text[:4096]})
            sent = r.is_success
        except Exception as exc:
            logger.warning("Operator alert was not sent to Telegram: %s", exc)
    if target["email"]:
        try:
            await asyncio.to_thread(_email, text)
            sent = True
        except Exception as exc:
            logger.warning("Operator alert was not e-mailed: %s", exc)
    return sent


def _email(text: str) -> None:
    import smtplib
    from email.message import EmailMessage
    msg = EmailMessage()
    msg["Subject"] = "Корги Люси: " + text.splitlines()[0][:120]
    msg["From"] = settings.smtp_from or settings.smtp_user
    msg["To"] = settings.alert_email
    msg.set_content(text)
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as smtp:
        smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password)
        smtp.send_message(msg)


# The owner's recovery targets (docs/OWNER_DECISIONS.md, 2026-11-14): at most one hour of data lost (RPO), the shop
# back within four hours (RTO). REQ-INFRA-0026/0030: targets agreed by the owner, not invented.
RPO = timedelta(hours=1)
RTO = timedelta(hours=4)
RPO_GRACE = timedelta(minutes=20)          # a backup takes a while; an hourly one is late after 1 h 20 min


def recovery_point(schedule: str, last_completed: datetime | None, now: datetime, interval_seconds: int) -> list[tuple[str, str, str]]:
    """Why the recovery point objective is not met now: (key, title, detail); empty when it is."""
    if schedule == "off" or not interval_seconds:
        return [("rpo:schedule", "Резервные копии по расписанию выключены",
                 f"Цель — терять не больше {int(RPO.total_seconds() // 3600)} ч данных. Безопасность → Резервные копии → «Каждый час».")]
    out = []
    if interval_seconds > RPO.total_seconds():
        out.append(("rpo:schedule", "Копии делаются реже цели RPO",
                    f"Расписание — раз в {interval_seconds // 3600} ч, а цель — терять не больше 1 ч данных. "
                    "Безопасность → Резервные копии → «Каждый час»."))
    elif last_completed is None or now - last_completed > RPO + RPO_GRACE:
        age = "ни одной" if last_completed is None else f"последняя {int((now - last_completed).total_seconds() // 60)} мин назад"
        out.append(("rpo:late", "Свежей резервной копии нет", f"Копия делается каждый час, но {age}. Проверьте «Резервные копии» и журнал воркера."))
    return out


async def recovery_point_problems(db: AsyncSession, now: datetime) -> list[Problem]:
    from .backups_api import BACKUP_INTERVALS, DEFAULT_SCHEDULE, backup_blocked, setting_value
    schedule = await setting_value(db, "backup_schedule", DEFAULT_SCHEDULE)
    if schedule != "off" and await backup_blocked(db) == "password":
        return [Problem("rpo:password", "Резервные копии не делаются: нет пароля шифрования",
                        "Копии шифруются, а пароль не задан. Безопасность → Резервные копии → задайте пароль (не короче 12 символов) "
                        "и сохраните его отдельно от сервера: без него копию не открыть.", "medium")]
    last = await db.scalar(select(BackupJob.created_at).where(BackupJob.status == "completed").order_by(BackupJob.created_at.desc()).limit(1))
    return [Problem(key, title, detail, "medium") for key, title, detail in
            recovery_point(schedule, last, now, BACKUP_INTERVALS.get(schedule, 0))]


# v28.146.0 (REQ-INFRA-0027, 0038): the HTTPS certificates of the shop's own domains. Caddy renews them by itself; when
# it cannot (DNS moved, port 80 closed, rate limit) the first sign is the date. Asked at most every 6 hours.
CERT_WARN_DAYS, CERT_CRITICAL_DAYS = 14, 3
CERT_EVERY = timedelta(hours=6)
_CERT_CACHE: dict = {"at": None, "days": {}}


def shop_hosts() -> list[str]:
    from urllib.parse import urlsplit
    hosts = {settings.api_domain, settings.admin_domain, *(urlsplit(u).hostname or "" for u in
             (settings.public_base_url, settings.mini_app_url, getattr(settings, "cabinet_url", "")))}
    return sorted(h.lower() for h in hosts if h and "." in h and h != "localhost" and not h.replace(".", "").isdigit())


def cert_days_left(host: str, timeout: float = 5.0) -> int | None:
    """Days until the certificate served for ``host`` on 443 expires; None when it cannot be read."""
    import socket
    import ssl
    try:
        context = ssl.create_default_context()
        with socket.create_connection((host, 443), timeout=timeout) as raw, context.wrap_socket(raw, server_hostname=host) as tls:
            not_after = tls.getpeercert()["notAfter"]
        return (datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z") - datetime.utcnow()).days
    except (OSError, ssl.SSLError, KeyError, ValueError):
        return None


def certificate_problems(days: dict[str, int | None]) -> list[Problem]:
    out = []
    for host, left in sorted(days.items()):
        if left is None or left >= CERT_WARN_DAYS:
            continue
        critical = left < CERT_CRITICAL_DAYS
        out.append(Problem(f"cert:{host}", f"Сертификат {host} истекает" if left >= 0 else f"Сертификат {host} истёк",
                           (f"Осталось дней: {left}. " if left >= 0 else "") + "Caddy продлевает сам; если не продлил — проверьте, что "
                           "A-запись домена указывает на сервер и порты 80/443 открыты: docker compose logs caddy.",
                           "critical" if critical else "medium"))
    return out


async def certificate_check(now: datetime, read=None, *, db: AsyncSession | None = None) -> list[Problem]:
    import asyncio
    from . import observation_state
    read = read or cert_days_left
    now = observation_state.utc(now)
    hosts = shop_hosts()
    checked = _CERT_CACHE.get("at")
    checked = observation_state.utc(checked) if isinstance(checked, datetime) else None
    if checked is None or now < checked or now - checked >= CERT_EVERY or set(hosts) != set(_CERT_CACHE["days"]):
        lefts = await asyncio.gather(*(asyncio.to_thread(read, h) for h in hosts), return_exceptions=True) if hosts else []
        days = {host: left if type(left) is int and -365_000 <= left <= 365_000 else None for host, left in zip(hosts, lefts)}
        _CERT_CACHE.update(at=now, days=days)
    problems = certificate_problems(_CERT_CACHE["days"])
    if db is not None:
        counts = dict.fromkeys(observation_state.COUNT_STATES["certificates"], 0)
        known = []
        for left in _CERT_CACHE["days"].values():
            if left is None:
                counts["unknown"] += 1
                continue
            known.append(left)
            state = "expired" if left < 0 else "critical" if left < CERT_CRITICAL_DAYS else "warning" if left < CERT_WARN_DAYS else "valid"
            counts[state] += 1
        state = "unconfigured" if not hosts else "failed" if not known else "partial" if counts["unknown"] else "ok"
        await observation_state.record(db, "certificates", _CERT_CACHE["at"], state,
                                       counts=counts if known else None, minimum_days=min(known) if known else None)
        # A failed recheck cannot prove recovery of an expiry already reported.
        # Read only current unknown hosts, so the existing initial-unknown policy stays unchanged.
        unknown = [PREFIX + f"cert:{host}" for host, left in _CERT_CACHE["days"].items() if left is None]
        if unknown:
            rows = (await db.execute(select(AppSetting.key, AppSetting.value).where(AppSetting.key.in_(unknown)))).all()
            for key, raw in rows:
                previous = json.loads(raw)
                severity = previous.get("severity", "high")
                host = key[len(PREFIX + "cert:"):]
                problems.append(Problem(key[len(PREFIX):], f"Не удалось повторно проверить сертификат {host}",
                                        "Восстановление ранее отмеченного сертификата не подтверждено. "
                                        "Проверьте доступность домена и журнал Caddy; ожидается успешная проверка срока.", severity))
    return problems


async def certificate_monitor(db: AsyncSession, now: datetime) -> list[Problem]:
    """Publish the collector sample even without alert recipients; never probe from /metrics."""
    if settings.app_env == "production":
        return await certificate_check(now, db=db)
    from . import observation_state
    await observation_state.record(db, "certificates", now, "disabled")
    return []


# v28.147.0 (REQ-INFRA-0028): the server's clock. Webhook signatures with a time window, TOTP codes, certificates and
# the schedules all assume the clock is right; a drifting clock breaks them quietly. Compared with the Date header of a
# well-known HTTPS server every 6 hours (a second's precision is enough: the alert is for a minute and more).
CLOCK_SOURCE = "https://api.github.com"
CLOCK_MAX_DRIFT = timedelta(seconds=60)
_CLOCK_CACHE: dict = {"at": None, "drift": None}


def clock_drift(fetch_date=None) -> float | None:
    """Seconds this server is ahead (+) or behind (−) the source; None when the source did not answer."""
    import email.utils
    import urllib.request
    try:
        started = datetime.utcnow()
        if fetch_date is None:
            with urllib.request.urlopen(urllib.request.Request(CLOCK_SOURCE, method="HEAD"), timeout=5) as response:
                header = response.headers.get("Date")
        else:
            header = fetch_date()
        remote = email.utils.parsedate_to_datetime(header).replace(tzinfo=None)
        middle = started + (datetime.utcnow() - started) / 2
        return round((middle - remote).total_seconds(), 1)
    except Exception:  # noqa: BLE001 — no answer, no verdict
        return None


def clock_problems(drift: float | None) -> list[Problem]:
    if drift is None or abs(drift) < CLOCK_MAX_DRIFT.total_seconds():
        return []
    side = "спешат" if drift > 0 else "отстают"
    return [Problem("clock", "Часы сервера идут неверно",
                    f"Часы {side} на {abs(int(drift))} с. Подписи платёжных уведомлений, коды входа и расписания могут перестать работать. "
                    "Включите синхронизацию: timedatectl set-ntp true (проверка: timedatectl status).", "critical" if abs(drift) >= 300 else "medium")]


async def clock_check(now: datetime, read=None) -> list[Problem]:
    import asyncio
    if _CLOCK_CACHE["at"] is None or now - _CLOCK_CACHE["at"] >= CERT_EVERY:
        _CLOCK_CACHE.update(at=now, drift=await asyncio.to_thread(clock_drift, read))
    return clock_problems(_CLOCK_CACHE["drift"])


async def collect(db: AsyncSession, now: datetime | None = None, remnawave=None) -> list[Problem]:
    now = now or datetime.utcnow()
    day = now - timedelta(days=1)
    out: list[Problem] = []
    failed = (await db.execute(select(Payment).where(Payment.status.in_(("paid", "fulfilled")), Payment.fulfillment_status == "failed",
                                                     Payment.paid_at >= day).order_by(Payment.id).limit(20))).scalars().all()
    for p in failed:
        out.append(Problem(f"fulfillment:{p.id}", f"Оплата №{p.id} без доступа",
                           f"Клиент {p.user_id} оплатил {p.amount} {p.currency}, но выдача VPN не удалась: {(p.fulfillment_error or 'ошибка')[:200]}. "
                           "Платежи → найдите платёж → «Повторить».", "critical"))
    stuck = (await db.execute(select(Payment).where(Payment.status == "paid", Payment.fulfillment_status.in_(("pending", "processing")),
                                                    Payment.paid_at <= now - STUCK_AFTER, Payment.paid_at >= day).limit(20))).scalars().all()
    for p in stuck:
        out.append(Problem(f"stuck:{p.id}", f"Оплата №{p.id} ждёт выдачи",
                           f"Оплачено {round((now - p.paid_at).total_seconds() / 60)} мин назад, доступ ещё не выдан. Проверьте Remnawave и фоновые процессы."))
    for h in (await db.execute(select(PaymentProviderHealth).where(PaymentProviderHealth.enabled.is_(True),
                                                                   PaymentProviderHealth.circuit_open_until > now))).scalars():
        out.append(Problem(f"provider:{h.provider}", f"Касса {h.provider} временно отключена",
                           f"После {h.failure_count} ошибок подряд приём через {h.provider} приостановлен до {h.circuit_open_until:%H:%M} UTC. "
                           "Тарифы и оплата → Платёжные агенты."))
    for w in (await db.execute(select(WorkerState).where(WorkerState.last_seen_at < now - STALE_WORKER, WorkerState.last_seen_at >= day,
                                                         WorkerState.status != "stopped"))).scalars():
        out.append(Problem(f"worker:{w.worker_id}", f"Фоновый процесс {w.role} не отвечает",
                           f"{w.worker_id}: последняя отметка {w.last_seen_at:%H:%M} UTC. Выдача, продления и рассылки могут стоять: ./manage.sh status."))
    for c in (await db.execute(select(MonitoringCheck).where(MonitoringCheck.enabled.is_(True), MonitoringCheck.failure_streak >= 3))).scalars():
        out.append(Problem(f"monitor:{c.id}", f"Проверка «{c.name}» не проходит",
                           f"{c.failure_streak} раз подряд: {(c.last_error or c.last_status or '')[:200]}.", "medium"))
    # A refunded or charged-back top-up that was already spent leaves a negative wallet:
    # what was bought with it stays active, so an operator decides (restrict, recover).
    for u in (await db.execute(select(User).where(User.wallet_balance < 0, User.deleted_at.is_(None)).order_by(User.id).limit(20))).scalars():
        out.append(Problem(f"wallet_debt:{u.id}", f"Отрицательный баланс клиента №{u.id}",
                           f"Баланс {u.wallet_balance}: возвращённое пополнение уже потрачено. Клиенты → №{u.id}: ограничьте доступ или договоритесь о погашении.", "warning"))
    from .block_monitor import problems as block_problems
    for key, title, detail in await block_problems(db):
        out.append(Problem(key, title, detail, "critical"))
    from .connection_quality import problems as quality_problems
    for key, title, detail in await quality_problems(db):
        out.append(Problem(key, title, detail, "medium"))
    from .hot_standby import problems as standby_problems
    for key, title, detail, severity in await standby_problems(db, now):
        out.append(Problem(key, title, detail, severity))
    out += await recovery_point_problems(db, now)
    out += await certificate_monitor(db, now)
    if settings.app_env == "production":       # test and local stands have no public certificates to ask
        out += await clock_check(now)
    backup = await db.scalar(select(BackupJob).order_by(BackupJob.id.desc()).limit(1))
    if backup and backup.status == "failed" and backup.created_at >= day:
        out.append(Problem(f"backup:{backup.id}", "Резервная копия не создана", (backup.error or "ошибка")[:300] + ". Безопасность → Резервные копии."))
    from .models import BackupVerification
    verification = await db.scalar(select(BackupVerification).where(BackupVerification.status.in_(("passed", "failed")))
                                   .order_by(BackupVerification.id.desc()).limit(1))
    if verification and verification.status == "failed" and verification.created_at >= now - timedelta(days=8):
        out.append(Problem(f"restore:{verification.id}", "Резервная копия не восстанавливается",
                           f"Проверка копии №{verification.backup_id}: {(verification.error or 'ошибка')[:300]}. Создайте новую копию и проверьте её."))
    if settings.remnawave_url and settings.remnawave_token:
        try:
            from .main import RemnawaveClient
            await (remnawave or RemnawaveClient()).list_nodes(start=0, size=1)
        except Exception as exc:
            out.append(Problem("remnawave", "Remnawave недоступен", f"Панель не отвечает: {str(exc)[:200]}. Новые подписки не выдаются."))
    return out


async def dispatch(db: AsyncSession, problems: list[Problem], now: datetime | None = None, sender=None) -> dict:
    """Send new and repeating problems, note resolved ones; state lives in app_settings."""
    now = now or datetime.utcnow()
    sender = sender or send
    rows = {r.key[len(PREFIX):]: r for r in (await db.execute(select(AppSetting).where(AppSetting.key.like(PREFIX + "%")))).scalars()}
    current = {p.key: p for p in problems}
    sent, resolved = [], []
    for key, p in current.items():
        row = rows.get(key)
        state = json.loads(row.value) if row else {}
        last = datetime.fromisoformat(state["sent_at"]) if state.get("sent_at") else None
        if last and now - last < REPEAT:
            continue
        icon = {"critical": "🚨", "high": "⚠️", "medium": "🔔"}.get(p.severity, "⚠️")
        if await sender(f"{icon} {p.title}\n\n{p.detail}"):
            value = json.dumps({"sent_at": now.isoformat(), "title": p.title, "severity": p.severity}, ensure_ascii=False)
            if row:
                row.value = value
            else:
                db.add(AppSetting(key=PREFIX + key, value=value))
            sent.append(key)
    for key, row in rows.items():
        if key not in current:
            title = json.loads(row.value).get("title", key)
            await sender(f"✅ Решено: {title}")
            await db.delete(row)
            resolved.append(key)
    await db.commit()
    return {"sent": sent, "resolved": resolved}


async def ops_alert_scheduler(session_factory=None):
    from sqlalchemy.ext.asyncio import AsyncSession as Session
    from .db import engine
    factory = session_factory or (lambda: Session(engine, expire_on_commit=False))
    await asyncio.sleep(60)  # let the other workers report their first heartbeat
    while True:
        try:
            if recipients()["telegram"] or recipients()["email"]:
                async with factory() as db:
                    await dispatch(db, await collect(db))
                async with factory() as db:
                    await send_weekly_summary(db)
            else:
                async with factory() as db:
                    await certificate_monitor(db, datetime.utcnow())
                    await db.commit()
        except Exception:
            logger.exception("operator alert scheduler failed")
        await asyncio.sleep(TICK_SECONDS)


@router.get("/api/admin/ops/alerts")
async def alerts_status(db: AsyncSession = Depends(get_db), admin=Depends(require_permission("ops.diagnostics"))):
    target = recipients()
    open_rows = (await db.execute(select(AppSetting).where(AppSetting.key.like(PREFIX + "%")))).scalars().all()
    return {"recipients": {"telegram": target["telegram"], "email": target["email"]},
            "open": [{"key": r.key[len(PREFIX):], **json.loads(r.value)} for r in open_rows],
            "problems": [p.__dict__ for p in await collect(db)], "repeat_hours": int(REPEAT.total_seconds() // 3600)}


@router.post("/api/admin/ops/alerts/test")
async def alerts_test(admin=Depends(require_permission("ops.diagnostics"))):
    target = recipients()
    if not (target["telegram"] or target["email"]):
        from fastapi import HTTPException
        raise HTTPException(409, "Получатель оповещений не настроен: укажите ALERT_TELEGRAM_CHAT_ID или ADMIN_TELEGRAM_ID (и BOT_TOKEN) либо ALERT_EMAIL и SMTP")
    ok = await send(f"🐶 Проверка оповещений: {admin.email} — сообщения о сбоях приходят сюда.")
    return {"ok": ok}


@router.get("/api/admin/ops/readiness")
async def readiness(db: AsyncSession = Depends(get_db), admin=Depends(require_permission("ops.diagnostics"))):
    """What a live launch still needs: a list of checks with a short hint each."""
    from .payment_policy import PAYMENT_AGENTS
    now = datetime.utcnow()
    checks = []

    def check(key, title, ok, hint, level="required"):
        checks.append({"key": key, "title": title, "ok": bool(ok), "hint": "" if ok else hint, "level": level})

    check("bot", "Telegram-бот", settings.bot_token and settings.bot_username, "Задайте BOT_TOKEN и BOT_USERNAME в .env.")
    check("miniapp", "Адрес Mini App", str(settings.mini_app_url or "").startswith("https://"), "MINI_APP_URL должен начинаться с https://.")
    check("remnawave", "Remnawave", settings.remnawave_url and settings.remnawave_token, "Задайте REMNAWAVE_URL и REMNAWAVE_TOKEN.")
    last_event = await db.scalar(select(RemnawaveEvent.created_at).order_by(RemnawaveEvent.id.desc()).limit(1))
    check("remnawave_webhook", "Вебхуки Remnawave", settings.remnawave_webhook_secret and last_event,
          "Задайте REMNAWAVE_WEBHOOK_SECRET и включите WEBHOOK_ENABLED в панели (модуль 18)" if not settings.remnawave_webhook_secret
          else "Секрет задан, но событий от панели ещё не было: проверьте WEBHOOK_URL и WEBHOOK_SECRET_HEADER в панели.", "recommended")
    configured = [p for p in PAYMENT_AGENTS if _agent_configured(p)]
    check("payments", "Платёжные агенты", configured, "Задайте ключи хотя бы одного агента: YooKassa, Platega, RollyPay, CryptoBot или Freekassa (модуль 07).")
    check("reserve_payments", "Резервная касса", len(configured) >= 2,
          "Сейчас касса одна: при её сбое оплаты встанут. Добавьте ключи второй (RollyPay, Platega, Freekassa или CryptoBot) — "
          "заказы перейдут в неё сами; порядок — «Платёжные агенты → Очередь касс».", "recommended")
    check("plans", "Тарифы в продаже", await db.scalar(select(Plan.id).where(Plan.enabled.is_(True)).limit(1)), "Создайте и включите тариф (модуль 06).")
    backup = await db.scalar(select(BackupJob).where(BackupJob.status.in_(("completed", "done", "succeeded", "ok"))).order_by(BackupJob.id.desc()).limit(1))
    check("backup", "Резервная копия за сутки", backup and (backup.finished_at or backup.created_at) >= now - timedelta(days=1),
          "Создайте копию: bash scripts/backup.sh или Безопасность → Резервные копии.")
    target = recipients()
    from .models import BackupVerification
    checked = await db.scalar(select(BackupVerification).where(BackupVerification.status == "passed", BackupVerification.created_at >= now - timedelta(days=8))
                              .order_by(BackupVerification.id.desc()).limit(1))
    check("restore", "Проверка восстановления за неделю", checked,
          "Магазин раз в неделю сам восстанавливает последнюю копию во временную базу; запустить вручную — Безопасность → Резервные копии → «Проверить восстановление».",
          "recommended")
    check("alerts", "Оповещения о сбоях", target["telegram"] or target["email"], "Укажите ALERT_TELEGRAM_CHAT_ID (или ADMIN_TELEGRAM_ID) либо ALERT_EMAIL.", "recommended")
    from . import mobile_mirrors, telegram_backup
    tg_backup = await telegram_backup.load(db)
    check("telegram_backup", "Ежедневная копия базы в Telegram", tg_backup.get("enabled") and tg_backup.get("chat_id"),
          "Резервные копии → «Копия базы в Telegram»: закрытый канал с ботом и пароль шифрования. Копия вне сервера переживёт его потерю.",
          "recommended")
    mirrors = await mobile_mirrors.load(db)
    check("api_mirrors", "Резервный адрес API для приложений", settings.api_domains()[1:] or mirrors.get("mirrors"),
          "Купите второй домен на этот сервер и впишите его в API_MIRROR_DOMAINS (.env): приложения запомнят его заранее и перейдут сами, "
          "если основной домен заблокируют (Приложения → Резервные адреса API).", "recommended")
    from .hot_standby import CONFIG_KEY as STANDBY_KEY, _load as standby_load, replication as standby_replication
    standby = await standby_load(db, STANDBY_KEY, {})
    try:
        replicas = [r for r in (await standby_replication(db))["replicas"] if r["state"] == "streaming"]
    except Exception:  # noqa: BLE001 — a managed database may hide pg_stat_replication
        await db.rollback()
        replicas = []
    check("hot_standby", "Горячий резерв базы", standby.get("enabled") and replicas,
          "Второй сервер с потоковой копией базы: при потере основного данные не теряются, переключение — одной командой "
          "(Резервные копии → Горячий резерв, bash scripts/hot-standby.sh).", "recommended")
    from .support_ai import faq as support_faq
    faq_items = await support_faq(db)  # the knowledge base and the published FAQ page
    check("support_ai", "База знаний для ИИ-черновиков", len(faq_items) >= 5,
          "Поддержка → «База знаний ИИ-ассистента»: добавьте хотя бы 5 частых вопросов с ответами — черновики станут точнее.", "recommended")
    required = [c for c in checks if c["level"] == "required"]
    return {"ready": all(c["ok"] for c in required), "agents": configured, "checks": checks}


def _agent_configured(provider: str) -> bool:
    keys = {"yookassa": ("yookassa_shop_id", "yookassa_secret_key"), "platega": ("platega_merchant_id", "platega_secret"),
            "rollypay": ("rollypay_api_key", "rollypay_signing_secret"), "cryptobot": ("cryptobot_token",),
            "freekassa": ("freekassa_shop_id", "freekassa_secret1", "freekassa_secret2", "freekassa_api_key")}.get(provider, ())
    if not keys:
        from .gateways import GATEWAYS
        keys = GATEWAYS[provider].keys if provider in GATEWAYS else ()
    return bool(keys) and all(getattr(settings, k, "") for k in keys)


# ================================================================ weekly summary

SUMMARY_KEY = "ops_summary:last_week"


async def weekly_summary(db: AsyncSession, now: datetime | None = None) -> dict:
    """The last seven days in numbers: revenue, customers, churn, refunds, open problems."""
    from sqlalchemy import func
    from .models import RefundRequest, Subscription, User
    now = now or datetime.utcnow()
    since = now - timedelta(days=7)
    paid = (Payment.status.in_(("paid", "fulfilled")), Payment.paid_at >= since, Payment.paid_at < now, Payment.provider != "wallet")
    revenue = {cur: str(total) for cur, total in (await db.execute(
        select(Payment.currency, func.coalesce(func.sum(Payment.amount), 0)).where(*paid).group_by(Payment.currency))).all()}
    payments = int(await db.scalar(select(func.count()).select_from(Payment).where(*paid)) or 0)
    first_paid = select(Payment.user_id, func.min(Payment.paid_at).label("first")).where(
        Payment.status.in_(("paid", "fulfilled")), Payment.paid_at.is_not(None), Payment.purpose == "subscription").group_by(Payment.user_id).subquery()
    new_paying = int(await db.scalar(select(func.count()).select_from(first_paid).where(first_paid.c.first >= since, first_paid.c.first < now)) or 0)
    signups = int(await db.scalar(select(func.count()).select_from(User).where(User.created_at >= since, User.created_at < now)) or 0)
    # Ended this week and not renewed: the subscription's expiry is still in the past.
    ended = int(await db.scalar(select(func.count()).select_from(Subscription).where(
        Subscription.expires_at >= since, Subscription.expires_at < now)) or 0)
    active = int(await db.scalar(select(func.count()).select_from(Subscription).where(
        Subscription.expires_at > now, Subscription.lifecycle_status.in_(("active", "grace", "cancel_scheduled")))) or 0)
    refunds = (await db.execute(select(func.count(), func.coalesce(func.sum(RefundRequest.amount), 0)).where(
        RefundRequest.status == "refunded", RefundRequest.updated_at >= since, RefundRequest.updated_at < now))).one()
    problems = await collect(db, now)
    return {"from": since, "to": now, "revenue": revenue, "payments": payments, "new_paying": new_paying, "signups": signups,
            "ended": ended, "active": active, "refunds": {"count": int(refunds[0] or 0), "amount": str(refunds[1] or 0)},
            "problems": [p.title for p in problems]}


def summary_text(s: dict) -> str:
    money = ", ".join(f"{amount} {cur}" for cur, amount in sorted(s["revenue"].items())) or "0"
    lines = [f"📊 Неделя {s['from']:%d.%m}–{s['to']:%d.%m}",
             f"Выручка: {money} · оплат: {s['payments']}",
             f"Новые платящие: {s['new_paying']} · регистраций: {s['signups']}",
             f"Активных подписок: {s['active']} · закончились за неделю: {s['ended']}",
             f"Возвраты: {s['refunds']['count']} на {s['refunds']['amount']}"]
    lines.append("Сейчас проблем нет ✅" if not s["problems"] else "Открытые проблемы: " + "; ".join(s["problems"][:5]))
    return "\n".join(lines)


def summary_due(now: datetime, last: str | None) -> bool:
    """Monday from 09:00 Moscow time (06:00 UTC), once per ISO week."""
    week = f"{now.isocalendar()[0]}-{now.isocalendar()[1]:02d}"
    return now.weekday() == 0 and now.hour >= 6 and last != week


async def send_weekly_summary(db: AsyncSession, now: datetime | None = None, sender=None) -> bool:
    now = now or datetime.utcnow()
    row = await db.get(AppSetting, SUMMARY_KEY)
    if not summary_due(now, row.value if row else None):
        return False
    if not await (sender or send)(summary_text(await weekly_summary(db, now))):
        return False
    week = f"{now.isocalendar()[0]}-{now.isocalendar()[1]:02d}"
    if row:
        row.value = week
    else:
        db.add(AppSetting(key=SUMMARY_KEY, value=week))
    await db.commit()
    return True


@router.get("/api/admin/ops/summary")
async def summary_preview(db: AsyncSession = Depends(get_db), admin=Depends(require_permission("ops.diagnostics"))):
    data = await weekly_summary(db)
    return {**data, "text": summary_text(data)}


@router.post("/api/admin/ops/summary/send")
async def summary_send_now(db: AsyncSession = Depends(get_db), admin=Depends(require_permission("ops.diagnostics"))):
    target = recipients()
    if not (target["telegram"] or target["email"]):
        from fastapi import HTTPException
        raise HTTPException(409, "Получатель оповещений не настроен")
    return {"ok": await send(summary_text(await weekly_summary(db)))}
