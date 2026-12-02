"""Real HTTP/DB incident commands: compatibility, atomic history and private/public boundaries."""
import asyncio
import hashlib
import json
import os
import uuid
from datetime import datetime, timedelta
from types import SimpleNamespace

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import event, func, select, text, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app import incident_api, incidents, status_page
from app.db import get_db
from app.models import (
    AdminSession, AdminUser, AppSetting, AuditLog, Base, IncidentLink,
    IncidentNotificationIntent, IncidentOperation, IncidentTimelineEntry,
    Job, Notification, SecurityIncidentEvent, StatusSubscriber, User,
)
from app.security import issue_token

BASE = "/api/admin/v41/incidents"
CREATE = {"severity": "high", "category": "service", "title": "Public outage", "details": "Public message"}


@pytest_asyncio.fixture(params=["sqlite", "postgres"])
async def incident_store(request, tmp_path):
    root = schema = None
    if request.param == "postgres":
        url = os.environ.get("AUDIT_TEST_DATABASE_URL")
        if not url:
            pytest.skip("Real PostgreSQL incident locking/migrations require AUDIT_TEST_DATABASE_URL (CI)")
        schema = "incident_test_" + uuid.uuid4().hex
        root = create_async_engine(url)
        async with root.begin() as conn:
            await conn.execute(text(f"CREATE SCHEMA {schema}"))
        engine = create_async_engine(url, connect_args={"server_settings": {"search_path": schema, "statement_timeout": "10000"}})
    else:
        engine = create_async_engine("sqlite+aiosqlite:///" + str(tmp_path / "incidents.db"), connect_args={"timeout": 10})

        @event.listens_for(engine.sync_engine, "connect")
        def foreign_keys(connection, _):
            connection.execute("PRAGMA foreign_keys=ON")

    sessions = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        tokens, admins = {}, {}
        async with sessions() as db:
            for role in ("operator", "admin", "viewer"):
                admin = AdminUser(email=f"{role}@incident.example.test", role=role, password_hash="unused")
                db.add(admin)
                await db.flush()
                jti = "incident-" + role
                db.add(AdminSession(admin_id=admin.id, jti_hash=hashlib.sha256(jti.encode()).hexdigest(),
                                    expires_at=datetime.utcnow() + timedelta(minutes=10)))
                tokens[role] = issue_token(admin, mfa_verified=False, jti=jti)
                admins[role] = admin
            db.add(AppSetting(key=status_page.CONFIG_KEY, value=json.dumps({"notify": False})))
            await db.commit()
        yield SimpleNamespace(engine=engine, sessions=sessions, tokens=tokens, admins=admins)
    finally:
        await engine.dispose()
        if root is not None:
            async with root.begin() as conn:
                await conn.execute(text(f"DROP SCHEMA {schema} CASCADE"))
            await root.dispose()


@pytest_asyncio.fixture
async def incident_http(incident_store):
    app = FastAPI()
    app.include_router(incident_api.router)

    async def session():
        async with incident_store.sessions() as db:
            yield db

    app.dependency_overrides[get_db] = session
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://incident.test",
                                headers={"Authorization": "Bearer " + incident_store.tokens["operator"]}) as client:
        yield SimpleNamespace(client=client, store=incident_store)


def envelope(card, key=None):
    return {"expected_version": card["version"], "expected_state_token": card["state_token"],
            "operation_key": key or str(uuid.uuid4())}


async def create(client, **extra):
    response = await client.post(BASE, json={**CREATE, "operation_key": str(uuid.uuid4()), **extra})
    assert response.status_code == 200, response.text
    return response.json()["incident"]


@pytest.mark.asyncio
async def test_real_http_create_detail_and_all_six_phases(incident_http):
    client, store = incident_http.client, incident_http.store
    card = await create(client, owner_admin_id=store.admins["operator"].id, impact="private impact")
    assert card["phase"] == "detected" and card["status"] == "open" and card["version"] == 1
    assert card["owner"]["label"] == "operator@incident.example.test"
    assert (await client.get(BASE + f"/{card['id']}")).json() == card
    assert (await client.get(BASE)).json()[0]["state_token"] == card["state_token"]
    for phase in ("acknowledged", "investigating", "mitigated", "resolved", "postmortem"):
        response = await client.post(BASE + f"/{card['id']}/transition", json={**envelope(card), "phase": phase})
        assert response.status_code == 200, response.text
        card = response.json()["incident"]
        assert card["phase"] == phase
        assert card["status"] == ("resolved" if phase in ("resolved", "postmortem") else "open")
    assert card["postmortem_state"] == "draft" and card["postmortem"] is None
    assert [entry["data"]["to"] for entry in reversed(card["timeline"]) if entry["kind"] == "phase_changed"] == list(incidents.PHASES[1:])
    async with store.sessions() as db:
        assert await db.scalar(select(func.count()).select_from(IncidentTimelineEntry)) == 6
        assert await db.scalar(select(func.count()).select_from(IncidentOperation)) == 6
        assert await db.scalar(select(func.count()).select_from(AuditLog)) == 6
        assert (await db.scalars(select(IncidentNotificationIntent.edge).order_by(IncidentNotificationIntent.id))).all() == ["open", "closed"]


@pytest.mark.asyncio
async def test_permissions_real_tokens_and_metadata(incident_http):
    client, store = incident_http.client, incident_http.store
    assert (await client.get(BASE, headers={"Authorization": ""})).status_code == 401
    viewer = {"Authorization": "Bearer " + store.tokens["viewer"]}
    for method, path, body in (("GET", BASE, None), ("GET", BASE + "/metadata", None), ("POST", BASE, CREATE)):
        assert (await client.request(method, path, json=body, headers=viewer)).status_code == 403
    metadata = (await client.get(BASE + "/metadata")).json()
    assert metadata["current_admin_id"] == store.admins["operator"].id
    assert {row["id"] for row in metadata["owners"]} == {store.admins["operator"].id, store.admins["admin"].id}
    assert all(set(row) == {"id", "label"} for row in metadata["owners"])


@pytest.mark.asyncio
async def test_every_invalid_edge_preserves_state_and_direct_close_skips_no_facts(incident_http):
    client = incident_http.client
    card = await create(client, category="security")
    for phase in incidents.PHASES:
        assert card["phase"] == phase
        for invalid in set(incidents.PHASES) - set(incidents.EDGES[phase]):
            response = await client.post(BASE + f"/{card['id']}/transition", json={**envelope(card), "phase": invalid},
                                         headers={"Accept-Language": "en-GB,en;q=0.9"})
            assert response.status_code == 409 and response.json()["code"] == "incident_transition_invalid"
            assert response.json()["current"]["state_token"] == card["state_token"]
        next_index = incidents.PHASES.index(phase) + 1
        if next_index < len(incidents.PHASES):
            response = await client.post(BASE + f"/{card['id']}/transition",
                                         json={**envelope(card), "phase": incidents.PHASES[next_index]})
            card = response.json()["incident"]
    direct = await create(client, category="security")
    response = await client.post(BASE + f"/{direct['id']}/transition", json={**envelope(direct), "phase": "resolved"})
    assert response.status_code == 200
    timeline = response.json()["incident"]["timeline"]
    assert [(entry["data"]["from"], entry["data"]["to"]) for entry in timeline if entry["kind"] == "phase_changed"] == [("detected", "resolved")]


@pytest.mark.asyncio
async def test_lost_response_replay_key_collision_and_old_writer_conflict(incident_http):
    client, store = incident_http.client, incident_http.store
    payload = {**CREATE, "operation_key": "lost-create", "impact": "Private context"}
    original = (await client.post(BASE, json=payload)).json()
    replay = (await client.post(BASE, json=payload)).json()
    assert replay["replayed"] and replay["incident"] == original["incident"]
    card = original["incident"]
    command = {**envelope(card, "lost-transition"), "phase": "acknowledged", "note": "accepted privately"}
    accepted = (await client.post(BASE + f"/{card['id']}/transition", json=command)).json()
    assert (await client.post(BASE + f"/{card['id']}/transition", json=command)).json()["incident"] == accepted["incident"]
    conflict = await client.post(BASE + f"/{card['id']}/transition", json={**command, "note": "different"})
    assert conflict.status_code == 409 and conflict.json()["code"] == "incident_operation_conflict"
    # A previous binary changes only the legacy columns; version alone does not detect it.
    card = accepted["incident"]
    closed_at = datetime(2026, 1, 2, 3, 4, 5)
    async with store.sessions() as db:
        await db.execute(update(SecurityIncidentEvent).where(SecurityIncidentEvent.id == card["id"])
                         .values(status="resolved", resolved_at=closed_at))
        await db.commit()
    fresh = (await client.get(BASE + f"/{card['id']}")).json()
    assert fresh["version"] == card["version"] and fresh["state_token"] != card["state_token"]
    assert fresh["phase"] == "resolved" and fresh["phase_inferred"] and fresh["allowed_transitions"] == ["postmortem"]
    response = await client.post(BASE + f"/{card['id']}/transition", json={**envelope(card), "phase": "investigating"},
                                 headers={"Accept-Language": "uk-UA"})
    assert response.status_code == 409 and response.json()["detail"].startswith("Інцидент змінено")
    after = (await client.post(BASE + f"/{card['id']}/transition", json={**envelope(fresh), "phase": "postmortem"})).json()["incident"]
    assert after["resolved_at"] == incidents.iso(closed_at)
    observed = [entry for entry in after["timeline"] if entry["kind"] == "legacy_status_observed"]
    assert len(observed) == 1 and observed[0]["actor"]["kind"] == "legacy"
    assert observed[0]["data"]["stored_phase"] == "acknowledged"
    assert (await client.post(BASE + f"/{card['id']}/resolve")).json() == {"ok": True}
    assert (await client.get(BASE + f"/{card['id']}")).json() == after
    async with store.sessions() as db:
        assert await db.scalar(select(func.count()).select_from(SecurityIncidentEvent)) == 1
        # A close from an old writer is observed, not claimed as our notification edge.
        assert (await db.scalars(select(IncidentNotificationIntent.edge))).all() == ["open"]


@pytest.mark.asyncio
async def test_private_card_owner_notes_links_and_draft_report(incident_http):
    client, store = incident_http.client, incident_http.store
    card = await create(client, category="security")
    bad = await client.put(BASE + f"/{card['id']}", json={**envelope(card), "owner_admin_id": store.admins["viewer"].id})
    assert bad.status_code == 422 and bad.json()["code"] == "incident_owner_invalid"
    update_body = {**envelope(card), "owner_admin_id": store.admins["operator"].id, "impact": "Private impact", "severity": "critical"}
    card = (await client.put(BASE + f"/{card['id']}", json=update_body)).json()["incident"]
    async with store.sessions() as db:
        db.add(AppSetting(key="ops_alert:cert:fixture.example", value=json.dumps({"title": "Certificate alert", "severity": "high",
                                                                               "sent_at": "2026-01-02", "raw_secret": "DO-NOT-COPY"})))
        job = Job(job_key="incident-action-fixture", kind="fulfillment", status="failed", payload={"token": "JOB-SECRET"}, error="ERROR-SECRET")
        audit = AuditLog(action="test.action", actor="private actor", details="AUDIT-PRIVATE")
        db.add_all([job, audit])
        await db.commit()
        refs = [("ops_alert", "cert:fixture.example"), ("job", str(job.id)), ("audit_action", str(audit.id))]
    for kind, ref in refs:
        response = await client.post(BASE + f"/{card['id']}/links", json={**envelope(card), "kind": kind, "source_ref": ref})
        assert response.status_code == 200, response.text
        card = response.json()["incident"]
    serialized = json.dumps(card)
    assert all(secret not in serialized for secret in ("DO-NOT-COPY", "JOB-SECRET", "ERROR-SECRET", "AUDIT-PRIVATE"))
    assert len(card["linked_alerts"]) == 1 and len(card["actions"]) == 2
    alert_link = card["linked_alerts"][0]
    async with store.sessions() as db:
        await db.delete(await db.get(AppSetting, "ops_alert:cert:fixture.example"))
        owner = await db.get(AdminUser, store.admins["operator"].id)
        owner.role = "viewer"  # Existing assignment remains an explicitly inactive identity.
        await db.commit()
    admin_headers = {"Authorization": "Bearer " + store.tokens["admin"]}
    fresh = (await client.get(BASE + f"/{card['id']}", headers=admin_headers)).json()
    assert fresh["owner"]["active"] is False
    assert fresh["linked_alerts"][0]["source_available"] is False
    assert fresh["linked_alerts"][0]["snapshot"] == alert_link["snapshot"]
    client.headers.update(admin_headers)
    card = (await client.post(BASE + f"/{card['id']}/links/{alert_link['id']}/remove", json=envelope(fresh))).json()["incident"]
    assert not card["linked_alerts"] and any(entry["kind"] == "link_removed" for entry in card["timeline"])
    card = (await client.post(BASE + f"/{card['id']}/notes", json={**envelope(card), "note": "Operator performed checks"})).json()["incident"]
    card = (await client.put(BASE + f"/{card['id']}", json={**envelope(card), "owner_admin_id": None})).json()["incident"]
    assert card["owner"] is None
    for phase in ("resolved", "postmortem"):
        card = (await client.post(BASE + f"/{card['id']}/transition", json={**envelope(card), "phase": phase})).json()["incident"]
    card = (await client.put(BASE + f"/{card['id']}/postmortem", json={**envelope(card), "postmortem": "Cause and follow-up"})).json()["incident"]
    assert card["postmortem_state"] == "documented"
    card = (await client.put(BASE + f"/{card['id']}/postmortem", json={**envelope(card), "postmortem": ""})).json()["incident"]
    assert card["postmortem_state"] == "draft" and card["phase"] == "postmortem"
    assert any(entry["kind"] == "postmortem_saved" and entry["data"]["before"] == "Cause and follow-up" for entry in card["timeline"])
    page = (await client.get(BASE + f"/{card['id']}?limit=2")).json()
    older = (await client.get(BASE + f"/{card['id']}?limit=2&before_id={page['timeline_next_before_id']}")).json()
    assert len(page["timeline"]) == len(older["timeline"]) == 2
    assert not ({row["id"] for row in page["timeline"]} & {row["id"] for row in older["timeline"]})


@pytest.mark.asyncio
async def test_failed_commit_rolls_back_incident_history_audit_operation_and_intent(incident_store, monkeypatch):
    store = incident_store
    async with store.sessions() as db:
        async def fail():
            raise RuntimeError("Injected commit failure")
        monkeypatch.setattr(db, "commit", fail)
        with pytest.raises(RuntimeError, match="Injected commit failure"):
            await incidents.execute(db, incidents.Actor.admin(store.admins["operator"]), "create", {**CREATE, "operation_key": "rollback"})
    async with store.sessions() as check:
        for model in (SecurityIncidentEvent, IncidentTimelineEntry, AuditLog, IncidentOperation, IncidentNotificationIntent):
            assert await check.scalar(select(func.count()).select_from(model)) == 0
        # Retrying the same key after a rolled-back attempt creates exactly one accepted command.
        result = await incidents.execute(check, incidents.Actor.admin(store.admins["operator"]), "create", {**CREATE, "operation_key": "rollback"})
        assert result["replayed"] is False


@pytest.mark.asyncio
async def test_real_two_session_same_key_and_stale_competing_command(incident_store):
    store = incident_store
    actor = incidents.Actor.admin(store.admins["operator"])
    start = asyncio.Event()

    async def create_once():
        async with store.sessions() as db:
            await start.wait()
            return await incidents.execute(db, actor, "create", {**CREATE, "category": "security", "operation_key": "same-request"})

    tasks = [asyncio.create_task(create_once()) for _ in range(2)]
    start.set()
    results = await asyncio.wait_for(asyncio.gather(*tasks), timeout=15)
    assert sorted(result["replayed"] for result in results) == [False, True]
    assert results[0]["incident"] == results[1]["incident"]
    card = results[0]["incident"]
    start.clear()

    async def compete(command, body):
        async with store.sessions() as db:
            await start.wait()
            try:
                return await incidents.execute(db, actor, command, {**envelope(card), **body}, incident_id=card["id"])
            except incidents.IncidentError as exc:
                return exc.code

    tasks = [asyncio.create_task(compete("update", {"impact": "Only if accepted"})),
             asyncio.create_task(compete("transition", {"phase": "acknowledged"}))]
    start.set()
    results = await asyncio.wait_for(asyncio.gather(*tasks), timeout=15)
    assert results.count("incident_conflict") == 1
    winner = next(result for result in results if isinstance(result, dict))
    async with store.sessions() as db:
        assert (await incidents.incident_detail(db, card["id"]))["state_token"] == winner["incident"]["state_token"]
        assert await db.scalar(select(func.count()).select_from(IncidentOperation)) == 2
        assert await db.scalar(select(func.count()).select_from(IncidentTimelineEntry)) == 2


@pytest.mark.asyncio
async def test_two_regional_watchers_and_manual_recovery_share_one_edge(incident_store):
    store = incident_store
    at = datetime(2026, 1, 2, 12)
    down = [{"country": "DE", "status": "offline"}]
    up = [{"country": "DE", "status": "online"}]
    async with store.sessions() as db:
        await status_page.watch(db, down, at)
    start = asyncio.Event()

    async def watch(nodes, time):
        async with store.sessions() as db:
            await start.wait()
            return await status_page.watch(db, nodes, time)

    tasks = [asyncio.create_task(watch(down, at + timedelta(minutes=6))) for _ in range(2)]
    start.set()
    results = await asyncio.wait_for(asyncio.gather(*tasks), timeout=15)
    created = [incident_id for result in results for incident_id in result["opened"]]
    assert len(created) == 1
    incident_id = created[0]
    start.clear()

    async def resolve():
        async with store.sessions() as db:
            await start.wait()
            return await incidents.legacy_resolve(db, incident_id, incidents.Actor.admin(store.admins["operator"]))

    tasks = [asyncio.create_task(resolve()), asyncio.create_task(watch(up, at + timedelta(minutes=10)))]
    start.set()
    manual, automatic = await asyncio.wait_for(asyncio.gather(*tasks), timeout=15)
    assert int(manual) + len(automatic["closed"]) == 1
    async with store.sessions() as db:
        row = await db.get(SecurityIncidentEvent, incident_id)
        assert row.status == "resolved" and row.version == 2 and row.origin == "regional_watch"
        assert await db.scalar(select(func.count()).select_from(SecurityIncidentEvent)) == 1
        assert await db.scalar(select(func.count()).select_from(IncidentTimelineEntry)) == 2
        assert await db.scalar(select(func.count()).select_from(IncidentNotificationIntent)) == 2
        # A new outage starts a new episode; manually resolving it while still down does not reopen it.
        await status_page.watch(db, down, at + timedelta(minutes=11))
        next_outage = await status_page.watch(db, down, at + timedelta(minutes=17))
        new_id = next_outage["opened"][0]
        assert new_id != incident_id
        await incidents.legacy_resolve(db, new_id, incidents.Actor.admin(store.admins["operator"]))
        assert (await status_page.watch(db, down, at + timedelta(minutes=30)))["opened"] == []


@pytest.mark.asyncio
async def test_saved_notification_snapshot_claim_count_and_failed_attempt(incident_store, monkeypatch):
    store = incident_store
    actor = incidents.Actor.admin(store.admins["operator"])
    sent = []

    async def sender(chat, message):
        sent.append((chat, message))

    async with store.sessions() as db:
        user = User(telegram_id=551100, referral_code="INCIDENT", username="Subscriber")
        db.add(user)
        await db.flush()
        db.add(StatusSubscriber(user_id=user.id))
        (await db.get(AppSetting, status_page.CONFIG_KEY)).value = json.dumps({"notify": True})
        await db.commit()
        result = await incidents.execute(db, actor, "create", {**CREATE, "operation_key": "pending-notify"}, commit=False)
        await db.commit()
        card = result["incident"]
        saved = (await db.scalar(select(IncidentOperation).where(IncidentOperation.incident_id == card["id"]))).result
        assert "notified" not in saved and "replayed" not in saved
        assert await db.scalar(select(func.count()).select_from(Notification)) == 0
        await incidents.execute(db, actor, "update", {**envelope(card), "title": "New public title", "impact": "PRIVATE-IMPACT"},
                                incident_id=card["id"], commit=False)
        await db.commit()
        await incidents.dispatch_intents(db, [card["id"]], sender)
        assert len(sent) == 1 and "Public outage" in sent[0][1] and "New public title" not in sent[0][1]
        intent = await db.scalar(select(IncidentNotificationIntent))
        assert intent.state == "attempted" and intent.recipient_count == 1
        replay = await incidents.execute(db, actor, "create", {**CREATE, "operation_key": "pending-notify"})
        assert replay["notified"] == 1 and replay["incident"] == saved["incident"]
        await incidents.dispatch_intents(db, [card["id"]], sender)
        assert len(sent) == 1
        assert (await db.scalar(select(IncidentOperation).where(IncidentOperation.key == hashlib.sha256(
            f"admin:{actor.id}:pending-notify".encode()).hexdigest()))).result == saved
        queued = (await db.scalars(select(Notification))).all()
        assert len(queued) == 1 and queued[0].body == "Public message"
        assert "PRIVATE-IMPACT" not in queued[0].body
        failed = await incidents.execute(db, actor, "create", {**CREATE, "operation_key": "failed-notify"}, commit=False)
        await db.commit()

        async def fail_sender(*_):
            raise RuntimeError("Private sender failure")

        await incidents.dispatch_intents(db, [failed["id"]], fail_sender)
        failed_intent = await db.scalar(select(IncidentNotificationIntent).where(IncidentNotificationIntent.incident_id == failed["id"]))
        assert failed_intent.state == "failed" and failed_intent.recipient_count == 0
        # The in-app row committed before the transport error remains once; no claimed attempt is retried.
        assert await db.scalar(select(func.count()).select_from(Notification)) == 2
        await incidents.dispatch_intents(db, [failed["id"]], sender)
        assert len(sent) == 1


@pytest.mark.asyncio
async def test_replay_and_detail_respect_current_source_permissions(incident_http, monkeypatch):
    from app.security import PERMISSIONS
    client, store = incident_http.client, incident_http.store
    card = await create(client, category="security")
    async with store.sessions() as db:
        db.add(AppSetting(key="ops_alert:private-source", value=json.dumps({"title": "LINK-PRIVATE-MARKER", "severity": "high"})))
        job = Job(job_key="restricted-job", kind="fulfillment")
        db.add(job)
        await db.commit()
        job_id = job.id
    body = {**envelope(card, "link-before-role-change"), "kind": "ops_alert", "source_ref": "private-source"}
    result = (await client.post(BASE + f"/{card['id']}/links", json=body)).json()
    assert "LINK-PRIVATE-MARKER" in json.dumps(result)
    monkeypatch.setitem(PERMISSIONS, "incidents-only", {"ops.incidents"})
    async with store.sessions() as db:
        (await db.get(AdminUser, store.admins["operator"].id)).role = "incidents-only"
        await db.commit()
    replay = (await client.post(BASE + f"/{card['id']}/links", json=body)).json()
    fresh = (await client.get(BASE + f"/{card['id']}")).json()
    assert replay["replayed"] is True
    assert "LINK-PRIVATE-MARKER" not in json.dumps(replay) and "LINK-PRIVATE-MARKER" not in json.dumps(fresh)
    for kind, ref in (("ops_alert", "private-source"), ("job", str(job_id)), ("audit_action", "1")):
        response = await client.post(BASE + f"/{card['id']}/links", json={**envelope(fresh), "kind": kind, "source_ref": ref})
        assert response.status_code == 403 and response.json()["code"] == "incident_source_forbidden"


@pytest.mark.asyncio
async def test_public_page_bot_and_notifications_exclude_private_lifecycle_fields(incident_store, monkeypatch):
    from app import bot, growth, tariff_api, node_health, schedulers
    store = incident_store
    sent, bot_messages = [], []

    async def online(*_, **__):
        return {"ok": True, "nodes": [{"country": "DE", "status": "online"}], "total": 1, "online": 1}

    async def payments_ok(_):
        return True

    async def sender(chat, message):
        sent.append(message)

    async def answer(message, **_):
        bot_messages.append(message)

    monkeypatch.setattr(node_health, "node_snapshot", online)
    monkeypatch.setattr(tariff_api, "remnawave_server_status", online)
    monkeypatch.setattr(status_page, "payments_ok", payments_ok)
    monkeypatch.setattr(schedulers, "notify_user_telegram", sender)
    monkeypatch.setattr(bot, "engine", store.engine)
    actor = incidents.Actor.admin(store.admins["operator"])
    async with store.sessions() as db:
        user = User(telegram_id=551101, referral_code="PRIVACY")
        db.add(user)
        await db.flush()
        db.add(StatusSubscriber(user_id=user.id))
        (await db.get(AppSetting, status_page.CONFIG_KEY)).value = json.dumps({"notify": True})
        await db.commit()
        result = await incidents.execute(db, actor, "create", {**CREATE, "title": "Public <outage>",
            "owner_admin_id": store.admins["operator"].id, "impact": "PRIVATE-IMPACT", "operation_key": "privacy"})
        assert result["notified"] == 1
        card = result["incident"]
        card = (await incidents.execute(db, actor, "note", {**envelope(card), "note": "PRIVATE-NOTE"}, incident_id=card["id"]))["incident"]
        for phase in ("acknowledged", "investigating", "mitigated"):
            card = (await incidents.execute(db, actor, "transition", {**envelope(card), "phase": phase, "note": "PRIVATE-TRANSITION"}, incident_id=card["id"]))["incident"]
            page = await status_page.public_status_page(db=db)
            public = await growth.public_status(db=db)
            assert page["overall"] == "degraded" and page["incidents"][0]["status"] == "open"
            assert public["incidents"][0]["title"] == "Public <outage>"
        await db.commit()
        await bot.status_command(SimpleNamespace(from_user=SimpleNamespace(id=551101, language_code="ru"),
                                                chat=SimpleNamespace(type="private"), answer=answer))
        assert "Public &lt;outage&gt;" in bot_messages[-1]
        for phase in ("resolved", "postmortem"):
            card = (await incidents.execute(db, actor, "transition", {**envelope(card), "phase": phase}, incident_id=card["id"]))["incident"]
        await incidents.execute(db, actor, "postmortem", {**envelope(card), "postmortem": "PRIVATE-REPORT"}, incident_id=card["id"])
        page = await status_page.public_status_page(db=db)
        html = (await status_page.status_html(db=db)).body.decode()
        public = await growth.public_status(db=db)
        notifications = (await db.scalars(select(Notification))).all()
        serialized = json.dumps([page, public, html, sent, bot_messages,
                                 [(row.title, row.body) for row in notifications]], default=str)
        for private in ("PRIVATE-IMPACT", "PRIVATE-NOTE", "PRIVATE-TRANSITION", "PRIVATE-REPORT", actor.label, card["state_token"]):
            assert private not in serialized
        assert set(page["incidents"][0]) == {"id", "title", "message", "severity", "status", "started_at", "resolved_at"}
        assert page["overall"] == "operational" and not public["incidents"]
        assert len(notifications) == 2 and len(sent) == 2


@pytest.mark.asyncio
async def test_old_active_incident_cannot_age_out_of_public_health(incident_store, monkeypatch):
    async def healthy(_):
        return True
    monkeypatch.setattr(status_page, "payments_ok", healthy)
    async with incident_store.sessions() as db:
        old = SecurityIncidentEvent(category="service", title="Still active after retention", created_at=datetime(2000, 1, 1), status="open")
        db.add(old)
        db.add_all([SecurityIncidentEvent(category="service", title=f"Recent recovery {i}", status="resolved", resolved_at=datetime.utcnow()) for i in range(55)])
        await db.commit()
        page = await status_page.build(db, [{"country": "DE", "status": "online"}])
        assert page["overall"] == "degraded" and page["incidents"][0]["id"] == old.id
        assert len(page["incidents"]) == 50


@pytest.mark.asyncio
async def test_recovery_attempt_cannot_overtake_in_flight_open_message(incident_store):
    store = incident_store
    actor = incidents.Actor.admin(store.admins["operator"])
    entered, finish = asyncio.Event(), asyncio.Event()
    messages = []

    async def sender(_, message):
        if "Восстановлено" not in message:
            entered.set()
            await finish.wait()
        messages.append(message)

    async with store.sessions() as db:
        user = User(telegram_id=551102, referral_code="ORDER")
        db.add(user)
        await db.flush()
        db.add(StatusSubscriber(user_id=user.id))
        (await db.get(AppSetting, status_page.CONFIG_KEY)).value = json.dumps({"notify": True})
        result = await incidents.execute(db, actor, "create", {**CREATE, "operation_key": "ordered-messages"}, commit=False)
        await db.commit()
        incident_id = result["id"]

    async def send_open():
        async with store.sessions() as db:
            await incidents.dispatch_intents(db, [incident_id], sender)

    task = asyncio.create_task(send_open())
    try:
        await asyncio.wait_for(entered.wait(), 5)
        async with store.sessions() as db:
            assert await incidents.legacy_resolve(db, incident_id, actor, commit=False)
            await db.commit()
            await incidents.dispatch_intents(db, [incident_id], sender)
            assert not messages, "Recovery must wait for the already claimed open attempt"
            states = (await db.scalars(select(IncidentNotificationIntent.state).order_by(IncidentNotificationIntent.id))).all()
            assert states == ["attempting", "pending"]
        finish.set()
        await asyncio.wait_for(task, 5)
    finally:
        finish.set()
        if not task.done():
            task.cancel()
        await asyncio.gather(task, return_exceptions=True)
    assert len(messages) == 2 and "Восстановлено" not in messages[0] and "Восстановлено" in messages[1]


@pytest.mark.asyncio
async def test_validation_duplicate_links_direct_edges_and_mitigation_return(incident_http):
    client, store = incident_http.client, incident_http.store
    for bad in ({"title": "  "}, {"severity": "urgent"}, {"details": "x" * 10001}, {"category": ""}, {"operation_key": "bad\nkey"}):
        assert (await client.post(BASE, json={**CREATE, **bad})).status_code == 422
    card = await create(client, category="security")
    for patch in ({"title": None}, {"severity": None}, {"category": "service"}, {"impact": "x" * 10001}):
        assert (await client.put(BASE + f"/{card['id']}", json={**envelope(card), **patch})).status_code == 422
    assert (await client.put(BASE + f"/{card['id']}", json=envelope(card))).json()["code"] == "incident_empty_change"
    assert (await client.post(BASE + f"/{card['id']}/notes", json={**envelope(card), "note": "  "})).status_code == 422
    assert (await client.put(BASE + f"/{card['id']}/postmortem", json={**envelope(card), "postmortem": "Premature"})).json()["code"] == "incident_postmortem_phase"
    async with store.sessions() as db:
        job = Job(job_key="linked-once", kind="fulfillment")
        db.add(job)
        await db.commit()
        job_id = job.id
    card = (await client.post(BASE + f"/{card['id']}/links", json={**envelope(card), "kind": "job", "source_ref": "0" + str(job_id)})).json()["incident"]
    assert card["actions"][0]["source_available"]
    duplicate = await client.post(BASE + f"/{card['id']}/links", json={**envelope(card), "kind": "job", "source_ref": str(job_id)})
    assert duplicate.status_code == 409 and duplicate.json()["code"] == "incident_link_exists"
    missing = await client.post(BASE + f"/{card['id']}/links", json={**envelope(card), "kind": "job", "source_ref": "https://private.invalid"})
    assert missing.status_code == 404
    for phase in ("acknowledged", "investigating", "mitigated", "investigating", "resolved"):
        card = (await client.post(BASE + f"/{card['id']}/transition", json={**envelope(card), "phase": phase})).json()["incident"]
    assert any(entry["data"].get("from") == "mitigated" and entry["data"].get("to") == "investigating" for entry in card["timeline"])
    for before in ("acknowledged", "investigating", "mitigated"):
        direct = await create(client, category="security")
        for phase in incidents.PHASES[1:incidents.PHASES.index(before) + 1]:
            direct = (await client.post(BASE + f"/{direct['id']}/transition", json={**envelope(direct), "phase": phase})).json()["incident"]
        closed = (await client.post(BASE + f"/{direct['id']}/transition", json={**envelope(direct), "phase": "resolved"})).json()["incident"]
        assert closed["timeline"][0]["data"] == {"from": before, "to": "resolved", "note": ""}


@pytest.mark.asyncio
async def test_every_incident_route_rejects_viewer(incident_http):
    client, store = incident_http.client, incident_http.store
    card = await create(client, category="security")
    env = envelope(card)
    headers = {"Authorization": "Bearer " + store.tokens["viewer"]}
    paths = [
        ("GET", "", None), ("GET", "/metadata", None), ("GET", f"/{card['id']}", None),
        ("POST", "", CREATE), ("POST", f"/{card['id']}/resolve", None),
        ("PUT", f"/{card['id']}", {**env, "impact": "private"}),
        ("POST", f"/{card['id']}/transition", {**env, "phase": "acknowledged"}),
        ("POST", f"/{card['id']}/notes", {**env, "note": "private"}),
        ("PUT", f"/{card['id']}/postmortem", {**env, "postmortem": "private"}),
        ("POST", f"/{card['id']}/links", {**env, "kind": "job", "source_ref": "1"}),
        ("POST", f"/{card['id']}/links/1/remove", env),
    ]
    for method, path, body in paths:
        response = await client.request(method, BASE + path, json=body, headers=headers)
        assert response.status_code == 403, (path, response.text)


@pytest.mark.asyncio
async def test_production_http_request_correlation_survives_all_audit_writers(incident_store, monkeypatch):
    from app import main as shop

    async def session():
        async with incident_store.sessions() as db:
            yield db

    async def local_quota(*_):
        return True

    monkeypatch.setitem(shop.app.dependency_overrides, get_db, session)
    monkeypatch.setattr(shop, "_redis_allowed", local_quota)
    # Actual production app/middleware/header validation and real session authorization.
    # Only the database and unrelated rate-limit backend are isolated.
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=shop.app), base_url="http://localhost",
            headers={"Authorization": "Bearer " + incident_store.tokens["operator"]}) as client:
        created = await client.post(BASE, json={**CREATE, "category": "security", "operation_key": "correlated-create"},
                                    headers={"X-Request-ID": "incident-http-create-0001"})
        assert created.status_code == 200 and created.headers["X-Request-ID"] == "incident-http-create-0001"
        card = created.json()["incident"]
        changed = await client.post(BASE + f"/{card['id']}/transition", json={**envelope(card), "phase": "acknowledged"},
                                    headers={"X-Request-ID": "incident-http-command-0002"})
        assert changed.status_code == 200 and changed.headers["X-Request-ID"] == "incident-http-command-0002"
        # Actual legacy HTTP coverage: POST /api/admin/v41/incidents/{incident_id}/resolve.
        closed = await client.post(BASE + f"/{card['id']}/resolve", headers={"X-Request-ID": "incident-http-resolve-0003"})
        assert closed.status_code == 200 and closed.headers["X-Request-ID"] == "incident-http-resolve-0003"
        # A generated/sanitized header must be the same value stored in the audit,
        # rather than accepting an unvalidated caller value in the domain service.
        sanitized = await client.post(BASE, json={**CREATE, "category": "security", "operation_key": "sanitized-create"},
                                      headers={"X-Request-ID": "invalid request id"})
        assert sanitized.status_code == 200
        generated_id = sanitized.headers["X-Request-ID"]
        assert generated_id != "invalid request id" and len(generated_id) >= 32
    async with incident_store.sessions() as db:
        await incidents.execute(db, incidents.SYSTEM, "create", {**CREATE, "category": "security", "operation_key": "system-create"})
        rows = (await db.scalars(select(AuditLog).order_by(AuditLog.id))).all()
        assert [(row.action, row.request_id) for row in rows] == [
            ("incident.created", "incident-http-create-0001"),
            ("incident.transition", "incident-http-command-0002"),
            ("incident.resolved", "incident-http-resolve-0003"),
            ("incident.created", generated_id),
            ("incident.created", "system"),
        ]
        assert [json.loads(row.details)["version"] for row in rows] == [1, 2, 3, 1, 1]
        assert all(json.loads(row.details)["result"] == "ok" for row in rows)


@pytest.mark.asyncio
async def test_public_health_includes_create_committed_between_exists_and_list(incident_store, monkeypatch):
    async def healthy(_):
        return True

    monkeypatch.setattr(status_page, "payments_ok", healthy)
    async with incident_store.sessions() as reader:
        original_scalar = reader.scalar
        observed = []

        async def interleave(statement, *args, **kwargs):
            value = await original_scalar(statement, *args, **kwargs)
            sql = str(statement)
            if not observed and "EXISTS" in sql and "security_incident_events" in sql:
                observed.append(value)
                # The actual earlier SELECT remains false. Another real DB session
                # commits the production create path before the reader's list query.
                async with incident_store.sessions() as writer:
                    await incidents.execute(writer, incidents.SYSTEM, "create", {
                        **CREATE, "title": "Committed between public reads", "operation_key": "public-interleaving",
                    })
            return value

        monkeypatch.setattr(reader, "scalar", interleave)
        page = await status_page.build(reader, [{"country": "DE", "status": "online"}])
        assert observed == [False]
        assert page["incidents"][0]["title"] == "Committed between public reads"
        assert page["incidents"][0]["status"] == "open"
        assert page["overall"] == "degraded"
