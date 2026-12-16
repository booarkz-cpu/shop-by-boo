"""Transactional replay protection for state-changing Telegram callbacks."""
from hashlib import sha256

from sqlalchemy.ext.asyncio import AsyncSession

from .models import FeedbackCallbackReceipt


async def claim_callback(db: AsyncSession, callback_id: str) -> bool:
    """Commit this claim with the change it protects. A rollback permits redelivery."""
    if db.get_bind().dialect.name == "sqlite":
        from sqlalchemy.dialects.sqlite import insert
    else:
        from sqlalchemy.dialects.postgresql import insert

    # Keep the table and digest format from migration 0097 so old ratings stay protected.
    key = FeedbackCallbackReceipt.callback_hash
    receipt = insert(FeedbackCallbackReceipt).values(callback_hash=sha256(callback_id.encode()).hexdigest())
    statement = receipt.on_conflict_do_nothing(index_elements=[key]).returning(key)
    return await db.scalar(statement) is not None
