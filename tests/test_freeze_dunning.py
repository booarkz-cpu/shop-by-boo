"""v28.50: a customer freezes a paid subscription (paid days kept, panel off), thaws it early or on time; a purchase
thaws it first. Dunning: the retry schedule, grace, customer messages and the wallet fallback after a declined renewal."""
from datetime import datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app import dunning
from app import subscription_freeze as fz
from app.models import AutoRenewMethod, Notification, Payment, Subscription, SubscriptionFreeze, User
from test_subscription_commerce import database  # noqa: F401

ADMIN = SimpleNamespace(email="owner@example.com")


class Panel:
    def __init__(self):
        self.calls = []

    async def patch_user(self, uuid, body):
        self.calls.append(("patch", uuid, body))

    async def disable_user(self, uuid):
        self.calls.append(("disable", uuid))

    async def enable_user(self, uuid):
        self.calls.append(("enable", uuid))


@pytest.fixture
def panel(monkeypatch):
    p = Panel()
    monkeypatch.setattr(fz, "_panel", lambda: p)
    return p


async def _enable(db, **extra):
    await fz.admin_freeze_config(fz.FreezeConfigIn(enabled=True, **extra), db, ADMIN)


async def _paid(db, sub_id=1):
    db.add(Payment(user_id=1, subscription_id=sub_id, plan_id=1, provider="yookassa", order_id=f"paid-{sub_id}", amount=Decimal("100"),
                   original_amount=Decimal("100"), discount_amount=Decimal("0"), currency="RUB", status="paid", fulfillment_status="completed",
                   idempotency_key=f"paid-{sub_id}", purpose="subscription", bonus_days=0))
    await db.commit()


@pytest.mark.asyncio
async def test_freeze_rules_then_freeze_and_early_thaw(database, panel):  # noqa: F811
    db = database
    user, sub = await db.get(User, 1), await db.get(Subscription, 1)
    assert "недоступна" in await fz.check(db, user, sub, 7)
    await _enable(db)
    assert "оплаченную" in await fz.check(db, user, sub, 7)
    await _paid(db)
    assert "от 3 до 30" in await fz.check(db, user, sub, 2)
    before = sub.expires_at
    result = await fz.freeze(db, user, sub, 7, panel)
    assert sub.lifecycle_status == "frozen" and sub.expires_at == before + timedelta(days=7)
    assert panel.calls[0][0] == "patch" and panel.calls[1] == ("disable", "remote-1")
    assert result["until"]
    assert "уже заморожена" in await fz.check(db, user, sub, 7)
    # Two days later the customer comes back early: five unused frozen days are taken back.
    row = await db.scalar(select(SubscriptionFreeze))
    row.started_at -= timedelta(days=2)
    row.until -= timedelta(days=2)
    await db.commit()
    assert await fz.thaw(db, sub, panel, commit=True)
    assert sub.lifecycle_status == "active"
    assert abs((sub.expires_at - (before + timedelta(days=2))).total_seconds()) < 5
    assert panel.calls[-1] == ("enable", "remote-1") and row.ended_at is not None
    used = await fz.usage(db, 1)
    assert used == {"times": 1, "days": 2}


@pytest.mark.asyncio
@pytest.mark.parametrize("action", ["7", "thaw"])
async def test_replayed_freeze_button_preserves_later_cabinet_choice(database, panel, monkeypatch, action):  # noqa: F811
    from unittest.mock import AsyncMock

    from app import bot
    from app.models import UserActivity

    user = await database.get(User, 1)
    user.telegram_id = 5550001
    await _enable(database, year_times=4)
    await _paid(database)
    monkeypatch.setattr(bot, "engine", database.bind)
    if action == "thaw":
        await fz.freeze_mine(fz.FreezeIn(days=7), SimpleNamespace(), database)

    query = SimpleNamespace(id="first", data="freeze:" + action, answer=AsyncMock(),
                            message=SimpleNamespace(answer=AsyncMock()), from_user=SimpleNamespace(id=user.telegram_id))
    await bot.freeze_action(query)
    query.message.answer.assert_awaited_once()
    expected = "subscription.thawed" if action == "thaw" else "subscription.frozen"
    events = select(UserActivity.action).filter_by(surface="bot")
    assert (await database.scalars(events)).all() == [expected]

    # Another real click while already in the requested state is also final.
    query.id = "already-in-state"
    await bot.freeze_action(query)
    assert query.answer.await_args.args
    if action == "thaw":
        await fz.freeze_mine(fz.FreezeIn(days=5), SimpleNamespace(), database)
    else:
        await fz.thaw_mine(fz.ThawIn(), SimpleNamespace(), database)

    sub = await database.get(Subscription, 1)
    before = sub.lifecycle_status, sub.expires_at, await fz.usage(database, 1)
    calls = panel.calls.copy()
    await database.commit()
    for query.id in ("first", "already-in-state"):
        await bot.freeze_action(query)
        query.answer.assert_awaited_with()
    await database.refresh(sub)
    assert (sub.lifecycle_status, sub.expires_at, await fz.usage(database, 1)) == before
    assert panel.calls == calls
    query.message.answer.assert_awaited_once()
    assert query.answer.await_count == 4
    assert (await database.scalars(events)).all() == [expected]

    await database.commit()
    query.id = "another-click"
    await bot.freeze_action(query)
    await database.refresh(sub)
    assert sub.lifecycle_status == ("active" if action == "thaw" else "frozen")
    assert query.message.answer.await_count == 2
    assert (await database.scalars(events)).all() == [expected, expected]


@pytest.mark.asyncio
async def test_bad_freeze_button_does_not_change_the_subscription(database, panel, monkeypatch):  # noqa: F811
    from unittest.mock import AsyncMock

    from app import bot

    user = await database.get(User, 1)
    user.telegram_id = 5550001
    await _enable(database)
    await _paid(database)
    monkeypatch.setattr(bot, "engine", database.bind)
    query = SimpleNamespace(id="malformed", data="freeze:invalid", answer=AsyncMock(), from_user=SimpleNamespace(id=user.telegram_id))
    await bot.freeze_action(query)
    assert query.answer.await_args.kwargs["show_alert"]
    assert not panel.calls


@pytest.mark.asyncio
@pytest.mark.parametrize("missing", ["payment", "primary"])
async def test_rejected_pause_does_not_run_on_redelivery(database, panel, monkeypatch, missing):  # noqa: F811
    from unittest.mock import AsyncMock

    from app import bot

    user = await database.get(User, 1)
    user.telegram_id = 5550001
    sub = await database.get(Subscription, 1)
    sub.is_primary = missing != "primary"
    await _enable(database, paid_only=missing == "payment")
    monkeypatch.setattr(bot, "engine", database.bind)
    query = SimpleNamespace(id="rejected", data="freeze:7", answer=AsyncMock(),
                            message=SimpleNamespace(answer=AsyncMock()), from_user=SimpleNamespace(id=user.telegram_id))
    await bot.freeze_action(query)
    assert query.answer.await_args.args
    if missing == "payment":
        await _paid(database)
    else:
        sub.is_primary = True
        await database.commit()
    await bot.freeze_action(query)
    assert not panel.calls
    query.answer.assert_awaited_with()
    query.message.answer.assert_not_awaited()
    query.id = "new-after-rejection"
    await bot.freeze_action(query)
    assert panel.calls[-1] == ("disable", "remote-1")
    query.message.answer.assert_awaited_once()


@pytest.mark.asyncio
async def test_pause_redelivery_after_temporary_panel_error(database, panel, monkeypatch):  # noqa: F811
    from unittest.mock import AsyncMock

    from app import bot

    user = await database.get(User, 1)
    user.telegram_id = 5550001
    await _enable(database, paid_only=False, year_times=1)
    monkeypatch.setattr(bot, "engine", database.bind)
    patch = AsyncMock(side_effect=[HTTPException(503, "unavailable"), None])
    monkeypatch.setattr(panel, "patch_user", patch)
    query = SimpleNamespace(id="retry", data="freeze:7", answer=AsyncMock(),
                            message=SimpleNamespace(answer=AsyncMock()), from_user=SimpleNamespace(id=user.telegram_id))
    await bot.freeze_action(query)
    query.message.answer.assert_not_awaited()
    assert not panel.calls
    await bot.freeze_action(query)
    await bot.freeze_action(query)
    assert patch.await_count == 2
    assert panel.calls == [("disable", "remote-1")]
    assert await fz.usage(database, 1) == {"times": 1, "days": 7}
    query.message.answer.assert_awaited_once()


@pytest.mark.asyncio
async def test_zero_minimum_remaining_days_still_requires_unexpired_access(database, panel):  # noqa: F811
    await _enable(database, min_left_days=0, paid_only=False)
    sub = await database.get(Subscription, 1)
    now = datetime.utcnow()
    sub.expires_at = now
    await database.commit()
    assert await fz.check(database, await database.get(User, 1), sub, 7, now=now)
    with pytest.raises(fz.FreezeRejected) as rejected:
        await fz.freeze_mine(fz.FreezeIn(days=7), SimpleNamespace(), database)
    assert rejected.value.key == "freeze_inactive"
    assert not panel.calls


@pytest.mark.asyncio
@pytest.mark.parametrize("quota", [{"year_times": 1}, {"year_days": 10}])
async def test_bot_and_cabinet_share_pause_budget_across_subscriptions(database, panel, monkeypatch, quota):  # noqa: F811
    import asyncio
    from unittest.mock import AsyncMock

    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import AsyncSession

    from app import bot

    if database.bind.dialect.name != "postgresql":
        pytest.skip("Concurrent account locks require PostgreSQL")
    user = await database.get(User, 1)
    user.telegram_id = 5550001
    database.add(Subscription(id=2, user_id=1, plan_id=1, is_primary=False,
                              expires_at=datetime.utcnow() + timedelta(days=14), remnawave_uuid="remote-2"))
    await _enable(database, paid_only=False, **quota)
    monkeypatch.setattr(bot, "engine", database.bind)
    query = SimpleNamespace(id="pause-primary", data="freeze:7", answer=AsyncMock(),
                            message=SimpleNamespace(answer=AsyncMock()), from_user=SimpleNamespace(id=user.telegram_id))
    entered, finish = asyncio.Event(), asyncio.Event()
    disable = panel.disable_user

    async def hold_first(uuid):
        await disable(uuid)
        if uuid == "remote-1":
            entered.set()
            await finish.wait()

    monkeypatch.setattr(panel, "disable_user", hold_first)
    async with AsyncSession(database.bind, expire_on_commit=False) as cabinet:
        pid = await cabinet.scalar(text("select pg_backend_pid()"))
        first = asyncio.create_task(bot.freeze_action(query))
        try:
            async with asyncio.timeout(5):
                await entered.wait()
                second = asyncio.create_task(fz.freeze_mine(fz.FreezeIn(subscription_id=2, days=7), SimpleNamespace(), cabinet))
                # Release Telegram once the cabinet is blocked or has incorrectly finished.
                while not second.done() and not await database.scalar(text("select pg_blocking_pids(:pid)"), {"pid": pid}):
                    await asyncio.sleep(0.01)
        finally:
            finish.set()
            await first
        with pytest.raises(fz.FreezeRejected) as rejected:
            await second
        assert rejected.value.key == ("freeze_times" if "year_times" in quota else "freeze_days_left")
    assert await fz.usage(database, 1) == {"times": 1, "days": 7}
    assert [call[1] for call in panel.calls] == ["remote-1", "remote-1"]
    assert (await database.get(Subscription, 2)).lifecycle_status == "active"


@pytest.mark.asyncio
async def test_yearly_limits_and_planned_thaw(database, panel):  # noqa: F811
    db = database
    await _enable(db, year_times=1)
    await _paid(db)
    user, sub = await db.get(User, 1), await db.get(Subscription, 1)
    await fz.freeze(db, user, sub, 5, panel)
    row = await db.scalar(select(SubscriptionFreeze))
    row.until = datetime.utcnow() - timedelta(minutes=1)
    await db.commit()
    sent = []

    async def notify(chat, text):
        sent.append(text)
    user.telegram_id = 555
    await db.commit()
    assert await fz.thaw_due(db, panel, notify) == [1]
    assert sub.lifecycle_status == "active" and sent and "снова работает" in sent[0]
    assert "не больше 1 раз" in await fz.check(db, user, sub, 5)
    status = await fz.my_freeze(SimpleNamespace(), None, db)
    assert status["enabled"] and status["times_left"] == 0 and status["frozen"] is None


def _pause(sub, now, *, due=True):
    return SubscriptionFreeze(subscription_id=sub.id, user_id=sub.user_id, days=3, expires_before=sub.expires_at,
                              started_at=now - timedelta(days=4 if due else 1),
                              until=now + timedelta(days=-1 if due else 2))


@pytest.mark.asyncio
async def test_planned_thaw_retries_only_the_failed_subscription(database, panel, monkeypatch):  # noqa: F811
    from unittest.mock import AsyncMock

    from app.models import UserActivity

    now = datetime.utcnow()
    for uid in (1, 2):
        user = await database.get(User, uid)
        user.telegram_id = 100 + uid
        sub = await database.get(Subscription, uid)
        if sub is None:
            sub = Subscription(id=uid, user_id=uid, plan_id=1, remnawave_uuid=f"remote-{uid}", expires_at=now + timedelta(days=7))
            database.add(sub)
        sub.lifecycle_status = "frozen"
        database.add(_pause(sub, now))
    await database.commit()

    notify = AsyncMock()
    enable = panel.enable_user
    failed = []

    async def fail_once(remote):
        if not failed:
            failed.append(remote)
            raise TimeoutError("panel timeout")
        await enable(remote)

    monkeypatch.setattr(panel, "enable_user", fail_once)
    first = await fz.thaw_due(database, panel, notify)
    assert len(first) == 1
    pending = 3 - first[0]
    assert failed == [f"remote-{pending}"]
    assert (await database.get(Subscription, pending)).lifecycle_status == "frozen"
    assert (await database.get(Subscription, first[0])).lifecycle_status == "active"
    assert notify.await_count == 1 and notify.await_args.args[0] == 100 + first[0]
    assert await fz.thaw_due(database, panel, notify) == [pending]
    assert await fz.thaw_due(database, panel, notify) == []
    assert [call.args[0] for call in notify.await_args_list] == [100 + first[0], 100 + pending]
    assert sorted(await database.scalars(select(UserActivity.user_id).filter_by(action="subscription.thawed"))) == [1, 2]


@pytest.mark.asyncio
async def test_planned_thaw_never_ends_a_newer_pause(database, panel):  # noqa: F811
    from unittest.mock import AsyncMock

    sub = await database.get(Subscription, 1)
    sub.lifecycle_status = "frozen"
    before = sub.expires_at
    now = datetime.utcnow()
    old = _pause(sub, now)
    current = _pause(sub, now, due=False)
    database.add_all([old, current])
    await database.commit()
    notify = AsyncMock()
    assert await fz.thaw_due(database, panel, notify) == []
    await database.refresh(sub)
    assert sub.lifecycle_status == "frozen" and sub.expires_at == before
    assert old.ended_at is not None and current.ended_at is None
    assert not panel.calls
    notify.assert_not_awaited()


@pytest.mark.asyncio
async def test_planned_thaw_skips_subscription_locked_by_cabinet(database, panel):  # noqa: F811
    import asyncio
    from unittest.mock import AsyncMock

    from sqlalchemy.ext.asyncio import AsyncSession

    if database.bind.dialect.name != "postgresql":
        pytest.skip("Concurrent subscription locks require PostgreSQL")
    sub = await database.get(Subscription, 1)
    sub.lifecycle_status = "frozen"
    database.add(_pause(sub, datetime.utcnow()))
    await database.commit()
    await database.get(Subscription, 1, with_for_update=True)
    async with AsyncSession(database.bind, expire_on_commit=False) as worker:
        notify = AsyncMock()
        assert await asyncio.wait_for(fz.thaw_due(worker, panel, notify), timeout=5) == []
        assert not panel.calls
        await database.commit()
        assert await fz.thaw_due(worker, panel, notify) == [1]
        assert panel.calls[-1] == ("enable", "remote-1")


@pytest.mark.asyncio
async def test_planned_thaw_closes_orphans_and_ignores_already_resumed_subscription(database, panel):  # noqa: F811
    from unittest.mock import AsyncMock

    sub = await database.get(Subscription, 1)
    now = datetime.utcnow()
    closed = _pause(sub, now)
    orphan = _pause(sub, now)
    orphan.subscription_id = 9999
    database.add_all([closed, orphan])
    await database.commit()
    notify = AsyncMock()
    assert await fz.thaw_due(database, panel, notify) == []
    assert closed.ended_at is not None and orphan.ended_at is not None
    assert not panel.calls
    notify.assert_not_awaited()


@pytest.mark.asyncio
async def test_admin_thaw_rechecks_cached_state_after_customer_resumes(database, panel):  # noqa: F811
    from sqlalchemy.ext.asyncio import AsyncSession

    sub = await database.get(Subscription, 1)
    sub.lifecycle_status = "frozen"
    database.add(_pause(sub, datetime.utcnow(), due=False))
    await database.commit()
    async with AsyncSession(database.bind, expire_on_commit=False) as customer:
        await fz.thaw_mine(fz.ThawIn(), SimpleNamespace(), customer)
    assert sub.lifecycle_status == "frozen"  # cached before the customer resumed
    with pytest.raises(HTTPException) as error:
        await fz.admin_thaw(1, database, ADMIN)
    assert error.value.status_code == 404
    assert panel.calls.count(("enable", "remote-1")) == 1


@pytest.mark.asyncio
@pytest.mark.parametrize(("language", "expected"), [
    ("ru", "Заморозка закончилась"),
    ("en", "Your pause has ended"),
    ("uk", "Заморожування завершено"),
])
async def test_planned_thaw_notice_uses_shop_language_without_a_telegram_update(database, panel, monkeypatch, language, expected):  # noqa: F811
    from unittest.mock import AsyncMock

    from app.config import settings

    monkeypatch.setattr(settings, "default_language", language)
    user = await database.get(User, 1)
    user.telegram_id = 5550001
    sub = await database.get(Subscription, 1)
    sub.lifecycle_status = "frozen"
    database.add(_pause(sub, datetime.utcnow()))
    await database.commit()
    notify = AsyncMock(side_effect=TimeoutError("delivery error"))
    assert await fz.thaw_due(database, panel, notify) == [1]
    chat, text = notify.await_args.args
    assert chat == 5550001 and text.startswith(expected) and f"{sub.expires_at:%d.%m.%Y}" in text
    assert await fz.thaw_due(database, panel, notify) == []
    notify.assert_awaited_once()
    assert panel.calls.count(("enable", "remote-1")) == 1


@pytest.mark.asyncio
async def test_purchase_onto_frozen_subscription_thaws_it_first(database, panel):  # noqa: F811
    from app.subscriptions import reserve_target
    db = database
    await _enable(db)
    await _paid(db)
    user, sub = await db.get(User, 1), await db.get(Subscription, 1)
    before = sub.expires_at
    await fz.freeze(db, user, sub, 10, panel)
    target = await reserve_target(db, user, 1, {"subscription_id": 1})
    assert target.id == 1 and target.lifecycle_status == "active"
    assert abs((target.expires_at - before).total_seconds()) < 5  # the unused frozen days are not kept on top of the purchase
    assert ("enable", "remote-1") in panel.calls


@pytest.mark.asyncio
async def test_admin_thaw_and_config_validation(database, panel):  # noqa: F811
    db = database
    with pytest.raises(HTTPException):
        await fz.admin_freeze_config(fz.FreezeConfigIn(enabled=True, min_days=10, max_days=5), db, ADMIN)
    await _enable(db)
    await _paid(db)
    user, sub = await db.get(User, 1), await db.get(Subscription, 1)
    await fz.freeze(db, user, sub, 4, panel)
    listing = await fz.admin_freeze(db, ADMIN)
    assert listing["frozen_now"] == 1 and listing["items"][0]["subscription_id"] == 1
    assert (await fz.admin_thaw(1, db, ADMIN))["ok"]
    with pytest.raises(HTTPException):
        await fz.admin_thaw(1, db, ADMIN)


def test_dunning_schedule_and_messages():
    off = dict(dunning.DEFAULT)
    assert dunning.next_attempt(1, off) == timedelta(hours=2) and dunning.max_failures(off) == 3 and dunning.grace(off) == timedelta(hours=72)
    on = {**dunning.DEFAULT, "enabled": True, "retry_hours": [24, 72], "max_failures": 4, "grace_hours": 120}
    assert dunning.next_attempt(1, on) == timedelta(hours=24)
    assert dunning.next_attempt(2, on) == timedelta(hours=72)
    assert dunning.next_attempt(3, on) == timedelta(hours=72)  # the last interval repeats
    assert dunning.max_failures(on) == 4 and dunning.grace(on) == timedelta(hours=120)
    assert "попытка 1 из 4" in dunning.notice(1, on, datetime(2026, 11, 2, 10, 0), True)
    assert "выключено" in dunning.notice(4, on, None, True)


@pytest.mark.asyncio
async def test_dunning_notice_and_wallet_fallback(database):  # noqa: F811
    db = database
    await dunning.put_dunning(dunning.DunningIn(enabled=True), db, ADMIN)
    user, sub = await db.get(User, 1), await db.get(Subscription, 1)
    user.telegram_id = 777
    method = AutoRenewMethod(user_id=1, provider="yookassa", external_token_encrypted="x", enabled=True, status="past_due", failure_count=1,
                             next_attempt_at=datetime.utcnow() + timedelta(days=1))
    db.add(method)
    sub.auto_renew_enabled = True
    sub.lifecycle_status = "grace"
    sub.last_renewal_failure_at = datetime.utcnow()
    await db.commit()
    sent = []

    async def send(chat, text):
        sent.append((chat, text))
    await dunning.on_failure(db, user, sub, method, await dunning.load(db), send)
    await dunning.on_failure(db, user, sub, method, await dunning.load(db), send)
    notes = (await db.execute(select(Notification).where(Notification.kind == "renewal_failed"))).scalars().all()
    assert len(notes) == 1 and sent[0][0] == 777 and "попытка 1 из 3" in sent[0][1]
    spent = []

    async def spend(session, customer, payload, idem):
        spent.append((customer.id, payload, idem))
        return {"ok": True, "payment_id": 99}
    assert await dunning.wallet_pass(db, spend) == [1]
    assert spent[0][1] == {"plan_id": 1, "subscription_id": 1} and spent[0][2].startswith("dunning-wallet-1-")
    method = await db.scalar(select(AutoRenewMethod))
    assert method.failure_count == 0 and method.status == "active"
    assert (await db.get(Subscription, 1)).last_renewal_failure_at is None
    overview = await dunning.get_dunning(db, ADMIN)
    assert overview["config"]["enabled"] and overview["past_due"] == 0
