"""Existing native panel schema drives real, authorized incident HTTP commands."""
import json
import uuid
from types import SimpleNamespace

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy import delete, func, select

from app import admin_center, incident_api, incidents, mobile_panels
from app.db import get_db
from app.models import AppSetting, AuditLog, IncidentOperation, IncidentTimelineEntry, Job
from app.security import PERMISSIONS
from test_incident_lifecycle import incident_store  # noqa: F401

BASE = "/api/admin/v41/incidents"
MOBILE = "/api/admin/mobile/panels"


@pytest_asyncio.fixture
async def mobile_http(incident_store, monkeypatch):
    # Other generic panels have their own route tests. Keep this fixture limited
    # to the new module, with real auth, incident services, transactions and DB.
    monkeypatch.setattr(mobile_panels, "BUILDERS", [])
    app = FastAPI()
    app.include_router(incident_api.router)
    app.include_router(mobile_panels.router)

    async def session():
        async with incident_store.sessions() as db:
            yield db

    app.dependency_overrides[get_db] = session
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://incident.test",
                                headers={"Authorization": "Bearer " + incident_store.tokens["operator"]}) as client:
        yield SimpleNamespace(client=client, store=incident_store)


async def create(fixture, **extra):
    response = await fixture.client.post(BASE, json={"title": "Private mobile incident", "category": "manual",
        "severity": "high", "details": "Operator description", "impact": "Private impact",
        "owner_admin_id": fixture.store.admins["operator"].id, "operation_key": str(uuid.uuid4()), **extra})
    assert response.status_code == 200, response.text
    return response.json()["incident"]


def command(card, **payload):
    return {"expected_version": card["version"], "expected_state_token": card["state_token"],
            "operation_key": str(uuid.uuid4()), **payload}


async def counts(store):
    async with store.sessions() as db:
        return tuple([await db.scalar(select(func.count()).select_from(model))
                      for model in (AuditLog, IncidentTimelineEntry, IncidentOperation)])


@pytest.mark.asyncio
@pytest.mark.parametrize("language,phase,acknowledge,owner_label", [
    ("ru-RU", "Обнаружен", "Принять в работу", "Владелец"),
    ("en-GB", "Detected", "Acknowledge", "Owner"),
    ("uk-UA", "Виявлено", "Прийняти в роботу", "Власник"),
])
async def test_real_native_panel_localizes_rows_and_sends_confirmed_versioned_command(
        mobile_http, language, phase, acknowledge, owner_label):
    fixture = mobile_http
    client = fixture.client
    card = await create(fixture)
    before = await counts(fixture.store)
    response = await client.get(MOBILE, headers={"Accept-Language": language})
    assert response.status_code == 200, response.text
    panel = next(item for item in response.json()["panels"] if item["id"] == f"incident-{card['id']}")
    assert panel["title"].endswith(card["title"])
    assert any(line["value"] == phase for line in panel["rows"])
    assert any(line["label"] == owner_label and line["value"] == card["owner"]["label"] for line in panel["rows"])
    assert any(line["value"] == "Private impact" for line in panel["rows"])
    assert await counts(fixture.store) == before, "reading cards must not append business history or operations"
    action = next(item for item in panel["actions"] if item["label"] == acknowledge)
    assert action["method"] == "POST" and action["path"] == f"{BASE}/{card['id']}/transition"
    assert action["body"]["expected_version"] == card["version"]
    assert action["body"]["expected_state_token"] == card["state_token"]
    assert action["body"]["phase"] == "acknowledged"
    assert action["body"]["operation_key"] and len(action["body"]["operation_key"]) <= 128
    assert action["confirm"]
    assert all(item["method"] == "POST" and item["path"].startswith(BASE + "/") for item in panel["actions"])
    accepted = await client.request(action["method"], action["path"], json=action["body"], headers={"Accept-Language": language})
    assert accepted.status_code == 200, accepted.text
    assert accepted.json()["incident"]["phase"] == "acknowledged"
    accepted_counts = await counts(fixture.store)
    replay = await client.post(action["path"], json=action["body"])
    assert replay.status_code == 200 and replay.json()["replayed"] is True
    assert await counts(fixture.store) == accepted_counts, "lost-response retries cannot duplicate a transition"
    stale = next(item for item in panel["actions"] if item["body"]["phase"] == "resolved")
    refused = await client.post(stale["path"], json=stale["body"], headers={"Accept-Language": language})
    assert refused.status_code == 409 and isinstance(refused.json()["detail"], str)
    assert refused.json()["code"] == "incident_conflict"
    assert await counts(fixture.store) == accepted_counts


@pytest.mark.asyncio
async def test_native_panel_is_gated_by_incident_permission_in_addition_to_diagnostics(mobile_http, monkeypatch):
    fixture = mobile_http
    await create(fixture)
    monkeypatch.setitem(PERMISSIONS, "operator", PERMISSIONS["operator"] - {"ops.incidents"})
    response = await fixture.client.get(MOBILE)
    assert response.status_code == 200 and response.json()["panels"] == []
    assert "Private mobile incident" not in response.text
    response = await fixture.client.get(MOBILE, headers={"Authorization": "Bearer " + fixture.store.tokens["viewer"]})
    assert response.status_code == 403
    response = await fixture.client.get(MOBILE, headers={"Authorization": ""})
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_native_terminal_report_is_explicit_draft_and_alert_source_loss_is_not_recovery(mobile_http):
    fixture = mobile_http
    client = fixture.client
    card = await create(fixture)
    async with fixture.store.sessions() as db:
        db.add(AppSetting(key="ops_alert:mobile-test", value=json.dumps({"title": "Linked alert", "severity": "critical",
                                                                      "detail": "SECRET-RAW-ALERT-PAYLOAD"})))
        job = Job(job_key="incident-mobile-test", kind="incident_mobile_fixture", status="processing")
        db.add(job)
        await db.commit()
        job_id = job.id
    linked = await client.post(f"{BASE}/{card['id']}/links", json=command(card, kind="ops_alert", source_ref="mobile-test"))
    assert linked.status_code == 200, linked.text
    card = linked.json()["incident"]
    linked = await client.post(f"{BASE}/{card['id']}/links", json=command(card, kind="job", source_ref=str(job_id)))
    assert linked.status_code == 200, linked.text
    card = linked.json()["incident"]
    saved_job_link = card["actions"][0]
    for phase in ("resolved", "postmortem"):
        changed = await client.post(f"{BASE}/{card['id']}/transition", json=command(card, phase=phase))
        assert changed.status_code == 200, changed.text
        card = changed.json()["incident"]
    async with fixture.store.sessions() as db:
        await db.execute(delete(AppSetting).where(AppSetting.key == "ops_alert:mobile-test"))
        job = await db.get(Job, job_id)
        job.status = "completed"
        await db.commit()
    response = await client.get(MOBILE, headers={"Accept-Language": "en"})
    panel = next(item for item in response.json()["panels"] if item["id"] == f"incident-{card['id']}")
    assert panel["actions"] == []
    assert any(line["value"] == "Draft: report is empty" for line in panel["rows"])
    alert_rows = [line for line in panel["rows"] if "Linked alert" in line["value"]]
    assert alert_rows and all("historical / unavailable" in line["value"] for line in alert_rows)
    assert "SECRET-RAW-ALERT-PAYLOAD" not in response.text
    assert all(line.get("tone") != "ok" for line in alert_rows), "a removed source is not proof of recovery"
    job_row = next(line for line in panel["rows"] if "incident_mobile_fixture" in line["value"])
    assert "Saved state: processing" in job_row["value"] and "completed" not in job_row["value"]
    assert "Linked at: " + saved_job_link["created_at"] in job_row["value"]


@pytest.mark.asyncio
async def test_mobile_incident_query_is_bounded_and_failure_is_visible_without_raw_error(mobile_http, monkeypatch):
    fixture = mobile_http
    created = [await create(fixture, title=f"Incident {index}") for index in range(7)]
    response = await fixture.client.get(MOBILE)
    panels = response.json()["panels"]
    shown = [item for item in panels if item["id"].startswith("incident-")]
    assert len(shown) == 5
    assert [item["id"] for item in shown] == [f"incident-{card['id']}" for card in reversed(created[-5:])]

    async def unavailable(*args, **kwargs):
        raise RuntimeError("DATABASE-PASSWORD-MUST-NOT-BE-RETURNED")

    monkeypatch.setattr(incidents, "list_incidents", unavailable)
    response = await fixture.client.get(MOBILE, headers={"Accept-Language": "uk"})
    panel = next(item for item in response.json()["panels"] if item["id"] == "incidents")
    assert panel["actions"] == [] and panel["rows"][0]["tone"] == "bad"
    assert panel["rows"][0]["value"] == "Не вдалося завантажити інциденти. Оновіть дані."
    assert "DATABASE-PASSWORD" not in response.text


def test_real_incident_routes_are_in_monitoring_and_expose_explicit_audit_marker():
    admin_center.matrix.cache_clear()
    monitoring = next(module for module in admin_center.matrix() if module["module"] == "Monitoring")
    assert "v41/incidents" in monitoring["api_prefixes"]
    assert "ops.incidents" in monitoring["permissions"]
    assert monitoring["operations"]["read"] and monitoring["operations"]["update"] and monitoring["operations"]["audit"]
    for route in incident_api.router.routes:
        if route.methods & {"POST", "PUT"}:
            assert route.endpoint.writes_audit is True
            assert admin_center._writes_audit(route.endpoint) is True
