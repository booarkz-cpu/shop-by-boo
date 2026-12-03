"""Private incident records and chronological operator actions."""
from alembic import op
import sqlalchemy as sa

revision = "0095_incident_workflow"
down_revision = "0094_store_subscriptions"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "incident_activity",
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("security_incident_events.id", ondelete="CASCADE"), primary_key=True),
        sa.Column("revision", sa.Integer(), primary_key=True),
        sa.Column("stage", sa.String(24), nullable=False),
        sa.Column("actor", sa.String(320)),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("record", sa.JSON(), nullable=False),
        sa.Column("at", sa.DateTime()),
    )


def downgrade():
    if op.get_bind().execute(sa.text("SELECT 1 FROM incident_activity LIMIT 1")).first():
        raise RuntimeError("Incident history is present. Restore the pre-migration backup to downgrade without losing records.")
    op.drop_table("incident_activity")
