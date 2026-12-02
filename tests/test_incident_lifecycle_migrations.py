"""Real additive migration up/down on populated old schema, SQLite and PostgreSQL."""
import importlib.util
import os
import uuid
from datetime import datetime
from pathlib import Path

import pytest
import pytest_asyncio
import sqlalchemy as sa
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy.ext.asyncio import create_async_engine

from app.models import (
    AdminUser, IncidentLink, IncidentNotificationIntent, IncidentOperation,
    IncidentTimelineEntry, SecurityIncidentEvent,
)


def migration():
    path = Path("services/backend/alembic/versions/0095_incident_lifecycle.py")
    spec = importlib.util.spec_from_file_location("incident_migration", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def apply(sync, direction):
    with Operations.context(MigrationContext.configure(sync)):
        getattr(migration(), direction)()


@pytest_asyncio.fixture(params=["sqlite", "postgres"])
async def legacy_incident_db(request, tmp_path):
    root = schema = None
    if request.param == "postgres":
        url = os.environ.get("AUDIT_TEST_DATABASE_URL")
        if not url:
            pytest.skip("Real PostgreSQL incident migration requires AUDIT_TEST_DATABASE_URL (CI)")
        schema = "incident_migration_" + uuid.uuid4().hex
        root = create_async_engine(url)
        async with root.begin() as conn:
            await conn.execute(sa.text(f"CREATE SCHEMA {schema}"))
        engine = create_async_engine(url, connect_args={"server_settings": {"search_path": schema}})
    else:
        engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "migration.db"))
    metadata = sa.MetaData()
    AdminUser.__table__.to_metadata(metadata)
    old = sa.Table("security_incident_events", metadata,
        sa.Column("id", sa.Integer(), primary_key=True), sa.Column("severity", sa.String(16), nullable=False),
        sa.Column("category", sa.String(64), nullable=False), sa.Column("title", sa.String(255), nullable=False),
        sa.Column("details", sa.Text()), sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(), nullable=False), sa.Column("resolved_at", sa.DateTime()))
    try:
        async with engine.begin() as conn:
            await conn.run_sync(metadata.create_all)
            await conn.execute(old.insert(), [
                {"id": 1, "severity": "high", "category": "service", "title": "Old open", "details": "Public old",
                 "status": "open", "created_at": datetime(2020, 1, 1), "resolved_at": None},
                {"id": 2, "severity": "medium", "category": "security", "title": "Old closed", "details": "Private old",
                 "status": "resolved", "created_at": datetime(2020, 2, 1), "resolved_at": datetime(2020, 2, 3)},
            ])
        yield engine
    finally:
        await engine.dispose()
        if root is not None:
            async with root.begin() as conn:
                await conn.execute(sa.text(f"DROP SCHEMA {schema} CASCADE"))
            await root.dispose()


@pytest.mark.asyncio
async def test_populated_upgrade_old_writer_and_lossless_pristine_roundtrip(legacy_incident_db):
    engine = legacy_incident_db
    async with engine.begin() as conn:
        original = (await conn.execute(sa.text("SELECT id,severity,category,title,details,status,created_at,resolved_at FROM security_incident_events ORDER BY id"))).all()
        await conn.run_sync(lambda sync: apply(sync, "upgrade"))
        rows = (await conn.execute(sa.select(SecurityIncidentEvent.__table__).order_by(SecurityIncidentEvent.id))).mappings().all()
        assert [row["phase"] for row in rows] == ["detected", "resolved"]
        assert all(row["origin"] == "legacy" and row["version"] == 1 and row["updated_at"] is None for row in rows)
        history = (await conn.execute(sa.select(IncidentTimelineEntry.__table__))).mappings().all()
        assert len(history) == 2 and all(row["kind"] == "legacy_snapshot" and row["actor_kind"] == "legacy" for row in history)
        assert await conn.scalar(sa.select(sa.func.count()).select_from(IncidentNotificationIntent)) == 0
        # Compare actual migration schema with model metadata, including indexes/FKs/defaults.
        expected = sa.MetaData()
        for model in (AdminUser, SecurityIncidentEvent, IncidentTimelineEntry, IncidentLink, IncidentOperation, IncidentNotificationIntent):
            model.__table__.to_metadata(expected)
        differences = await conn.run_sync(lambda sync: compare_metadata(MigrationContext.configure(sync), expected))
        assert differences == []
        # Previous binary can still insert without any new columns and close without a phase update.
        await conn.execute(sa.text("INSERT INTO security_incident_events (id,severity,category,title,status,created_at) VALUES (3,'low','service','Old binary','open',:at)"), {"at": datetime(2021, 1, 1)})
        await conn.execute(sa.text("UPDATE security_incident_events SET status='resolved',resolved_at=:at WHERE id=1"), {"at": datetime(2021, 1, 2)})
        assert (await conn.execute(sa.text("SELECT phase,version,origin FROM security_incident_events WHERE id=3"))).one() == (None, 1, "legacy")
        # Restore only this compatibility stimulus, then prove original rows survive down/up exactly.
        await conn.execute(sa.text("DELETE FROM security_incident_events WHERE id=3"))
        await conn.execute(sa.text("UPDATE security_incident_events SET status='open',resolved_at=NULL WHERE id=1"))
        await conn.run_sync(lambda sync: apply(sync, "downgrade"))
        assert (await conn.execute(sa.text("SELECT id,severity,category,title,details,status,created_at,resolved_at FROM security_incident_events ORDER BY id"))).all() == original
        await conn.run_sync(lambda sync: apply(sync, "upgrade"))


@pytest.mark.asyncio
async def test_unknown_legacy_status_stops_before_schema_change(legacy_incident_db):
    async with legacy_incident_db.begin() as conn:
        await conn.execute(sa.text("UPDATE security_incident_events SET status='unexpected' WHERE id=1"))
        with pytest.raises(RuntimeError, match="Unknown legacy incident status"):
            await conn.run_sync(lambda sync: apply(sync, "upgrade"))
        columns = await conn.run_sync(lambda sync: sa.inspect(sync).get_columns("security_incident_events"))
        assert "phase" not in {column["name"] for column in columns}


@pytest.mark.asyncio
@pytest.mark.parametrize("enrichment", ["impact", "history", "intent"])
async def test_downgrade_refuses_real_lifecycle_data(legacy_incident_db, enrichment):
    async with legacy_incident_db.begin() as conn:
        await conn.run_sync(lambda sync: apply(sync, "upgrade"))
        if enrichment == "impact":
            await conn.execute(sa.text("UPDATE security_incident_events SET impact='Keep this analysis' WHERE id=1"))
        elif enrichment == "history":
            await conn.execute(IncidentTimelineEntry.__table__.insert().values(incident_id=1, version=2, kind="note_added",
                recorded_at=datetime.utcnow(), actor_kind="system", actor_label="fixture", data={"note": "Keep this note"}))
        else:
            await conn.execute(IncidentNotificationIntent.__table__.insert().values(incident_id=1, edge="closed",
                public_title="Public", accepted_at=datetime.utcnow(), state="pending", recipient_count=0))
        with pytest.raises(RuntimeError, match="cannot be discarded"):
            await conn.run_sync(lambda sync: apply(sync, "downgrade"))
        assert await conn.scalar(sa.select(sa.func.count()).select_from(SecurityIncidentEvent)) == 2
        assert "incident_timeline" in await conn.run_sync(lambda sync: sa.inspect(sync).get_table_names())
