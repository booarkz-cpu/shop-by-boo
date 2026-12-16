"""v28.47: the public status page with outage news, and prices / gateways by the customer's country."""
import asyncio
from datetime import datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import select
from starlette.requests import Request

from app import main as shop
from app import regional_pricing as rp
from app import status_page as sp
from app.models import FinancialLedger, Notification, Payment, PromoCode, SecurityIncidentEvent, StatusSubscriber, User
from test_subscription_commerce import database  # noqa: F401

NODES_UP = [{"name": "de-1", "country": "DE", "status": "online"}, {"name": "de-2", "country": "DE", "status": "online"},
            {"name": "nl-1", "country": "NL", "status": "online"}, {"name": "old", "country": "FI", "status": "disabled"}]


def test_regions_hide_names_and_disabled_servers():
    nodes = [*NODES_UP[:1], {"name": "de-2", "country": "DE", "status": "offline"}, NODES_UP[2], NODES_UP[3]]
    regions = sp.regions_from(nodes)
    assert regions == [{"country": "DE", "total": 2, "online": 1, "status": "degraded", "label": "частично"},
                       {"country": "NL", "total": 1, "online": 1, "status": "operational", "label": "работает"}]
    assert all("name" not in r and "address" not in r for r in regions)


@pytest.mark.asyncio
async def test_a_region_down_opens_an_incident_tells_subscribers_and_closes(database, monkeypatch):  # noqa: F811
    db = database
    user = await db.get(User, 1)
    user.telegram_id = 5550001
    db.add(StatusSubscriber(user_id=1))
    await db.commit()
    sent = []

    async def sender(chat, text):
        sent.append((chat, text))
    down = [{"name": "nl-1", "country": "NL", "status": "offline"}, *NODES_UP[:2]]
    now = datetime(2026, 10, 29, 12, 0)
    assert (await sp.watch(db, down, now, sender))["opened"] == [], "not before outage_minutes"
    out = await sp.watch(db, down, now + timedelta(minutes=6), sender)
    inc = await db.get(SecurityIncidentEvent, out["opened"][0])
    assert inc.category == "service" and inc.status == "open" and "NL" in inc.title
    assert sent and sent[0][0] == 5550001 and "NL" in sent[0][1]
    notes = (await db.execute(select(Notification).where(Notification.kind == "status"))).scalars().all()
    assert len(notes) == 1 and notes[0].user_id == 1
    page = await sp.build(db, down, now + timedelta(minutes=7))
    assert page["overall"] == "degraded" and page["incidents"][0]["status"] == "open"
    assert (await sp.watch(db, down, now + timedelta(minutes=9), sender))["opened"] == [], "one incident per outage"
    closed = await sp.watch(db, NODES_UP, now + timedelta(minutes=20), sender)
    await db.refresh(inc)
    assert closed["closed"] == [inc.id] and inc.status == "resolved" and "Восстановлено" in sent[-1][1]


@pytest.mark.asyncio
async def test_page_html_and_subscription_endpoints(database, monkeypatch):  # noqa: F811
    db = database

    async def snapshot(**kw):
        return {"nodes": NODES_UP}
    monkeypatch.setattr("app.node_health.node_snapshot", snapshot)
    data = await sp.public_status_page(db=db)
    assert data["overall"] in {"operational", "degraded"} and {r["country"] for r in data["regions"]} == {"DE", "NL"}
    page = await sp.status_html(db=db)
    assert b"<!DOCTYPE html>" in page.body and b"/api/public/status-page" in page.body and b'src="http' not in page.body, "no outside assets"
    req = Request({"type": "http", "method": "POST", "path": "/api/me/status/subscription", "headers": [], "query_string": b"", "client": ("10.0.0.1", 1)})
    assert (await sp.subscribe(req, db))["subscribed"] is True and (await sp.subscribe(req, db))["subscribed"] is True
    assert (await sp.my_subscription(req, db))["subscribed"] is True
    assert (await sp.unsubscribe(req, db))["subscribed"] is False


@pytest.mark.asyncio
async def test_repeated_outage_subscription_callbacks_and_cabinet_requests(database, monkeypatch):  # noqa: F811
    from app import bot
    from sqlalchemy.ext.asyncio import AsyncSession

    user = await database.get(User, 1)
    user.telegram_id = 5550001
    await database.commit()
    engine = database.bind
    monkeypatch.setattr(bot, "engine", engine)
    query = SimpleNamespace(id="same-callback", data="status:on", from_user=SimpleNamespace(id=5550001, language_code="en"), answer=AsyncMock())
    req = Request({"type": "http", "headers": []})

    async with AsyncSession(engine) as cabinet:
        results = await asyncio.gather(bot.status_toggle(query), bot.status_toggle(query), sp.subscribe(req, cabinet),
                                       return_exceptions=True)
    assert results == [None, None, {"subscribed": True}]
    assert query.answer.await_count == 2
    subscribed_users = select(StatusSubscriber.user_id)
    assert (await database.scalars(subscribed_users)).all() == [1]

    query.id, query.data = "disable", "status:off"
    await bot.status_toggle(query)
    await bot.status_toggle(query)
    assert query.answer.await_count == 4
    assert (await database.scalars(subscribed_users)).all() == []


@pytest.mark.asyncio
@pytest.mark.parametrize("first", ["on", "off"])
async def test_old_status_callback_cannot_undo_a_cabinet_change(database, monkeypatch, first):
    from app import bot

    user = await database.get(User, 1)
    user.telegram_id = 5550001
    await database.commit()
    monkeypatch.setattr(bot, "engine", database.bind)
    req = Request({"type": "http", "headers": []})
    if first == "off":
        await sp.subscribe(req, database)

    query = SimpleNamespace(id="old", data="status:" + first, answer=AsyncMock(),
                            from_user=SimpleNamespace(id=user.telegram_id, language_code="en"))
    await bot.status_toggle(query)
    assert (await sp.my_subscription(req, database))["subscribed"] is (first == "on")
    change = sp.unsubscribe if first == "on" else sp.subscribe
    await change(req, database)

    # Deliver the same callback directly in a new DB session, bypassing the in-memory polling window.
    await bot.status_toggle(query)
    assert (await sp.my_subscription(req, database))["subscribed"] is (first == "off")
    query.answer.assert_awaited_with()

    query.id = "new"
    await bot.status_toggle(query)
    assert (await sp.my_subscription(req, database))["subscribed"] is (first == "on")
    assert query.answer.await_count == 3


@pytest.mark.asyncio
async def test_status_callback_can_be_retried_after_rollback(database):
    from app.telegram_callbacks import claim_callback

    assert await claim_callback(database, "interrupted")
    await database.rollback()
    assert await sp.set_subscription(database, 1, True, telegram_callback_id="interrupted")
    assert not await sp.set_subscription(database, 1, True, telegram_callback_id="interrupted")
    assert (await database.scalars(select(StatusSubscriber.user_id))).all() == [1]


CFG = {"enabled": True, "regions": [{"name": "Казахстан", "countries": ["KZ"], "percent": -20, "plan_prices": {"2": "150.00"}, "providers": ["cloudpayments"]},
                                    {"name": "Европа", "countries": ["DE", "NL"], "percent": 50, "plan_prices": {}, "providers": []}]}


def test_region_prices_and_gateway_order():
    kz = rp.region_for(CFG, "kz")
    assert rp.price_for(kz, 1, Decimal("100")) == Decimal("80.00") and rp.price_for(kz, 2, Decimal("200")) == Decimal("150.00")
    assert rp.price_for(rp.region_for(CFG, "DE"), 1, Decimal("99.99")) == Decimal("149.99")
    assert rp.region_for(CFG, "RU") is None and rp.price_for(None, 1, Decimal("100")) == Decimal("100")
    assert rp.region_for({**CFG, "enabled": False}, "KZ") is None
    assert rp.order_providers(kz, ["yookassa", "platega", "cloudpayments"]) == ["cloudpayments", "yookassa", "platega"]
    with pytest.raises(ValueError):
        rp.RegionIn(name="x", countries=["Kazakhstan"])


@pytest.mark.asyncio
async def test_country_uses_resolved_client_address_except_for_own_servers(database, monkeypatch):  # noqa: F811
    db = database
    geo = AsyncMock(return_value=("1", "Holder", "DE"))
    monkeypatch.setattr("app.vpn_sessions._geo", geo)
    monkeypatch.setattr(shop.settings, "trusted_proxy_cidrs", "10.0.0.0/24")

    async def own():
        return {"198.51.100.7"}
    monkeypatch.setattr(rp, "_own_addresses", own)
    proxy = Request({"type": "http", "headers": [(b"x-forwarded-for", b"203.0.113.9")], "client": ("10.0.0.2", 1)})
    assert await rp.country_of(proxy, db) == "DE"
    geo.assert_awaited_once_with(db, "203.0.113.9", [1])
    via_vpn = Request({"type": "http", "headers": [], "client": ("198.51.100.7", 1)})
    assert await rp.country_of(via_vpn, db) is None, "a customer on our own server gets the base price"
    assert geo.await_count == 1
    geo.return_value = ("", "", "")
    assert await rp.country_of(proxy, db) is None


@pytest.mark.asyncio
async def test_plans_list_shows_the_regional_price(database, monkeypatch):  # noqa: F811
    db = database
    from app.node_health import _save
    await _save(db, rp.CONFIG_KEY, CFG)
    await db.commit()
    monkeypatch.setattr(rp, "country_of", AsyncMock(side_effect=lambda request, db: "KZ" if request is not None else None))
    regional = Request({"type": "http", "headers": [], "client": ("203.0.113.9", 1)})
    plans = {p["id"]: p for p in await shop.plans(db, regional)}
    assert plans[1]["price"] == 80.0 and plans[2]["price"] == 150.0
    base = {p["id"]: p for p in await shop.plans(db)}
    assert base[1]["price"] == 100.0

@pytest.mark.asyncio
async def test_promo_preview_matches_catalog_price_and_minimum_for_request_country(database, monkeypatch):
    from app.node_health import _save

    db = database
    await _save(db, rp.CONFIG_KEY, CFG)
    db.add_all([
        PromoCode(code="ZONE10", kind="percent", value=Decimal("10"), enabled=True),
        PromoCode(code="MIN90", kind="percent", value=Decimal("10"), min_amount=Decimal("90"), enabled=True),
    ])
    await db.commit()
    countries = {"203.0.113.9": "KZ", "203.0.113.10": "RU"}
    monkeypatch.setattr(rp, "country_of", AsyncMock(side_effect=lambda request, db: countries[request.client.host]))
    regional = Request({"type": "http", "headers": [], "client": ("203.0.113.9", 1)})
    base = Request({"type": "http", "headers": [], "client": ("203.0.113.10", 1)})
    regional_plans = {plan["id"]: plan["price"] for plan in await shop.plans(db, regional)}
    assert regional_plans[1] == 80.0
    quote = await shop.validate_promo("zone10", 1, regional, db)
    assert quote == {"code": "ZONE10", "discount": 8.0, "final_price": 72.0}
    assert (await shop.validate_promo("zone10", 1, base, db))["final_price"] == 90.0
    with pytest.raises(shop.HTTPException, match="Сумма заказа ниже минимальной"):
        await shop.validate_promo("min90", 1, regional, db)
    assert (await shop.validate_promo("min90", 1, base, db))["final_price"] == 90.0

@pytest.mark.asyncio
async def test_wallet_uses_catalog_region_and_keeps_original_debit_on_retry(database, monkeypatch):
    from app.customer_api import wallet_spend
    from app.node_health import _save

    db = database
    await _save(db, rp.CONFIG_KEY, CFG)
    promo = PromoCode(code="WALLET10", kind="percent", value=Decimal("10"), enabled=True, usage_limit=1)
    db.add(promo)
    await db.commit()
    fulfill = AsyncMock()
    monkeypatch.setattr(rp, "country_of", AsyncMock(return_value="KZ"))
    monkeypatch.setattr(shop, "fulfill", fulfill)
    request = Request({
        "type": "http", "method": "POST", "path": "/api/me/wallet/spend",
        "headers": [(b"idempotency-key", b"wallet-region-single")], "query_string": b"", "client": ("203.0.113.9", 1),
    })
    plan = next(item for item in await shop.plans(db, request) if item["id"] == 1)
    assert plan["price"] == 80.0
    quote = await shop.validate_promo(promo.code, 1, request, db)
    payload = {"plan_id": 1, "promo_code": promo.code}
    first = await wallet_spend(payload, request, db)
    payment = await db.get(Payment, first["payment_id"])
    assert (payment.original_amount, payment.discount_amount, payment.amount) == (
        Decimal("80.00"), Decimal("8.00"), Decimal(str(quote["final_price"])),
    )
    assert payment.amount == Decimal("72.00")
    assert (await db.get(User, 1)).wallet_balance == Decimal("928.00")

    await _save(db, rp.CONFIG_KEY, {**CFG, "enabled": False})
    promo.enabled = False
    await db.commit()
    retry = await wallet_spend(payload, request, db)
    assert retry["payment_id"] == first["payment_id"]
    assert (await db.get(User, 1)).wallet_balance == Decimal("928.00")
    assert (await db.scalars(select(Payment.id))).all() == [payment.id]
    ledger = (await db.scalars(select(FinancialLedger).where(FinancialLedger.payment_id == payment.id))).all()
    assert [(row.kind, row.direction, row.amount) for row in ledger] == [
        ("wallet_spend", "debit", Decimal("72.00")),
    ]
    fulfill.assert_awaited_once()

@pytest.mark.asyncio
async def test_parallel_wallet_retries_create_one_regional_debit(database, monkeypatch):
    from app.customer_api import wallet_spend
    from app.node_health import _save
    from sqlalchemy.ext.asyncio import AsyncSession

    db = database
    if db.bind.dialect.name != "postgresql":
        pytest.skip("Requires PostgreSQL row locking")
    await _save(db, rp.CONFIG_KEY, CFG)
    await db.commit()
    pricing = asyncio.Barrier(2)

    async def resolve_country(request, session):
        await pricing.wait()
        return "KZ"

    fulfill = AsyncMock()
    monkeypatch.setattr(rp, "country_of", resolve_country)
    monkeypatch.setattr(shop, "fulfill", fulfill)

    async def buy():
        request = Request({
            "type": "http", "method": "POST", "path": "/api/me/wallet/spend",
            "headers": [(b"idempotency-key", b"wallet-region-parallel")], "client": ("203.0.113.9", 1),
        })
        async with AsyncSession(db.bind, expire_on_commit=False) as session:
            return await wallet_spend({"plan_id": 1}, request, session)

    first, second = await asyncio.wait_for(asyncio.gather(buy(), buy()), timeout=20)
    assert first["payment_id"] == second["payment_id"]
    assert (await db.get(User, 1, populate_existing=True)).wallet_balance == Decimal("920.00")
    assert (await db.scalars(select(Payment.id))).all() == [first["payment_id"]]
    ledger = (await db.scalars(select(FinancialLedger))).all()
    assert [(row.payment_id, row.amount) for row in ledger] == [(first["payment_id"], Decimal("80.00"))]
    fulfill.assert_awaited_once()
