"""Smart cart: «не хватило на балансе → пополнил → покупка сама».

When a purchase from the wallet lacks money, the cabinet, Mini App, bot and apps offer «Пополнить и купить»: the
purchase is put in the cart (``POST /api/me/cart`` — the same body as ``/api/me/wallet/spend``) and the customer tops
up the difference. When the top-up lands, the cart is bought from the wallet by itself (same checks, ledger and
idempotency as a manual purchase) and the customer gets a message. The saved cart amount caps the automatic debit.
A cart lives 24 hours; one per customer.
"""
from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from .db import get_db
from .models import FinancialLedger, Payment

logger = logging.getLogger("vpnshop.cart")
router = APIRouter()
LIFETIME = timedelta(hours=24)
PRICE_REVIEW = "_price_review_amount"
CART_CHECKOUT_VERSION = "_checkout_version"
CART_PAYMENT_PREFIX = "cart-v2-"
CART_CHANGED = "Корзина изменилась. Обновите её перед подтверждением."


class CartConfirmation(BaseModel):
    revision: str = Field(min_length=1, max_length=40)
    amount: Decimal = Field(gt=0, decimal_places=2, max_digits=12)
    account_id: int | None = Field(default=None, gt=0)

    def require_account(self, user_id: int) -> None:
        if self.account_id is not None and self.account_id != user_id:
            raise HTTPException(409, CART_CHANGED)


def cart_payment_key(user_id: int, created_at: datetime, version: int | None) -> str:
    if version == 2:
        return f"{CART_PAYMENT_PREFIX}{user_id}-{created_at.isoformat()}"
    return f"cart-{user_id}-{int(created_at.timestamp())}"


async def wallet_cart_receipt(
    db: AsyncSession, payment: Payment, revision: str, amount: Decimal | None,
) -> dict | None:
    if payment.provider != "wallet" or payment.purpose != "subscription" or payment.status != "paid":
        return None
    if amount is not None and payment.amount != amount:
        return None
    debit = await db.scalar(select(FinancialLedger).where(
        FinancialLedger.operation_key == f"wallet-spend:{payment.id}",
        FinancialLedger.user_id == payment.user_id,
        FinancialLedger.payment_id == payment.id,
        FinancialLedger.kind == "wallet_spend",
        FinancialLedger.direction == "debit",
        FinancialLedger.amount == payment.amount,
        FinancialLedger.currency == payment.currency,
    ))
    if debit is None:
        return None
    try:
        metadata = json.loads(debit.metadata_json or "{}")
    except ValueError:
        return None
    if not isinstance(metadata, dict) or metadata.get("cart_revision") != revision:
        return None
    return {"ok": True, "payment_id": payment.id, "status": payment.status,
            "fulfillment_status": payment.fulfillment_status}


async def recover_cart_payment(db: AsyncSession, user_id: int, confirmation: CartConfirmation) -> dict | None:
    try:
        created_at = datetime.fromisoformat(confirmation.revision)
        if created_at.tzinfo is not None or created_at.isoformat() != confirmation.revision:
            return None
        keys = [cart_payment_key(user_id, created_at, version) for version in (2, None)]
    except (ValueError, OverflowError, OSError):
        return None
    payments = await db.scalars(select(Payment).where(
        Payment.user_id == user_id, Payment.idempotency_key.in_(keys),
    ))
    for payment in payments:
        receipt = await wallet_cart_receipt(db, payment, confirmation.revision, confirmation.amount)
        if receipt is not None:
            return receipt
    return None


async def price_of(db: AsyncSession, payload: dict) -> Decimal:
    from .models import Plan
    if payload.get("constructor_id") not in (None, "", 0, "0"):
        from .tariff_api import quote_constructor
        return Decimal(str((await quote_constructor(db, payload))["amount"]))
    plan = await db.get(Plan, int(payload.get("plan_id") or 0))
    if not plan or not plan.enabled:
        raise HTTPException(404, "Тариф не найден")
    return Decimal(str(plan.price))


async def buy_cart(
    db: AsyncSession, user_id: int, now: datetime | None = None, *,
    confirmation: CartConfirmation | None = None,
) -> dict | None:
    """Buy the current cart, using a saved ceiling or an explicitly confirmed price."""
    from .customer_api import CartPriceChanged, spend_from_wallet
    from .models import ShopCart, User

    now = now or datetime.utcnow()
    cart = await db.get(ShopCart, user_id)
    if confirmation is not None:
        if (cart is None or cart.expires_at < now or cart.created_at.isoformat() != confirmation.revision
                or PRICE_REVIEW not in cart.payload
                or Decimal(cart.payload[PRICE_REVIEW]) != confirmation.amount):
            receipt = await recover_cart_payment(db, user_id, confirmation)
            if receipt is not None:
                return receipt
            raise HTTPException(409, CART_CHANGED)
    if cart is None:
        return None
    created_at = cart.created_at
    current_cart = (ShopCart.user_id == user_id, ShopCart.created_at == created_at)
    if cart.expires_at < now:
        await db.execute(delete(ShopCart).where(*current_cart))
        await db.commit()
        return None

    user = await db.get(User, user_id)
    saved_amount = Decimal(str(cart.amount))
    if user is None:
        if confirmation is not None:
            raise HTTPException(404, "Аккаунт недоступен")
        return None
    if confirmation is None and Decimal(str(user.wallet_balance or 0)) < saved_amount:
        return None
    # The wallet checkout checks the saved payment before inspecting the balance.
    # A confirmation retry may already have the debit it is now trying to recover.

    revision = created_at.isoformat()
    key = cart_payment_key(user_id, created_at, cart.payload.get(CART_CHECKOUT_VERSION))
    payload = {k: v for k, v in cart.payload.items() if k not in {PRICE_REVIEW, CART_CHECKOUT_VERSION}}
    try:
        if confirmation is None:
            result = await spend_from_wallet(db, user, payload, key, max_amount=saved_amount, cart_revision=revision)
        else:
            result = await spend_from_wallet(db, user, payload, key, expected_amount=confirmation.amount,
                                             cart_revision=revision)
    except CartPriceChanged as exc:
        await db.execute(update(ShopCart).where(*current_cart).values(
            payload={**cart.payload, PRICE_REVIEW: str(exc.amount)},
        ))
        await db.commit()
        if confirmation is not None:
            raise
        return None
    except HTTPException as exc:
        if confirmation is not None:
            raise
        logger.info("cart of %s not bought: %s", user_id, exc.detail)
        return None

    if confirmation is not None and result.get("payment_id"):
        # A committed debit is independent of the provisioning worker. Read persisted
        # columns, not the pre-fulfillment Payment instance in the session cache.
        states = (await db.execute(select(Payment.status, Payment.fulfillment_status).where(
            Payment.id == result["payment_id"], Payment.user_id == user_id,
        ))).one_or_none()
        if states is not None:
            result = {**result, "status": states.status, "fulfillment_status": states.fulfillment_status}
    removed = await db.execute(delete(ShopCart).where(*current_cart))
    if removed.rowcount:
        from .activity_log import record
        record(db, user_id, "system", "cart.bought", {"payment": result.get("payment_id")})
    await db.commit()
    if removed.rowcount:
        from .main import notify_user_telegram
        await notify_user_telegram(
            user.telegram_id,
            "Покупка из корзины оплачена. Статус выдачи VPN смотрите в разделе «Платежи». "
            "Your cart was paid. Check VPN access status in Payments.",
        )
    return result

async def after_topup(user_id: int) -> None:
    """Called after a wallet top-up is credited (in a task: the top-up still holds the customer's lock)."""
    from .db import SessionLocal
    for attempt in range(3):
        await asyncio.sleep(2 + attempt * 3)
        try:
            async with SessionLocal() as db:
                await buy_cart(db, user_id)
                return
        except Exception as exc:  # noqa: BLE001 — lock still held or a transient error: try again
            logger.info("cart purchase attempt %s for %s: %s", attempt + 1, user_id, exc)


@router.post("/api/me/cart")
async def put_cart(payload: dict, request: Request, db: AsyncSession = Depends(get_db)):
    """Remember the purchase; answers how much to top up (0 → the wallet covers it already: buy it right away)."""
    from .main import user_from_token
    from .models import ShopCart
    user = await user_from_token(request, db)
    body = {k: payload[k] for k in ("plan_id", "constructor_id", "device_option_id", "traffic_option_id", "days_option_id",
                                     "subscription_id", "new_subscription", "promo_code") if k in payload}
    body[CART_CHECKOUT_VERSION] = 2
    amount = await price_of(db, body)
    now = datetime.utcnow()
    cart = await db.get(ShopCart, user.id)
    if cart:
        cart.payload, cart.amount, cart.created_at, cart.expires_at = body, amount, now, now + LIFETIME
    else:
        db.add(ShopCart(user_id=user.id, payload=body, amount=amount, created_at=now, expires_at=now + LIFETIME))
    from .activity_log import record
    record(db, user.id, "system", "cart.saved", {"amount": amount})
    await db.commit()
    missing = max(Decimal("0"), amount - Decimal(str(user.wallet_balance or 0)))
    if missing == 0:
        result = await buy_cart(db, user.id)
        return {"bought": bool(result), "topup": "0.00", "amount": str(amount)}
    # Payment gateways have minimum amounts; the wallet top-up minimum is 50.
    return {"bought": False, "topup": str(max(missing, Decimal("50.00")).quantize(Decimal("0.01"))), "amount": str(amount)}


@router.get("/api/me/cart")
async def get_cart(request: Request, db: AsyncSession = Depends(get_db)):
    from .main import user_from_token
    from .models import ShopCart
    user = await user_from_token(request, db)
    cart = await db.get(ShopCart, user.id)
    if not cart or cart.expires_at < datetime.utcnow():
        return {"cart": None}
    from .main import settings
    payload = dict(cart.payload)
    payload.pop(CART_CHECKOUT_VERSION, None)
    review = payload.pop(PRICE_REVIEW, None)
    data = {"payload": payload, "amount": str(cart.amount), "expires_at": cart.expires_at.isoformat()}
    if review is not None:
        data["price_review"] = {"amount": review, "revision": cart.created_at.isoformat(),
                                "currency": settings.default_currency}
    return {"cart": data}


@router.post("/api/me/cart/confirm-price")
async def confirm_cart_price(payload: CartConfirmation, request: Request, db: AsyncSession = Depends(get_db)):
    from .main import maintenance_enabled, user_from_token
    if await maintenance_enabled(db):
        raise HTTPException(503, "Service is in maintenance mode")
    user = await user_from_token(request, db)
    payload.require_account(user.id)
    return await buy_cart(db, user.id, confirmation=payload)


@router.get("/api/me/cart/receipt")
async def get_cart_receipt(
    confirmation: Annotated[CartConfirmation, Query()], request: Request, response: Response,
    db: AsyncSession = Depends(get_db),
):
    from .main import user_from_token
    user = await user_from_token(request, db)
    confirmation.require_account(user.id)
    response.headers["Cache-Control"] = "private, no-store"
    return {"receipt": await recover_cart_payment(db, user.id, confirmation)}


@router.delete("/api/me/cart")
async def delete_cart(request: Request, db: AsyncSession = Depends(get_db)):
    from .main import user_from_token
    from .models import ShopCart
    user = await user_from_token(request, db)
    cart = await db.get(ShopCart, user.id)
    if cart:
        await db.delete(cart)
        await db.commit()
    return {"ok": True}
