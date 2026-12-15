"""Persist processed Telegram feedback callbacks without storing Telegram IDs."""
from alembic import op
import sqlalchemy as sa

revision = "0097_feedback_callback_receipts"
down_revision = "0096_account_push_preferences"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "feedback_callback_receipts",
        sa.Column("callback_hash", sa.String(64), primary_key=True),
    )


def downgrade():
    op.drop_table("feedback_callback_receipts")
