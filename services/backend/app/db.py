import hashlib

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


def telegram_registration_key(telegram_id: int) -> int:
    """Keep /start and Mini App on the same PostgreSQL transaction lock across deployments."""
    digest = hashlib.sha256(str(telegram_id).encode()).hexdigest()
    return 1_000_000_000 + int(digest[:8], 16) % 900_000_000
