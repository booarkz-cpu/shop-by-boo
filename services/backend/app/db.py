import hashlib

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from .config import settings

engine = create_async_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)

class Base(DeclarativeBase):
    """Declarative base for every shop persistence model."""

async def get_db():
    async with SessionLocal() as session:
        yield session


async def lock_telegram_registration(db, telegram_id: int) -> None:
    """Serialize /start and Mini App registration until commit, using the existing login lock key."""
    bind = getattr(db, "bind", None)
    if bind is None:
        bind = getattr(getattr(db, "sync_session", None), "bind", None)
    if bind is not None and bind.dialect.name == "postgresql":
        digest = hashlib.sha256(str(telegram_id).encode()).hexdigest()
        key = 1_000_000_000 + int(digest[:8], 16) % 900_000_000
        await db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": key})
