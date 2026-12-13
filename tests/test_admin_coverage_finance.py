"""Stage 18 (docs/ru/new/ADMIN_VERIFICATION.md): changing admin routes of «Финансы», «Рефералы», «Устройства»."""
from datetime import datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app import fiscal, pnl, referral_contests, recovery_api, wg_pool
from app import main as shop
from app.models import FiscalReceipt, InfraCost, PayoutTransaction, ReferralContest, WgConfig, WithdrawalRequest
from test_subscription_commerce import database  # noqa: F401

ADMIN = SimpleNamespace(email="owner@corgi.test", role="admin")


@pytest.mark.asyncio
async def test_infra_cost_is_deleted_once(database):
    made = await pnl.add_cost(pnl.CostIn(month="2026-10", category="servers", vendor="Hetzner", amount=Decimal("12.50")), database, ADMIN)
    assert await pnl.delete_cost(made["id"], database, ADMIN) == {"ok": True}
    assert (await database.execute(select(InfraCost))).scalars().first() is None
    with pytest.raises(HTTPException) as err:
        await pnl.delete_cost(made["id"], database, ADMIN)
    assert err.value.status_code == 404


@pytest.mark.asyncio
async def test_fiscal_check_and_retry(database, monkeypatch):
    out = await fiscal.admin_fiscal_test(database, ADMIN)  # receipts are off: an answer, never an exception
    assert out.get("ok") is False and out.get("message")
    with pytest.raises(HTTPException) as err:
        await fiscal.admin_fiscal_retry(404404, database, ADMIN)
    assert err.value.status_code == 404
    done = FiscalReceipt(payment_id=1, kind="income", provider="npd", status="done", amount=Decimal("100"))
    failed = FiscalReceipt(payment_id=2, kind="income", provider="npd", status="failed", amount=Decimal("100"), attempts=5)
    database.add_all([done, failed])
    await database.commit()
    with pytest.raises(HTTPException) as err:
        await fiscal.admin_fiscal_retry(done.id, database, ADMIN)
    assert err.value.status_code == 409, "a formed receipt is never sent twice"
    sent = []

    async def send(db, receipt, config):
        sent.append(receipt.attempts)
        receipt.status = "sent"
    monkeypatch.setattr(fiscal, "send_receipt", send)
    out = await fiscal.admin_fiscal_retry(failed.id, database, ADMIN)
    assert sent == [0] and out["status"] == "sent", "the retry starts the attempts over"


@pytest.mark.asyncio
async def test_referral_contest_is_cancelled(database):
    now = datetime.utcnow()
    made = await referral_contests.create_contest(referral_contests.ContestIn(
        title="Осенний конкурс", starts_at=now, ends_at=now + timedelta(days=7), prizes=[referral_contests.PrizeIn(place=1, days=30)]), database, ADMIN)
    assert await referral_contests.cancel_contest(made["id"], database, ADMIN) == {"ok": True}
    assert (await database.get(ReferralContest, made["id"])).status == "cancelled"
    with pytest.raises(HTTPException) as err:  # only an active contest is cancelled
        await referral_contests.cancel_contest(made["id"], database, ADMIN)
    assert err.value.status_code == 404


@pytest.mark.asyncio
async def test_withdrawal_is_marked_paid_only_after_approval(database):
    if database.bind.dialect.name != "postgresql":
        pytest.skip("SELECT … FOR UPDATE: PostgreSQL only")
    x = WithdrawalRequest(user_id=1, amount=Decimal("500"), destination="card *4417")
    database.add(x)
    await database.commit()
    with pytest.raises(HTTPException) as err:
        await recovery_api.paid_withdrawal(x.id, database, ADMIN)
    assert err.value.status_code == 404, "no payout before approval"
    await recovery_api.approve_withdrawal(x.id, database, ADMIN)
    assert await recovery_api.paid_withdrawal(x.id, database, ADMIN) == {"ok": True, "status": "paid"}
    payout = (await database.execute(select(PayoutTransaction).where(PayoutTransaction.withdrawal_id == x.id))).scalar_one()
    assert payout.status == "paid" and payout.paid_at
    with pytest.raises(HTTPException) as err:
        await recovery_api.paid_withdrawal(x.id, database, ADMIN)
    assert err.value.status_code == 409


@pytest.mark.asyncio
async def test_free_wireguard_configs_are_dropped_given_ones_stay(database):
    database.add_all([WgConfig(kind="wg", name="free", config="x"), WgConfig(kind="awg", name="given", config="y", subscription_id=1)])
    await database.commit()
    assert await wg_pool.drop_free(database, ADMIN) == {"deleted": 1}
    left = (await database.execute(select(WgConfig))).scalars().all()
    assert [w.name for w in left] == ["given"]
    assert shop  # the app is imported, so every router is registered


@pytest.mark.asyncio
async def test_external_costs_are_separate_from_variable_provider_fees(database):
    from app.models import Payment

    month = "2026-01"
    categories = ["external_api", "sms", "email", "provider_fixed", "storage", "monitoring", "ci"]
    for category in categories:
        await pnl.add_cost(pnl.CostIn(month=month, category=category, amount="0.10"), database, ADMIN)
    await pnl.add_cost(pnl.CostIn(month=month, category="ci", amount="0.20"), database, ADMIN)
    await pnl.add_cost(pnl.CostIn(month="2025-12", category="ci", amount="1.50"), database, ADMIN)
    await pnl.add_cost(pnl.CostIn(month="2025-11", category="ci", amount="22.00"), database, ADMIN)
    for i, provider in enumerate(("yookassa", "cloudpayments", "wallet")):
        database.add(Payment(user_id=1, plan_id=1, provider=provider, order_id=f"pnl-check-{i}",
                             amount=Decimal("100.00"), currency="RUB", status="paid", purpose="subscription",
                             fulfillment_status="completed", paid_at=datetime(2026, 1, 1)))
    await database.commit()
    await pnl.put_fees({"yookassa": 2.5}, database, ADMIN)
    previous, current = (await pnl.report(database, 2, datetime(2026, 1, 20)))["months"]
    assert previous["costs"] == {"ci": "1.50"}
    assert previous["cost_total"] == "1.50" and previous["missing_rates"] == []
    assert current["costs"] == {c: ("0.30" if c == "ci" else "0.10") for c in categories}
    assert current["cost_total"] == "0.90"
    assert current["missing_rates"] == ["cloudpayments"]
    assert current["fees"] == "2.50" and current["profit"] == "196.60"
    assert set(categories) <= set((await pnl.list_costs(database, ADMIN))["categories"])
    await pnl.put_fees({"yookassa": 2.5, "cloudpayments": 0}, database, ADMIN)
    assert (await pnl.report(database, 1, datetime(2026, 1, 20)))["months"][0]["missing_rates"] == []


@pytest.mark.parametrize("category,amount", [("unknown", "5"), ("fees", "5"), ("ci", "0.001"), ("storage", "-1")])
def test_invalid_costs_cannot_reach_the_ledger(category, amount):
    from pydantic import ValidationError

    with pytest.raises(ValidationError):
        pnl.CostIn(month="2026-01", category=category, amount=amount)


@pytest.mark.asyncio
async def test_year_end_cost_report_excludes_adjacent_months_and_unpaid_orders(database):
    from app.models import Payment, RefundRequest

    for idx, (when, state) in enumerate((
        (datetime(2025, 11, 30, 23, 59, 59), "paid"), (datetime(2025, 12, 1), "paid"),
        (datetime(2025, 12, 31, 23, 59, 59), "fulfilled"), (datetime(2026, 1, 1), "paid"),
        (datetime(2025, 12, 15), "pending"),
    )):
        payment = Payment(user_id=1, plan_id=1, provider="yookassa", order_id=f"month-{idx}",
                          amount=Decimal("10.13"), currency="RUB", status=state, purpose="subscription",
                          fulfillment_status="completed", paid_at=when)
        database.add(payment)
        await database.flush()
        database.add(RefundRequest(user_id=1, payment_id=payment.id, amount=Decimal("1.11"),
                                   status="requested" if idx == 4 else "refunded", updated_at=when))
    await database.commit()
    result = (await pnl.report(database, 1, datetime(2025, 12, 31)))["months"][0]
    assert result["revenue"] == "20.26" and result["refunds"] == "2.22"
    assert result["profit"] == "18.04" and result["missing_rates"] == ["yookassa"]
    assert result["costs"] == {} and result["cost_total"] == "0.00"
