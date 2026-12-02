"""Private incident lifecycle/history with rolling-compatible legacy status."""
from datetime import datetime

from alembic import op
import sqlalchemy as sa

revision = "0095_incident_lifecycle"
down_revision = "0094_store_subscriptions"
branch_labels = None
depends_on = None

PHASE_CHECK = "phase IS NULL OR phase IN ('detected','acknowledged','investigating','mitigated','resolved','postmortem')"


def upgrade():
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("LOCK TABLE security_incident_events IN ACCESS EXCLUSIVE MODE")
    if bind.execute(sa.text("SELECT 1 FROM security_incident_events WHERE status NOT IN ('open','resolved') LIMIT 1")).first():
        raise RuntimeError("Unknown legacy incident status; reconcile explicitly before lifecycle migration")
    with op.batch_alter_table("security_incident_events") as batch:
        batch.add_column(sa.Column("phase", sa.String(24)))
        batch.add_column(sa.Column("owner_admin_id", sa.Integer()))
        batch.add_column(sa.Column("impact", sa.Text()))
        batch.add_column(sa.Column("postmortem", sa.Text()))
        batch.add_column(sa.Column("version", sa.Integer(), nullable=False, server_default="1"))
        batch.add_column(sa.Column("updated_at", sa.DateTime()))
        batch.add_column(sa.Column("origin", sa.String(24), nullable=False, server_default="legacy"))
        batch.add_column(sa.Column("source_key", sa.String(128)))
        batch.create_foreign_key("fk_incident_owner_admin", "admin_users", ["owner_admin_id"], ["id"], ondelete="SET NULL")
        batch.create_check_constraint("ck_incident_phase", PHASE_CHECK)
        batch.create_check_constraint("ck_incident_version", "version >= 1")
        batch.create_index("ix_incident_public_status", ["category", "status", "created_at"])
    op.create_table("incident_timeline",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("security_incident_events.id", ondelete="CASCADE"), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("kind", sa.String(40), nullable=False),
        sa.Column("recorded_at", sa.DateTime(), nullable=False),
        sa.Column("actor_kind", sa.String(16), nullable=False),
        sa.Column("actor_id", sa.Integer(), sa.ForeignKey("admin_users.id", ondelete="SET NULL")),
        sa.Column("actor_label", sa.String(320), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False))
    op.create_index("ix_incident_timeline_page", "incident_timeline", ["incident_id", "id"])
    op.create_table("incident_links",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("security_incident_events.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(24), nullable=False),
        sa.Column("source_ref", sa.String(255), nullable=False),
        sa.Column("label", sa.String(255), nullable=False),
        sa.Column("snapshot", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("removed_at", sa.DateTime()))
    op.create_index("uq_incident_active_link", "incident_links", ["incident_id", "kind", "source_ref"], unique=True,
                    postgresql_where=sa.text("removed_at IS NULL"), sqlite_where=sa.text("removed_at IS NULL"))
    op.create_table("incident_operations",
        sa.Column("key", sa.String(64), primary_key=True),
        sa.Column("fingerprint", sa.String(64), nullable=False),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("security_incident_events.id", ondelete="CASCADE"), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False))
    op.create_table("incident_notification_intents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("incident_id", sa.Integer(), sa.ForeignKey("security_incident_events.id", ondelete="CASCADE"), nullable=False),
        sa.Column("edge", sa.String(8), nullable=False),
        sa.Column("public_title", sa.String(255), nullable=False),
        sa.Column("public_details", sa.Text()),
        sa.Column("accepted_at", sa.DateTime(), nullable=False),
        sa.Column("state", sa.String(16), nullable=False),
        sa.Column("attempted_at", sa.DateTime()),
        sa.Column("recipient_count", sa.Integer(), nullable=False),
        sa.UniqueConstraint("incident_id", "edge", name="uq_incident_notification_edge"))
    op.execute("UPDATE security_incident_events SET phase = CASE WHEN status = 'resolved' THEN 'resolved' ELSE 'detected' END")
    old = sa.table("security_incident_events", sa.column("id", sa.Integer()), sa.column("status", sa.String()),
                   sa.column("created_at", sa.DateTime()), sa.column("resolved_at", sa.DateTime()))
    timeline = sa.table("incident_timeline", sa.column("incident_id", sa.Integer()), sa.column("version", sa.Integer()),
        sa.column("kind", sa.String()), sa.column("recorded_at", sa.DateTime()), sa.column("actor_kind", sa.String()),
        sa.column("actor_label", sa.String()), sa.column("data", sa.JSON()))
    recorded_at = datetime.utcnow()
    rows = bind.execute(sa.select(old).order_by(old.c.id))
    while batch := rows.fetchmany(500):
        bind.execute(timeline.insert(), [{"incident_id": row.id, "version": 1, "kind": "legacy_snapshot",
            "recorded_at": recorded_at, "actor_kind": "legacy", "actor_label": "migration snapshot",
            "data": {"status": row.status, "created_at": row.created_at.isoformat(),
                     "resolved_at": row.resolved_at.isoformat() if row.resolved_at else None}} for row in batch])


def downgrade():
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute("LOCK TABLE security_incident_events, incident_timeline, incident_links, incident_operations, incident_notification_intents IN ACCESS EXCLUSIVE MODE")
    checks = [
        "SELECT 1 FROM incident_timeline WHERE kind <> 'legacy_snapshot' LIMIT 1",
        "SELECT 1 FROM incident_links LIMIT 1", "SELECT 1 FROM incident_operations LIMIT 1",
        "SELECT 1 FROM incident_notification_intents LIMIT 1",
        "SELECT 1 FROM security_incident_events WHERE owner_admin_id IS NOT NULL OR impact IS NOT NULL OR postmortem IS NOT NULL OR version <> 1 OR updated_at IS NOT NULL OR origin <> 'legacy' OR source_key IS NOT NULL OR (phase IS NOT NULL AND phase NOT IN ('detected','resolved')) LIMIT 1",
    ]
    if any(bind.execute(sa.text(query)).first() for query in checks):
        raise RuntimeError("Incident lifecycle history cannot be discarded by downgrade; retain the additive schema")
    op.drop_table("incident_notification_intents")
    op.drop_table("incident_operations")
    op.drop_index("uq_incident_active_link", table_name="incident_links")
    op.drop_table("incident_links")
    op.drop_index("ix_incident_timeline_page", table_name="incident_timeline")
    op.drop_table("incident_timeline")
    with op.batch_alter_table("security_incident_events") as batch:
        batch.drop_index("ix_incident_public_status")
        batch.drop_constraint("ck_incident_phase", type_="check")
        batch.drop_constraint("ck_incident_version", type_="check")
        batch.drop_constraint("fk_incident_owner_admin", type_="foreignkey")
        for name in ("source_key", "origin", "updated_at", "version", "postmortem", "impact", "owner_admin_id", "phase"):
            batch.drop_column(name)
