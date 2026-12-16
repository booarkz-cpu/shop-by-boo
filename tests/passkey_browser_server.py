"""Loopback-only, ephemeral browser fixture. Never deploy this test server."""
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import os
import tempfile

test_files=tempfile.TemporaryDirectory(prefix="vpnshop-browser-")
os.environ["MEDIA_DIR"]=str(Path(test_files.name)/"media")

# Bind the application before importing it. Some paths (e.g. required channels)
# open SessionLocal directly, outside FastAPI's get_db dependency.
os.environ["DATABASE_URL"] = os.environ.get("BROWSER_DATABASE_URL") or (
    "sqlite+aiosqlite:///" + str(Path(test_files.name) / "browser.sqlite3")
)

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'services' / 'backend'))
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from sqlalchemy.engine import make_url
import uvicorn
from app import main as shop
# One ephemeral browser runner shares one loopback address. Production limits
# are tested separately; UI scenarios use an isolated general request cap.
shop.RATE_LIMITS = {**shop.RATE_LIMITS, "/api/auth/login": 64, "/api/admin/auth/login": 64}

from app.db import SessionLocal, engine
from app.models import Base, AdminUser, FeatureFlag, User, FraudSignal, Subscription
from app.security import hash_password


@asynccontextmanager
async def lifespan(app):
    if engine.url != make_url(os.environ["DATABASE_URL"]):
        raise RuntimeError("Browser fixture must use its disposable database")
    async with engine.begin() as connection:await connection.run_sync(Base.metadata.create_all)
    if os.environ.get('BROWSER_REDIS_URL'):
        # Optional real Redis for flows that take distributed locks (sandbox purchases).
        from redis.asyncio import Redis
        shop.redis_client=Redis.from_url(os.environ['BROWSER_REDIS_URL'],decode_responses=True)
    async with SessionLocal() as db:
        db.add(AdminUser(email='browser@example.test',password_hash=hash_password('browser-only-password'),role='admin'))
        db.add(FeatureFlag(key='passkeys',enabled=True))
        db.add(User(email='customer@example.test', email_password_hash=hash_password('customer-browser-password')))
        # Dedicated accounts for a destructive merge. Keep the shared customer intact.
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        restricted = os.environ.get("BROWSER_RESTRICTED_TELEGRAM_ID")
        if restricted:
            db.add(User(telegram_id=int(restricted), restricted_at=now, referral_code="browser-restricted"))
        for role, telegram in (("saved", 71001), ("primary", 71002)):
            account = User(
                email=f"{role}@example.test", email_verified_at=now,
                email_password_hash=hash_password(f"{role}-browser-password"),
                telegram_id=telegram, referral_code=f"browser-{role}",
            )
            db.add(account)
            if role == "saved":
                # Keep this owner out of the no_subscription campaign. Two copies of
                # that campaign intentionally block merging to protect notification history.
                await db.flush()
                db.add(Subscription(
                    user_id=account.id, plan_id=71001, name="Past subscription",
                    lifecycle_status="expired", expires_at=now - timedelta(days=90),
                ))
        # One open anti-fraud signal for the decision flow in the admin panel.
        db.add(FraudSignal(user_id=1,kind='payment_velocity',score=55,details='11 payments in 24h'))
        await db.commit()
    yield
    await engine.dispose()
    test_files.cleanup()


app=FastAPI(lifespan=lifespan)
app.router.routes.extend(shop.app.router.routes)
# The same error answers as production (503 «not configured», 502 «unreachable»), not bare 500s.
from app.errors import register_error_handlers
register_error_handlers(app)
app.add_middleware(shop.SecurityHeadersMiddleware)

# Static panels get the production policy from infrastructure/reverse-proxy/Caddyfile so browser tests
# fail if a frontend build ever needs inline scripts or third-party code.
PANEL_CSP=("default-src 'self'; base-uri 'none'; frame-ancestors 'none'; object-src 'none'; img-src 'self' https: data:; "
           "connect-src 'self' https:; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'")


@app.middleware("http")
async def panel_content_security_policy(request,call_next):
    response=await call_next(request)
    if not request.url.path.startswith(("/api/","/media/")):
        response.headers["Content-Security-Policy"]=PANEL_CSP
    return response
app.mount('/cabinet',StaticFiles(directory=str(Path(__file__).resolve().parents[1]/'apps/user-cabinet/dist'),html=True))
app.mount('/',StaticFiles(directory=str(Path(__file__).resolve().parents[1]/'apps/lucy-admin/web/dist'),html=True))

if __name__=='__main__':
    uvicorn.run(app,host='127.0.0.1',port=8777,log_level='warning')
