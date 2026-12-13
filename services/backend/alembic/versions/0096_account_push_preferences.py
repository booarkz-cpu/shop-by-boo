"""Account-wide push preference with a cutoff for old deliveries."""
from alembic import op
import sqlalchemy as sa

revision = "0096_account_push_preferences"
down_revision = "0095_incident_workflow"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("users", sa.Column("push_enabled", sa.Boolean(), server_default=sa.true(), nullable=False))
    op.add_column("users", sa.Column("push_enabled_since", sa.DateTime()))


def downgrade():
    changed = op.get_bind().execute(sa.text(
        "SELECT 1 FROM users WHERE NOT push_enabled OR push_enabled_since IS NOT NULL LIMIT 1"
    )).first()
    if changed:
        raise RuntimeError("Account push preferences exist. Restore the pre-migration backup to downgrade without losing them.")
    op.drop_column("users", "push_enabled_since")
    op.drop_column("users", "push_enabled")
