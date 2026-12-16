"""v28.50 «Заморозка подписки»: the customer pauses a paid subscription (holiday, a break) instead of cancelling it.

While frozen the panel user is switched off and the paid days are kept: the end date moves forward by the
frozen period at once (``expires_at`` += days, the panel's ``expireAt`` the same), so every expiry, renewal and
reminder job simply sees a later end. An early thaw takes back the unused frozen days. A purchase, a gift or bonus
days onto a frozen subscription thaw it first (``thaw``), so frozen days are never stacked with paid access.

Rules (``freeze.config``, off by default): days per freeze, total days and number of freezes in 365 days, only
paid subscriptions, at least N days left. Customers: cabinet, bot (/freeze), mobile API. Admin: «Тарифы →
Заморозка» and the mobile card; the operator can thaw any subscription.
"""
from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from .db import get_db
from .security import require_permission

logger = logging.getLogger("vpnshop.freeze")
router = APIRouter()
CONFIG_KEY = "freeze.config"
DEFAULT = {"enabled": False, "min_days": 3, "max_days": 30, "year_days": 30, "year_times": 2, "min_left_days": 1, "paid_only": True}


class FreezeConfigIn(BaseModel):
    enabled: bool = False
    min_days: int = Field(3, ge=1, le=90)
    max_days: int = Field(30, ge=1, le=180)
    year_days: int = Field(30, ge=1, le=365)
    year_times: int = Field(2, ge=1, le=24)
    min_left_days: int = Field(1, ge=0, le=30)
    paid_only: bool = True


class FreezeIn(BaseModel):
    days: int = Field(..., ge=1, le=180)
    subscription_id: int | None = None


class ThawIn(BaseModel):
    subscription_id: int | None = None


async def load(db: AsyncSession) -> dict:
    from .node_health import _load
    return {**DEFAULT, **(await _load(db, CONFIG_KEY, DEFAULT) or {})}


def _panel():
    from .remnawave import RemnawaveClient
    return RemnawaveClient()


def expiry_patch(until: datetime) -> dict:
    from .grace_access import panel_expiry_patch
    return panel_expiry_patch(until)


async def _current(db: AsyncSession, subscription_id: int):
    from .models import SubscriptionFreeze
    return await db.scalar(select(SubscriptionFreeze).where(SubscriptionFreeze.subscription_id == subscription_id,
                                                           SubscriptionFreeze.ended_at.is_(None)).order_by(SubscriptionFreeze.id.desc()).limit(1))


async def usage(db: AsyncSession, user_id: int, now: datetime | None = None) -> dict:
    """Days and freezes used in the last 365 days (an early thaw counts only the days really frozen)."""
    from .models import SubscriptionFreeze
    now = now or datetime.utcnow()
    rows = (await db.execute(select(SubscriptionFreeze).where(SubscriptionFreeze.user_id == user_id,
                                                              SubscriptionFreeze.started_at >= now - timedelta(days=365)))).scalars().all()
    days = 0
    for r in rows:
        end = r.ended_at or r.until
        days += max(1, -(-int((end - r.started_at).total_seconds()) // 86400))
    return {"times": len(rows), "days": days}


class FreezeRejected(HTTPException):
    """Keep the original API detail separate from editable Telegram messages."""

    def __init__(self, detail: str, key: str, **values):
        super().__init__(409, detail)
        self.key = key
        self.values = values

    def bot_text(self, lang: str) -> str:
        from .bot_texts import t
        return t(lang, self.key, **self.values)


async def _rejection(db: AsyncSession, user, sub, days: int, cfg: dict | None = None, now: datetime | None = None) -> FreezeRejected | None:
    from .models import Payment
    from .subscriptions import is_family_subscription
    cfg = cfg or await load(db)
    now = now or datetime.utcnow()
    if not cfg["enabled"]:
        return FreezeRejected("Заморозка подписки сейчас недоступна", "freeze_unavailable")
    if not sub:
        return FreezeRejected("Подписка не найдена", "subscription_not_found")
    if sub.lifecycle_status == "frozen":
        return FreezeRejected("Подписка уже заморожена", "freeze_already_frozen")
    if sub.lifecycle_status != "active" or sub.scheduled_cancel_at or not sub.expires_at or sub.expires_at <= now:
        return FreezeRejected("Заморозить можно только действующую подписку", "freeze_inactive")
    if user.restricted_at:
        return FreezeRejected("Аккаунт ограничен", "freeze_restricted")
    if sub.expires_at - now < timedelta(days=int(cfg["min_left_days"])):
        return FreezeRejected(f"До конца подписки меньше {cfg['min_left_days']} дн. — заморозка не нужна",
                              "freeze_too_late", days=cfg["min_left_days"])
    if await is_family_subscription(db, sub.id):
        return FreezeRejected("Семейную подписку замораживает владелец семьи", "freeze_family")
    if cfg["paid_only"] and not await db.scalar(select(Payment.id).where(Payment.subscription_id == sub.id, Payment.status.in_(("paid", "fulfilled"))).limit(1)):
        return FreezeRejected("Заморозить можно только оплаченную подписку", "freeze_unpaid")
    if days < int(cfg["min_days"]) or days > int(cfg["max_days"]):
        return FreezeRejected(f"Срок заморозки — от {cfg['min_days']} до {cfg['max_days']} дней",
                              "freeze_duration", minimum=cfg["min_days"], maximum=cfg["max_days"])
    used = await usage(db, user.id, now)
    if used["times"] >= int(cfg["year_times"]):
        return FreezeRejected(f"За год можно заморозить подписку не больше {cfg['year_times']} раз", "freeze_times", count=cfg["year_times"])
    if used["days"] + days > int(cfg["year_days"]):
        remaining = max(0, int(cfg["year_days"]) - used["days"])
        return FreezeRejected(f"Осталось дней заморозки в этом году: {remaining}", "freeze_days_left", days=remaining)
    return None


async def check(db: AsyncSession, user, sub, days: int, cfg: dict | None = None, now: datetime | None = None) -> str:
    """Why this subscription cannot be frozen for ``days`` (an empty string when it can)."""
    rejection = await _rejection(db, user, sub, days, cfg, now)
    return rejection.detail if rejection else ""


async def freeze(db: AsyncSession, user, sub, days: int, panel=None, actor: str = "customer") -> dict:
    from .activity_log import record
    from .models import SubscriptionFreeze
    rejection = await _rejection(db, user, sub, days)
    if rejection:
        raise rejection
    now = datetime.utcnow()
    until = now + timedelta(days=days)
    new_expiry = sub.expires_at + timedelta(days=days)
    if sub.remnawave_uuid:
        panel = panel or _panel()
        # The end date first: should the switch-off fail, the customer keeps working with a later end (no loss).
        await panel.patch_user(sub.remnawave_uuid, expiry_patch(new_expiry))
        await panel.disable_user(sub.remnawave_uuid)
    db.add(SubscriptionFreeze(subscription_id=sub.id, user_id=user.id, started_at=now, until=until, days=days,
                              expires_before=sub.expires_at))
    sub.expires_at = new_expiry
    sub.lifecycle_status = "frozen"
    if sub.next_renewal_at:
        sub.next_renewal_at = sub.next_renewal_at + timedelta(days=days)
    record(db, user.id, actor, "subscription.frozen", {"subscription_id": sub.id, "days": days, "until": until.isoformat()})
    await db.commit()
    return {"ok": True, "until": until.isoformat(), "expires_at": new_expiry.isoformat()}


async def thaw(db: AsyncSession, sub, panel=None, actor: str = "customer", commit: bool = False) -> bool:
    """End the freeze now; unused frozen days are taken back from the end date. A no-op for a live subscription."""
    if not sub or sub.lifecycle_status != "frozen":
        return False
    from .activity_log import record
    now = datetime.utcnow()
    row = await _current(db, sub.id)
    unused = (row.until - now) if row and row.until > now else timedelta(0)
    new_expiry = (sub.expires_at or now) - unused
    if sub.remnawave_uuid:
        panel = panel or _panel()
        await panel.patch_user(sub.remnawave_uuid, expiry_patch(new_expiry))
        await panel.enable_user(sub.remnawave_uuid)
    sub.expires_at = new_expiry
    if sub.next_renewal_at and unused:
        sub.next_renewal_at = sub.next_renewal_at - unused
    sub.lifecycle_status = "active"
    if row:
        row.ended_at = now
    record(db, sub.user_id, actor, "subscription.thawed", {"subscription_id": sub.id, "unused_hours": int(unused.total_seconds() // 3600)})
    if commit:
        await db.commit()
    return True


async def _thaw_if_due(db: AsyncSession, freeze_id: int, sub_id: int, now: datetime, panel):
    """Check the scanned pause again under the same subscription lock used by the cabinet."""
    from .models import Subscription, SubscriptionFreeze

    sub = await db.get(Subscription, sub_id, populate_existing=True, with_for_update={"skip_locked": True})
    if sub is None and await db.scalar(select(Subscription.id).where(Subscription.id == sub_id)) is not None:
        # The row exists but is busy. Leave the pause for the next pass.
        return None
    row = await db.get(SubscriptionFreeze, freeze_id, populate_existing=True)
    if not row or row.ended_at is not None or row.until > now:
        return None
    current = await _current(db, sub_id)
    if not sub or sub.lifecycle_status != "frozen" or not current or current.id != freeze_id:
        row.ended_at = now
        return None
    await thaw(db, sub, panel, actor="system")
    return sub.user_id, sub.expires_at


async def thaw_due(db: AsyncSession, panel=None, notify=None) -> list[int]:
    """Planned ends of freezes: the subscription works again and the customer gets a message."""
    from . import bot_texts
    from .config import settings
    from .models import SubscriptionFreeze, User
    now = datetime.utcnow()
    # Keep only scalar IDs across transactions. A rollback expires all ORM instances in the session.
    due = (await db.execute(
        select(SubscriptionFreeze.id, SubscriptionFreeze.subscription_id)
        .where(SubscriptionFreeze.ended_at.is_(None), SubscriptionFreeze.until <= now)
        .order_by(SubscriptionFreeze.until, SubscriptionFreeze.id).limit(100)
    )).all()
    done = []
    for freeze_id, sub_id in due:
        try:
            resumed = await _thaw_if_due(db, freeze_id, sub_id, now, panel)
            await db.commit()
        except Exception as exc:  # noqa: BLE001 — isolate failures and retry on the next pass
            logger.warning("thaw of subscription %s failed: %s", sub_id, exc)
            await db.rollback()
            continue
        if resumed is None:
            continue
        done.append(sub_id)
        user_id, expiry = resumed
        try:
            chat_id = await db.scalar(select(User.telegram_id).where(User.id == user_id))
            if not chat_id:
                continue
            if notify is None:
                from .main import notify_user_telegram as notify
            # Scheduled actions have no incoming Telegram language_code.
            await bot_texts.refresh(db)
            message = bot_texts.t(settings.default_language, "freeze_ended", date=f"{expiry:%d.%m.%Y}")
            await db.commit()
            await notify(chat_id, message)
        except Exception as exc:  # noqa: BLE001 — the subscription was already resumed
            await db.rollback()
            logger.debug("thaw notice for %s skipped: %s", user_id, exc)
    await db.commit()
    return done


async def status_for(db: AsyncSession, user, sub, *, bot_lang: str | None = None) -> dict:
    cfg = await load(db)
    used = await usage(db, user.id)
    row = await _current(db, sub.id) if sub else None
    reason = ""
    if not sub:
        reason = "Подписка не найдена"
    elif sub.lifecycle_status != "frozen":
        rejection = await _rejection(db, user, sub, int(cfg["min_days"]), cfg)
        if rejection:
            reason = rejection.bot_text(bot_lang) if bot_lang else rejection.detail
    return {"enabled": bool(cfg["enabled"]), "min_days": cfg["min_days"], "max_days": cfg["max_days"],
            "days_left": max(0, int(cfg["year_days"]) - used["days"]), "times_left": max(0, int(cfg["year_times"]) - used["times"]),
            "subscription_id": sub.id if sub else None,
            "frozen": {"since": row.started_at.isoformat(), "until": row.until.isoformat()} if row and sub.lifecycle_status == "frozen" else None,
            "reason": reason}


async def pause_target(db: AsyncSession, user, subscription_id: int | None = None):
    """Lock the account before the subscription, as in subscriptions.reserve_target.

    Annual limits cover all subscriptions. A second pause must read usage only
    after the first transaction has committed or rolled back.
    """
    from .models import User
    owner = await db.get(User, user.id, populate_existing=True, with_for_update=True)
    if not owner or owner.deleted_at or owner.merged_into_user_id is not None:
        return None
    return await _target(db, owner, subscription_id)


async def _target(db, user, subscription_id):
    from .subscriptions import owned
    return await owned(db, user.id, subscription_id, lock=True)


async def _loop():
    from .db import SessionLocal
    from .main import redis_client
    while True:
        await asyncio.sleep(300)
        try:
            if redis_client is not None and not await redis_client.set("lock:freeze", "1", nx=True, ex=280):
                continue
            async with SessionLocal() as db:
                await thaw_due(db)
        except Exception as exc:  # noqa: BLE001
            logger.warning("freeze pass failed: %s", exc)


def _start():
    from .main import _track_task
    _track_task(_loop())


router.add_event_handler("startup", _start)


@router.get("/api/me/freeze")
async def my_freeze(request: Request, subscription_id: int | None = None, db: AsyncSession = Depends(get_db)):
    from .main import user_from_token
    user = await user_from_token(request, db)
    return await status_for(db, user, await _target(db, user, subscription_id))


@router.post("/api/me/freeze")
async def freeze_mine(payload: FreezeIn, request: Request, db: AsyncSession = Depends(get_db)):
    from .main import user_from_token
    user = await user_from_token(request, db)
    return await freeze(db, user, await pause_target(db, user, payload.subscription_id), payload.days)


@router.post("/api/me/freeze/thaw")
async def thaw_mine(payload: ThawIn, request: Request, db: AsyncSession = Depends(get_db)):
    from .main import user_from_token
    user = await user_from_token(request, db)
    sub = await _target(db, user, payload.subscription_id)
    if not await thaw(db, sub, commit=True):
        raise HTTPException(409, "Подписка не заморожена")
    return {"ok": True, "expires_at": sub.expires_at.isoformat()}


@router.get("/api/admin/freeze")
async def admin_freeze(db: AsyncSession = Depends(get_db), admin=Depends(require_permission("read"))):
    from .models import SubscriptionFreeze
    now = datetime.utcnow()
    current = (await db.execute(select(SubscriptionFreeze).where(SubscriptionFreeze.ended_at.is_(None)).order_by(SubscriptionFreeze.until).limit(100))).scalars().all()
    month = await db.scalar(select(func.count()).select_from(SubscriptionFreeze).where(SubscriptionFreeze.started_at >= now - timedelta(days=30)))
    return {"config": await load(db), "frozen_now": len(current), "started_30d": int(month or 0),
            "items": [{"subscription_id": r.subscription_id, "user_id": r.user_id, "since": r.started_at.isoformat(),
                       "until": r.until.isoformat(), "days": r.days} for r in current]}


@router.put("/api/admin/freeze")
async def admin_freeze_config(payload: FreezeConfigIn, db: AsyncSession = Depends(get_db), admin=Depends(require_permission("manage_plans"))):
    from .main import audit
    from .node_health import _save
    if payload.min_days > payload.max_days:
        raise HTTPException(400, "Минимальный срок больше максимального")
    await _save(db, CONFIG_KEY, payload.model_dump())
    await audit(db, "freeze.config", admin.email, None, payload.model_dump())
    await db.commit()
    return await load(db)


@router.post("/api/admin/freeze/{subscription_id}/thaw")
async def admin_thaw(subscription_id: int, db: AsyncSession = Depends(get_db), admin=Depends(require_permission("users.write"))):
    from .main import audit
    from .models import Subscription
    sub = await db.get(Subscription, subscription_id, populate_existing=True, with_for_update=True)
    if not await thaw(db, sub, actor=f"admin:{admin.email}"):
        raise HTTPException(404, "Подписка не заморожена")
    await audit(db, "freeze.thaw", admin.email, str(subscription_id))
    await db.commit()
    return {"ok": True}
