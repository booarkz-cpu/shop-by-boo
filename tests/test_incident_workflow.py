"""Drive the installed v41 admin routes, including old incidents and the public status feed."""
from datetime import datetime, timedelta
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy import delete, func, select

from app import main as shop, status_page
from app.db import get_db
from app.models import AppSetting, IncidentActivity, SecurityIncidentEvent
from app.security import current_admin
from test_subscription_commerce import database  # noqa: F401

BASE = "/api/admin/v41/incidents"
ADMIN = SimpleNamespace(email="oncall@example.test", role="admin")


@pytest.mark.asyncio
async def test_operator_workflow_http_rbac_revision_and_private_history(database, monkeypatch):
    actor = SimpleNamespace(email=ADMIN.email, role="viewer")

    async def db():
        yield database

    async def identity():
        return actor

    notices = []

    async def notify(session, incident, opened):
        notices.append((incident.id, opened))
        return 0

    monkeypatch.setattr(status_page, "notify", notify)
    monkeypatch.setitem(shop.app.dependency_overrides, get_db, db)
    monkeypatch.setitem(shop.app.dependency_overrides, current_admin, identity)
    database.add(AppSetting(key="ops_alert:provider:test", value='{"title":"Проблема шлюза"}'))
    await database.commit()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=shop.app), base_url="http://localhost") as client:
        initial = {"title": "Сбой сервиса", "category": "service", "severity": "high", "details": "Нет связи",
                   "impact": "Внутренний номер 123", "related_alerts": ["provider:test"]}
        assert (await client.get(BASE)).status_code == 403
        assert (await client.get(BASE + "/1")).status_code == 403
        assert (await client.patch(BASE + "/1", json={"expected_revision": 0})).status_code == 403
        assert (await client.post(BASE, json=initial)).status_code == 403
        actor.role = "admin"
        created = await client.post(BASE, json=initial)
        assert created.status_code == 200, created.text
        number = created.json()["id"]
        assert created.json()["status"] == "open"
        url = f"{BASE}/{number}"
        card = (await client.get(url)).json()
        assert card["related_alerts"] == [{"key": "provider:test", "title": "Проблема шлюза"}]
        assert card["stage"] == "detected" and card["owner"] == actor.email and card["revision"] == 1
        item = next(x for x in (await client.get(BASE)).json() if x["id"] == number)
        assert item["impact"] == initial["impact"] and item["severity"] == "high"
        assert (await client.patch(url, json={"expected_revision": 1, "stage": "mitigated"})).status_code == 409
        assert (await client.patch(url, json={"expected_revision": 1, "related_alerts": ["missing"]})).status_code == 422
        await database.execute(delete(AppSetting).where(AppSetting.key == "ops_alert:provider:test"))
        await database.commit()
        updated = await client.patch(url, json={"expected_revision": 1, "owner": "second@example.test", "stage": "acknowledged",
                                                "related_alerts": ["provider:test"], "action": "Назначен дежурный"})
        assert updated.status_code == 200, updated.text
        assert updated.json()["owner"] == "second@example.test" and updated.json()["revision"] == 2
        stale = await client.patch(url, json={"expected_revision": 1, "owner": "stale"})
        assert stale.status_code == 409
        for rev, stage in enumerate(("investigating", "mitigated", "resolved"), 2):
            reply = await client.patch(url, json={"expected_revision": rev, "stage": stage, "action": "Этап " + stage})
            assert reply.status_code == 200, reply.text
            assert reply.json()["status"] == ("resolved" if stage == "resolved" else "open")
        assert (await client.patch(url, json={"expected_revision": 5, "stage": "postmortem"})).status_code == 422
        saved = await client.patch(url, json={"expected_revision": 5, "stage": "postmortem", "postmortem": "Внутренний разбор"})
        assert saved.status_code == 200, saved.text
        card = saved.json()
        assert card["postmortem"] == "Внутренний разбор" and card["revision"] == 6
        assert card["related_alerts"] == [{"key": "provider:test", "title": "Проблема шлюза"}]
        assert [x["stage"] for x in card["timeline"]] == ["detected", "acknowledged", "investigating", "mitigated", "resolved", "postmortem"]
        assert card["timeline"][1]["action"] == "Назначен дежурный"
        assert card["timeline"][1]["changed_fields"] == ["owner"]
        assert card["timeline"][-1]["changed_fields"] == ["postmortem"]
        assert all(x["actor"] == ADMIN.email and x["at"].endswith("Z") for x in card["timeline"])
        assert (await client.post(url + "/resolve")).json() == {"ok": True}
        reread = (await client.get(url)).json()
        assert reread == card
        assert (await client.patch(url, json={"expected_revision": 6})).json() == card
        assert notices == [(number, True), (number, False)]
    public = await status_page.build(database, nodes=[])
    item = next(i for i in public["incidents"] if i["id"] == number)
    assert item["status"] == "resolved" and item["message"] == "Нет связи"
    assert not ({"owner", "impact", "postmortem", "timeline", "related_alerts"} & item.keys())


@pytest.mark.asyncio
async def test_legacy_records_and_automated_recovery_keep_historical_dates(database):
    from app import enterprise_api as api
    from app.incident_workflow import IncidentUpdate

    start = datetime(2026, 11, 1, 12)
    end = start + timedelta(minutes=18)
    old = SecurityIncidentEvent(title="Архив", category="internal", severity="low", status="resolved", created_at=start, resolved_at=end)
    database.add(old)
    await database.commit()
    before = await api.v41_incident_detail(old.id, database, ADMIN)
    assert before["owner"] == "" and before["revision"] == 0
    assert [(x["stage"], x["actor"], x["at"]) for x in before["timeline"]] == [
        ("detected", None, start.isoformat() + "Z"), ("resolved", None, end.isoformat() + "Z")]
    changed = await api.v41_incident_update(old.id, IncidentUpdate(expected_revision=0, stage="postmortem", postmortem="Разбор"), database, ADMIN)
    assert changed["timeline"][:2] == before["timeline"]
    assert changed["resolved_at"] == str(end) and changed["revision"] == 3
    assert await database.scalar(select(func.count()).select_from(IncidentActivity).where(IncidentActivity.incident_id == old.id)) == 3
    down = [{"name": "de-1", "country": "DE", "status": "offline"}]
    assert (await status_page.watch(database, down, start))["opened"] == []
    watched_id, = (await status_page.watch(database, down, start + timedelta(minutes=6)))["opened"]
    active = await api.v41_incident_detail(watched_id, database, ADMIN)
    assert active["timeline"][0]["actor"] == "status-monitor"
    await api.v41_incident_update(watched_id, IncidentUpdate(expected_revision=1, stage="acknowledged", owner="tech"), database, ADMIN)
    recovered = await status_page.watch(database, [{**down[0], "status": "online"}], end)
    assert recovered["closed"] == [watched_id]
    result = await api.v41_incident_detail(watched_id, database, ADMIN)
    assert result["stage"] == "resolved" and result["owner"] == "tech"
    assert [event["stage"] for event in result["timeline"]] == ["detected", "acknowledged", "resolved"]
    assert result["timeline"][-1]["actor"] == "status-monitor"


@pytest.mark.asyncio
async def test_migration_preserves_old_incidents_and_refuses_to_discard_history(database):
    from alembic.migration import MigrationContext
    from alembic.operations import Operations
    from sqlalchemy import inspect
    from test_matrix_extension_migrations import migration

    change = migration("0095_incident_workflow")
    existing = SecurityIncidentEvent(title="Ранее зарегистрирован", category="internal", severity="low")
    database.add(existing)
    await database.commit()
    conn = await database.connection()

    def cycle(sync):
        with Operations.context(MigrationContext.configure(sync)):
            change.downgrade()
            assert not inspect(sync).has_table("incident_activity")
            change.upgrade()
            assert inspect(sync).has_table("incident_activity")

    await conn.run_sync(cycle)
    from app import enterprise_api as api
    from app.incident_workflow import IncidentUpdate
    legacy = await api.v41_incident_detail(existing.id, database, ADMIN)
    assert legacy["revision"] == 0 and legacy["stage"] == "detected"
    await api.v41_incident_update(existing.id, IncidentUpdate(expected_revision=0, stage="acknowledged"), database, ADMIN)
    conn = await database.connection()

    def refuse(sync):
        with Operations.context(MigrationContext.configure(sync)), pytest.raises(RuntimeError, match="history is present"):
            change.downgrade()

    await conn.run_sync(refuse)
    assert (await api.v41_incident_detail(existing.id, database, ADMIN))["stage"] == "acknowledged"


@pytest.mark.asyncio
async def test_two_operators_cannot_overwrite_same_revision(database):
    import asyncio
    from fastapi import HTTPException
    from sqlalchemy.ext.asyncio import AsyncSession
    from app import enterprise_api as api
    from app.incident_workflow import IncidentCreateIn, IncidentUpdate

    if database.bind.dialect.name != "postgresql":
        pytest.skip("Concurrency requires separate PostgreSQL sessions")
    item = await api.v41_incident_create(IncidentCreateIn(title="Concurrent", category="internal", severity="medium"), database, ADMIN)

    async def edit(owner):
        async with AsyncSession(database.bind, expire_on_commit=False) as db:
            try:
                return await api.v41_incident_update(item["id"], IncidentUpdate(expected_revision=1, owner=owner), db, ADMIN)
            except HTTPException as exc:
                return exc.status_code

    results = await asyncio.gather(edit("first"), edit("second"))
    assert results.count(409) == 1
    saved = next(value for value in results if isinstance(value, dict))
    detail = await api.v41_incident_detail(item["id"], database, ADMIN)
    assert detail["revision"] == 2 and detail["owner"] == saved["owner"] and len(detail["timeline"]) == 2


@pytest.mark.asyncio
async def test_old_resolver_during_rolling_upgrade_preserves_workflow_and_conflict_guard(database):
    from fastapi import HTTPException
    from app import enterprise_api as api
    from app.incident_workflow import IncidentCreateIn, IncidentUpdate

    item = await api.v41_incident_create(IncidentCreateIn(title="Rolling update", category="internal", severity="low"), database, ADMIN)
    await api.v41_incident_update(item["id"], IncidentUpdate(expected_revision=1, stage="acknowledged", impact="VPN"), database, ADMIN)
    incident = await database.get(SecurityIncidentEvent, item["id"])
    closed = datetime(2026, 12, 3, 16, 50)
    # The older installed worker knows only these two columns.
    incident.status, incident.resolved_at = "resolved", closed
    await database.commit()
    actual = await api.v41_incident_detail(incident.id, database, ADMIN)
    assert actual["stage"] == "resolved" and actual["revision"] == 3
    assert actual["timeline"][-1]["at"] == closed.isoformat() + "Z" and actual["timeline"][-1]["actor"] is None
    with pytest.raises(HTTPException) as conflict:
        await api.v41_incident_update(incident.id, IncidentUpdate(expected_revision=2, action="stale"), database, ADMIN)
    assert conflict.value.status_code == 409
    final = await api.v41_incident_update(incident.id, IncidentUpdate(expected_revision=3, stage="postmortem", postmortem="Проверено"), database, ADMIN)
    assert final["timeline"][:-1] == actual["timeline"] and final["revision"] == 4 and final["impact"] == "VPN"


@pytest.mark.asyncio
@pytest.mark.parametrize("view", ["list", "card"])
async def test_read_overlapping_resolution_returns_one_incident_snapshot(database, view):
    from sqlalchemy import event
    from sqlalchemy.ext.asyncio import AsyncSession
    from sqlalchemy.util.concurrency import await_
    from app import enterprise_api as api
    from app.incident_workflow import IncidentCreateIn

    if database.bind.dialect.name != "postgresql":
        pytest.skip("Read-committed overlap requires independent PostgreSQL transactions")
    created = await api.v41_incident_create(IncidentCreateIn(title="Concurrent read", category="internal", severity="low"), database, ADMIN)
    incident_id = created["id"]
    async with AsyncSession(database.bind, expire_on_commit=False) as reader:
        @event.listens_for(reader.sync_session, "do_orm_execute", once=True)
        def resolve_after_first_statement(state):
            result = state.invoke_statement().freeze()
            await_(api.v41_incident_resolve(incident_id, database, ADMIN))
            return result()

        if view == "list":
            reply = next(item for item in await api.v41_incidents(reader, ADMIN) if item["id"] == incident_id)
        else:
            reply = await api.v41_incident_detail(incident_id, reader, ADMIN)
        assert (reply["status"], reply["stage"], reply["revision"], reply["resolved_at"]) == ("open", "detected", 1, None)
        fresh = await api.v41_incident_detail(incident_id, reader, ADMIN)
        assert (fresh["status"], fresh["stage"], fresh["revision"]) == ("resolved", "resolved", 2)
        assert fresh["resolved_at"] is not None


@pytest.mark.asyncio
async def test_patch_returns_its_own_committed_revision(database, monkeypatch):
    from sqlalchemy.ext.asyncio import AsyncSession
    from app import enterprise_api as api
    from app.incident_workflow import IncidentCreateIn, IncidentUpdate

    created = await api.v41_incident_create(IncidentCreateIn(title="Concurrent response", category="internal", severity="low"), database, ADMIN)
    incident_id = created["id"]
    commit = database.commit

    async def commit_then_resolve():
        await commit()
        async with AsyncSession(database.bind, expire_on_commit=False) as writer:
            await api.v41_incident_resolve(incident_id, writer, ADMIN)

    monkeypatch.setattr(database, "commit", commit_then_resolve)
    reply = await api.v41_incident_update(incident_id, IncidentUpdate(expected_revision=1, stage="acknowledged"), database, ADMIN)
    assert (reply["status"], reply["stage"], reply["revision"]) == ("open", "acknowledged", 2)
    fresh = await api.v41_incident_detail(incident_id, database, ADMIN)
    assert (fresh["status"], fresh["stage"], fresh["revision"]) == ("resolved", "resolved", 3)
