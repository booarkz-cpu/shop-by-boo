"""Operational metrics distinguish observations from missing or stale evidence."""
import asyncio
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
import json
import math
from types import SimpleNamespace

import httpx
import pytest
from sqlalchemy import select, text, update
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app import node_health, observability, observation_state, ops_alerts
from app.config import settings
from app.models import AppSetting, Base, PaymentProviderEvent
from test_subscription_commerce import database  # noqa: F401


def value(output, name, labels=""):
    prefix = f"{name}{labels} "
    samples = [line[len(prefix):] for line in output.splitlines() if line.startswith(prefix)]
    assert len(samples) == 1, f"one sample required for {name}{labels}"
    return float(samples[0])


@pytest.mark.asyncio
async def test_receipt_to_processing_lag_and_empty_observations_are_explicit(database):
    now = datetime.utcnow()
    database.add_all([
        PaymentProviderEvent(provider="private-provider", event_id="private-pending-id", status="processing", received_at=now-timedelta(seconds=90)),
        PaymentProviderEvent(provider="private-provider", event_id="private-completed-id", status="processed", received_at=now-timedelta(seconds=40),
                             processed_at=now-timedelta(seconds=10)),
    ])
    await database.commit()
    output = await observability.operational_metrics(database)
    assert value(output, "vpnshop_webhook_events", '{status="processing"}') == 1
    assert 90 <= value(output, "vpnshop_webhook_pending_oldest_age_seconds") < 100
    assert value(output, "vpnshop_webhook_processing_seconds", '{statistic="max"}') == pytest.approx(30, abs=.001)
    assert value(output, "vpnshop_observation_state", '{monitor="nodes",state="missing"}') == 1
    assert math.isnan(value(output, "vpnshop_nodes_observed", '{status="online"}'))
    assert "private-provider" not in output and "private-pending-id" not in output


@pytest.mark.asyncio
async def test_webhook_timing_excludes_old_completions_and_reports_corrupt_timestamps(database):
    now = datetime(2026, 12, 2, 12)
    rows = [
        ("good", "processed", now-timedelta(seconds=45), now-timedelta(seconds=15)),
        ("second", "processed", now-timedelta(seconds=60), now-timedelta(seconds=10)),
        ("old", "processed", now-timedelta(days=3), now-timedelta(days=2)),
        ("before-receipt", "processed", now-timedelta(seconds=10), now-timedelta(seconds=20)),
        ("future-finished", "processed", now-timedelta(seconds=10), now+timedelta(seconds=1)),
        ("not-finished", "processed", now-timedelta(seconds=10), None),
        ("waiting", "retry", now-timedelta(days=3), None),
        ("failed", "failed", now-timedelta(days=2), None),
        ("future-receipt", "processing", now+timedelta(seconds=1), None),
        ("other", "private-status", now, None),
    ]
    database.add_all(PaymentProviderEvent(provider="private-provider", event_id=ident, status=status, received_at=received, processed_at=processed)
                     for ident, status, received, processed in rows)
    await database.commit()
    output = await observability.operational_metrics(database, now)
    assert value(output, "vpnshop_webhook_events", '{status="other"}') == 1
    assert value(output, "vpnshop_webhook_processing_samples") == 2
    assert value(output, "vpnshop_webhook_processing_seconds", '{statistic="mean"}') == pytest.approx(40, abs=.001)
    assert value(output, "vpnshop_webhook_processing_seconds", '{statistic="max"}') == pytest.approx(50, abs=.001)
    assert value(output, "vpnshop_webhook_invalid_timestamps", '{phase="pending"}') == 1
    assert value(output, "vpnshop_webhook_invalid_timestamps", '{phase="processed"}') == 3
    assert math.isnan(value(output, "vpnshop_webhook_pending_oldest_age_seconds"))
    future = await database.scalar(select(PaymentProviderEvent).where(PaymentProviderEvent.event_id == "future-receipt"))
    await database.delete(future)
    other = await database.scalar(select(PaymentProviderEvent).where(PaymentProviderEvent.event_id == "other"))
    await database.delete(other)
    await database.commit()
    output = await observability.operational_metrics(database, now)
    assert value(output, "vpnshop_webhook_pending_oldest_age_seconds") == 3*86400
    assert "private" not in output


@pytest.mark.asyncio
async def test_webhook_scrape_is_consistent_while_a_worker_finishes(database, monkeypatch):
    now = datetime(2026, 12, 2, 12)
    received = now - timedelta(seconds=30)
    event = PaymentProviderEvent(provider="test", event_id="finishing", status="processing", received_at=received)
    database.add(event)
    await database.commit()
    execute = database.execute
    worker_finished = False

    async def finish_after_first_read(*args, **kwargs):
        nonlocal worker_finished
        result = await execute(*args, **kwargs)
        if not worker_finished:
            async with async_sessionmaker(database.bind).begin() as worker:
                await worker.execute(update(PaymentProviderEvent).where(PaymentProviderEvent.id == event.id).values(
                    status="processed", processed_at=now,
                ))
            worker_finished = True
        return result

    monkeypatch.setattr(database, "execute", finish_after_first_read)
    first = await observability.webhook_metrics(database, now)
    assert worker_finished
    assert value(first, "vpnshop_webhook_events", '{status="processing"}') == 1
    assert value(first, "vpnshop_webhook_processing_samples") == 0
    assert value(first, "vpnshop_webhook_pending_oldest_age_seconds") == 30
    second = await observability.webhook_metrics(database, now)
    assert value(second, "vpnshop_webhook_events", '{status="processed"}') == 1
    assert value(second, "vpnshop_webhook_processing_samples") == 1
    assert value(second, "vpnshop_webhook_pending_oldest_age_seconds") == 0


@pytest.mark.asyncio
async def test_unclassified_or_inconsistent_pending_event_has_no_healthy_age(database):
    now = datetime(2026, 12, 2, 12)
    event = PaymentProviderEvent(provider="test", event_id="inconsistent", status="future-status", received_at=now)
    database.add(event)
    await database.commit()
    output = await observability.operational_metrics(database, now)
    assert math.isnan(value(output, "vpnshop_webhook_pending_oldest_age_seconds"))
    event.status = "retry"
    event.processed_at = now
    await database.commit()
    output = await observability.operational_metrics(database, now)
    assert value(output, "vpnshop_webhook_invalid_timestamps", '{phase="pending"}') == 1
    assert math.isnan(value(output, "vpnshop_webhook_pending_oldest_age_seconds"))


@pytest.mark.asyncio
async def test_empty_webhook_timing_is_not_a_zero_latency_measurement(database):
    output = await observability.operational_metrics(database)
    assert value(output, "vpnshop_webhook_pending_oldest_age_seconds") == 0
    assert value(output, "vpnshop_webhook_processing_samples") == 0
    assert math.isnan(value(output, "vpnshop_webhook_processing_seconds", '{statistic="mean"}'))


@pytest.mark.asyncio
async def test_sqlite_malformed_timestamp_is_an_invalid_sample(database):
    if database.get_bind().dialect.name != "sqlite":
        pytest.skip("PostgreSQL timestamp columns reject malformed strings before storage")
    database.add(PaymentProviderEvent(provider="test", event_id="bad-date", status="processing"))
    await database.commit()
    await database.execute(text("UPDATE payment_provider_events SET received_at='not-a-date' WHERE event_id='bad-date'"))
    await database.commit()
    output = await observability.operational_metrics(database)
    assert value(output, "vpnshop_webhook_invalid_timestamps", '{phase="pending"}') == 1
    assert math.isnan(value(output, "vpnshop_webhook_pending_oldest_age_seconds"))


class Panel:
    def __init__(self):
        self.fail = False
        self.nodes = [
            {"uuid": "private-up", "name": "Private owner", "address": "198.51.100.10", "isConnected": True},
            {"uuid": "private-down", "isConnected": False},
            {"uuid": "private-disabled", "isDisabled": True},
            {"uuid": "private-unknown"},
        ]

    async def list_nodes(self, **kwargs):
        if self.fail:
            raise RuntimeError("private token and host details")
        return {"response": self.nodes}


async def no_alert(_):
    return True


@pytest.mark.asyncio
async def test_node_samples_are_shared_and_replaced_when_nodes_disappear(database, monkeypatch):
    monkeypatch.setattr(node_health, "_redis", lambda: None)
    now = datetime.utcnow().replace(microsecond=0)
    panel = Panel()
    await node_health.monitor_pass(database, now.replace(tzinfo=timezone.utc), panel=panel, sender=no_alert)
    async with async_sessionmaker(database.bind)() as api_session:
        output = await observability.operational_metrics(api_session, now+timedelta(seconds=30))
    assert value(output, "vpnshop_observation_state", '{monitor="nodes",state="partial"}') == 1
    assert math.isnan(value(await observability.security_metrics(database, now+timedelta(seconds=30)), "vpnshop_nodes_down"))
    for status in ("online", "offline", "disabled", "unknown"):
        assert value(output, "vpnshop_nodes_observed", f'{{status="{status}"}}') == 1
    raw = await database.scalar(select(AppSetting.value).where(AppSetting.key == observation_state.KEYS["nodes"]))
    assert "private" not in raw and "198.51.100" not in raw and "Private" not in raw
    panel.nodes = panel.nodes[:1]
    await node_health.monitor_pass(database, (now+timedelta(seconds=60)).replace(tzinfo=timezone.utc), panel=panel, sender=no_alert)
    output = await observability.operational_metrics(database, now+timedelta(seconds=60))
    assert value(output, "vpnshop_observation_state", '{monitor="nodes",state="ok"}') == 1
    assert value(output, "vpnshop_nodes_observed", '{status="offline"}') == 0
    assert value(output, "vpnshop_nodes_observed", '{status="disabled"}') == 0
    assert "Private owner" not in output


@pytest.mark.asyncio
async def test_failed_stale_disabled_and_unconfigured_nodes_never_look_healthy(database, monkeypatch):
    monkeypatch.setattr(node_health, "_redis", lambda: None)
    now = datetime.utcnow().replace(microsecond=0)
    panel = Panel()
    panel.nodes = panel.nodes[:1]
    await node_health.monitor_pass(database, now.replace(tzinfo=timezone.utc), panel=panel, sender=no_alert)
    stale = await observability.operational_metrics(database, now+timedelta(seconds=181))
    assert value(stale, "vpnshop_observation_state", '{monitor="nodes",state="stale"}') == 1
    assert math.isnan(value(stale, "vpnshop_nodes_observed", '{status="online"}'))
    panel.fail = True
    await node_health.monitor_pass(database, (now+timedelta(seconds=60)).replace(tzinfo=timezone.utc), panel=panel, sender=no_alert)
    failed = await observability.operational_metrics(database, now+timedelta(seconds=60))
    assert value(failed, "vpnshop_observation_state", '{monitor="nodes",state="failed"}') == 1
    assert math.isnan(value(await observability.security_metrics(database, now+timedelta(seconds=60)), "vpnshop_nodes_down"))
    assert "private" not in failed
    monkeypatch.setattr(node_health, "_now", lambda: (now+timedelta(seconds=120)).replace(tzinfo=timezone.utc))
    await node_health.nodes_health_config(node_health.MonitorConfigIn(enabled=False), database, SimpleNamespace(email="admin@example.test"))
    disabled = await observability.operational_metrics(database, now+timedelta(seconds=120))
    assert value(disabled, "vpnshop_observation_state", '{monitor="nodes",state="disabled"}') == 1
    await node_health.nodes_health_config(node_health.MonitorConfigIn(enabled=True), database, SimpleNamespace(email="admin@example.test"))
    pending = await observability.operational_metrics(database, now+timedelta(seconds=120))
    assert value(pending, "vpnshop_observation_state", '{monitor="nodes",state="pending"}') == 1
    monkeypatch.setattr(settings, "remnawave_url", "")
    monkeypatch.setattr(settings, "remnawave_token", "")
    await node_health.monitor_pass(database, (now+timedelta(seconds=180)).replace(tzinfo=timezone.utc))
    unconfigured = await observability.operational_metrics(database, now+timedelta(seconds=180))
    assert value(unconfigured, "vpnshop_observation_state", '{monitor="nodes",state="unconfigured"}') == 1


@pytest.mark.asyncio
async def test_full_node_page_is_not_mistaken_for_complete_inventory(database, monkeypatch):
    monkeypatch.setattr(node_health, "_redis", lambda: None)
    now = datetime.utcnow().replace(microsecond=0)
    panel = Panel()
    panel.nodes = [{"uuid": f"node-{i}", "isConnected": True} for i in range(500)]
    await node_health.monitor_pass(database, now.replace(tzinfo=timezone.utc), panel=panel, sender=no_alert)
    output = await observability.operational_metrics(database, now)
    assert value(output, "vpnshop_nodes_observed", '{status="online"}') == 500
    assert value(output, "vpnshop_observation_state", '{monitor="nodes",state="partial"}') == 1


@pytest.mark.asyncio
async def test_declared_node_total_preserves_incident_across_a_short_page(database, monkeypatch):
    monkeypatch.setattr(node_health, "_redis", lambda: None)
    await node_health._save(database, node_health.CONFIG_KEY, {"auto_restart": False})
    await database.commit()
    now = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)
    outage = {"uuid": "known-node", "isConnected": False}

    async def check(minute, response):
        async def list_nodes(**kwargs):
            return response
        return await node_health.monitor_pass(database, now + timedelta(minutes=minute),
                                              panel=SimpleNamespace(list_nodes=list_nodes), sender=no_alert)

    await check(0, [outage])
    assert (await check(11, [outage]))["alerts"] == ["known-node"]
    await check(12, {"response": {"nodes": [], "total": 2}})
    moment = now + timedelta(minutes=12)
    assert (await observation_state.read(database, "nodes", moment)).state == "partial"
    assert math.isnan(value(await observability.security_metrics(database, moment), "vpnshop_nodes_down"))
    assert (await check(13, [{**outage, "isConnected": True}]))["recovered"] == ["known-node"]


@pytest.mark.asyncio
async def test_full_node_page_with_matching_total_is_complete(database, monkeypatch):
    monkeypatch.setattr(node_health, "_redis", lambda: None)
    rows = [{"uuid": f"node-{i}", "isConnected": True} for i in range(500)]

    async def list_nodes(**kwargs):
        return {"response": rows, "total": len(rows)}

    now = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)
    await node_health.monitor_pass(database, now, panel=SimpleNamespace(list_nodes=list_nodes), sender=no_alert)
    sample = await observation_state.read(database, "nodes", now)
    assert sample.state == "ok" and sample.counts["online"] == len(rows)


@pytest.mark.asyncio
async def test_outage_survives_absence_from_a_full_page(database, monkeypatch):
    monkeypatch.setattr(node_health, "_redis", lambda: None)
    await node_health._save(database, node_health.CONFIG_KEY, {"auto_restart": False})
    await database.commit()
    panel = Panel()
    now = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)

    async def check(minutes):
        return await node_health.monitor_pass(database, now + timedelta(minutes=minutes), panel=panel, sender=no_alert)

    panel.nodes = [{"uuid": "known-node", "isConnected": False}]
    await check(0)
    assert (await check(11))["alerts"] == ["known-node"]
    panel.nodes = [{"uuid": f"page-{i}", "isConnected": True} for i in range(500)]
    await check(12)
    panel.nodes = [{"uuid": "known-node", "isConnected": True}]
    assert (await check(13))["recovered"] == ["known-node"]
    assert (await check(14))["recovered"] == []


@pytest.mark.parametrize("bad_nodes", [
    [{"name": "anonymous", "isConnected": True}],
    [{"uuid": "known-node", "isConnected": True}, {"uuid": "known-node", "isConnected": False}],
])
@pytest.mark.asyncio
async def test_ambiguous_node_identity_cannot_clear_an_incident(database, monkeypatch, bad_nodes):
    monkeypatch.setattr(node_health, "_redis", lambda: None)
    await node_health._save(database, node_health.CONFIG_KEY, {"auto_restart": False})
    await database.commit()
    panel = Panel()
    now = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)

    async def check(minutes):
        return await node_health.monitor_pass(database, now + timedelta(minutes=minutes), panel=panel, sender=no_alert)

    panel.nodes = [{"uuid": "known-node", "isConnected": False}]
    await check(0)
    assert (await check(11))["alerts"] == ["known-node"]
    panel.nodes = bad_nodes
    invalid = await check(12)
    assert invalid.get("error") and invalid["recovered"] == [] and invalid["restarted"] == []
    assert (await observation_state.read(database, "nodes", now + timedelta(minutes=12))).state == "failed"
    panel.nodes = [{"uuid": "known-node", "isConnected": True}]
    assert (await check(13))["recovered"] == ["known-node"]
    assert (await check(14))["recovered"] == []


@pytest.mark.asyncio
async def test_invalid_node_inventory_cannot_be_a_healthy_empty_result(database, monkeypatch):
    monkeypatch.setattr(node_health, "_redis", lambda: None)
    now = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)
    responses = [
        ({"unexpected": "shape"}, "failed"),
        ({"response": {"nodes": None}}, "failed"),
        ({"response": [{"uuid": "valid", "isConnected": True}, None]}, "failed"),
        ({"nodes": [{"uuid": "valid"}], "total": 0}, "failed"),
        ({"response": {"nodes": [], "total": 0}, "total": 2}, "failed"),
        ({"data": {"items": [], "total": False}}, "failed"),
        ([], "ok"),
        ({"response": []}, "ok"),
        ({"response": {"nodes": []}}, "ok"),
        ({"data": {"items": []}}, "ok"),
    ]
    for offset, (response, expected) in enumerate(responses):
        async def list_nodes(_response=response, **kwargs):
            return _response

        checked = now+timedelta(seconds=offset)
        result = await node_health.monitor_pass(database, checked, panel=SimpleNamespace(list_nodes=list_nodes), sender=no_alert)
        sample = await observation_state.read(database, "nodes", checked)
        assert sample.state == expected, response
        down = value(await observability.security_metrics(database, checked), "vpnshop_nodes_down")
        if expected == "failed":
            assert result["error"] and math.isnan(down)
        else:
            assert sample.counts == {"online": 0, "offline": 0, "disabled": 0, "unknown": 0}
            assert down == 0


@pytest.mark.asyncio
async def test_config_disable_wins_over_same_timestamp_inflight_node_check(database, monkeypatch, tmp_path):
    monkeypatch.setattr(node_health, "_redis", lambda: None)
    now = datetime(2026, 12, 2, 12, tzinfo=timezone.utc)
    monkeypatch.setattr(node_health, "_now", lambda: now)
    engine = database.bind
    owns_engine = engine.dialect.name == "sqlite"
    if owns_engine:
        # A file is essential: independent transactions must not share the
        # in-memory SQLite fixture's single connection.
        engine = create_async_engine(f"sqlite+aiosqlite:///{tmp_path / 'node-config-race.db'}")
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    entered, finish = asyncio.Event(), asyncio.Event()
    actions = []

    async def list_nodes(**kwargs):
        entered.set()
        await finish.wait()
        return {"response": [{"uuid": "private-down", "isConnected": False}]}

    async def restart_node(uuid):
        actions.append(uuid)

    panel = SimpleNamespace(list_nodes=list_nodes, restart_node=restart_node)
    task = None
    try:
        async with sessions() as seed:
            await node_health._save(seed, node_health.CONFIG_KEY, dict(node_health.DEFAULT_CONFIG))
            await node_health._save(seed, node_health.STATE_KEY, {"nodes": {
                "private-down": {"down_since": (now-timedelta(minutes=20)).isoformat()}}})
            await seed.commit()
        async with sessions() as collector:
            task = asyncio.create_task(node_health.monitor_pass(collector, panel=panel, sender=no_alert))
            await asyncio.wait_for(entered.wait(), 5)
            async with sessions() as admin:
                await node_health.nodes_health_config(node_health.MonitorConfigIn(enabled=False), admin,
                                                      SimpleNamespace(email="admin@example.test"))
            finish.set()
            await asyncio.wait_for(task, 5)
        async with sessions() as api:
            assert (await node_health._load(api, node_health.CONFIG_KEY, node_health.DEFAULT_CONFIG))["enabled"] is False
            sample = await observation_state.read(api, "nodes", now)
            assert sample.state == "disabled"
            assert math.isnan(value(await observability.security_metrics(api, now), "vpnshop_nodes_down"))
            assert actions == [], "a disabled in-flight check must not restart nodes"
            state = await node_health._load(api, node_health.STATE_KEY, {})
            assert "checked_at" not in state, "an obsolete check must not overwrite monitor state"
        async with sessions() as admin:
            await node_health.nodes_health_config(node_health.MonitorConfigIn(enabled=True), admin,
                                                  SimpleNamespace(email="admin@example.test"))
        async with sessions() as api:
            assert (await observation_state.read(api, "nodes", now)).state == "pending"
    finally:
        finish.set()
        if task is not None and not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
        if owns_engine:
            await engine.dispose()


@pytest.mark.asyncio
async def test_certificate_snapshot_keeps_source_age_and_excludes_private_hosts(database, monkeypatch):
    now = datetime(2026, 12, 2, 12)
    hosts = {"private-valid.example": 90, "private-warning.example": 10, "private-critical.example": 2,
             "private-expired.example": -1, "private-unknown.example": None}
    asked = []

    def read(host):
        asked.append(host)
        return hosts[host]

    monkeypatch.setattr(ops_alerts, "shop_hosts", lambda: list(hosts))
    monkeypatch.setattr(ops_alerts, "_CERT_CACHE", {"at": None, "days": {}})
    await ops_alerts.certificate_check(now, read, db=database)
    await database.commit()
    await ops_alerts.certificate_check(now+timedelta(minutes=5), read, db=database)
    await database.commit()
    assert len(asked) == 5
    # An API process has no collector cache. The committed sample is sufficient.
    monkeypatch.setattr(ops_alerts, "_CERT_CACHE", {"at": None, "days": {}})
    async with async_sessionmaker(database.bind)() as api_session:
        output = await observability.operational_metrics(api_session, now+timedelta(minutes=5))
    assert value(output, "vpnshop_observation_age_seconds", '{monitor="certificates"}') == 300
    assert value(output, "vpnshop_observation_state", '{monitor="certificates",state="partial"}') == 1
    assert math.isnan(value(output, "vpnshop_certificate_minimum_days_remaining"))
    for status in ("valid", "warning", "critical", "expired", "unknown"):
        assert value(output, "vpnshop_certificates_observed", f'{{status="{status}"}}') == 1
    raw = await database.scalar(select(AppSetting.value).where(AppSetting.key == observation_state.KEYS["certificates"]))
    assert "private" not in raw and "example" not in raw and "private" not in output
    stale = await observability.operational_metrics(database, now+timedelta(hours=7))
    assert value(stale, "vpnshop_observation_state", '{monitor="certificates",state="stale"}') == 1
    assert math.isnan(value(stale, "vpnshop_certificates_observed", '{status="valid"}'))


@pytest.mark.asyncio
async def test_certificates_valid_failed_unconfigured_and_disabled(database, monkeypatch):
    now = datetime(2026, 12, 2, 12)
    monkeypatch.setattr(ops_alerts, "shop_hosts", lambda: ["private.example"])
    monkeypatch.setattr(ops_alerts, "_CERT_CACHE", {"at": None, "days": {}})
    await ops_alerts.certificate_check(now, lambda host: 30, db=database)
    output = await observability.operational_metrics(database, now)
    assert value(output, "vpnshop_certificate_minimum_days_remaining") == 30

    def failed(host):
        raise OSError("private host and token")

    await ops_alerts.certificate_check(now+timedelta(hours=6), failed, db=database)
    output = await observability.operational_metrics(database, now+timedelta(hours=6))
    assert value(output, "vpnshop_observation_state", '{monitor="certificates",state="failed"}') == 1
    assert math.isnan(value(output, "vpnshop_certificate_minimum_days_remaining"))
    assert "private" not in output
    monkeypatch.setattr(ops_alerts, "shop_hosts", lambda: [])
    await ops_alerts.certificate_check(now+timedelta(hours=6, minutes=1), failed, db=database)
    output = await observability.operational_metrics(database, now+timedelta(hours=6, minutes=1))
    assert value(output, "vpnshop_observation_state", '{monitor="certificates",state="unconfigured"}') == 1
    monkeypatch.setattr(settings, "app_env", "test")
    await ops_alerts.certificate_monitor(database, now+timedelta(hours=6, minutes=2))
    output = await observability.operational_metrics(database, now+timedelta(hours=6, minutes=2))
    assert value(output, "vpnshop_observation_state", '{monitor="certificates",state="disabled"}') == 1


@pytest.mark.asyncio
async def test_unknown_certificate_probe_cannot_resolve_an_open_expiry_alert(database, monkeypatch):
    now = datetime(2026, 12, 2, 12)
    monkeypatch.setattr(ops_alerts, "shop_hosts", lambda: ["private.example"])
    monkeypatch.setattr(ops_alerts, "_CERT_CACHE", {"at": None, "days": {}})
    sent = []

    async def sender(message):
        sent.append(message)
        return True

    def failed(host):
        raise RuntimeError("private exception and token")

    # Keep the existing policy: no initial expiry alert without a known date.
    assert await ops_alerts.certificate_check(now, failed, db=database) == []
    await database.commit()
    critical_at = now+ops_alerts.CERT_EVERY
    problems = await ops_alerts.certificate_check(critical_at, lambda host: 2, db=database)
    assert (await ops_alerts.dispatch(database, problems, critical_at, sender))["sent"] == ["cert:private.example"]
    for offset, read in enumerate((failed, lambda host: None), 2):
        checked = now+ops_alerts.CERT_EVERY*offset
        # A restarted collector must retain the durable unresolved alert too.
        monkeypatch.setattr(ops_alerts, "_CERT_CACHE", {"at": None, "days": {}})
        problems = await ops_alerts.certificate_check(checked, read, db=database)
        result = await ops_alerts.dispatch(database, problems, checked, sender)
        assert result["resolved"] == []
        assert await database.get(AppSetting, "ops_alert:cert:private.example") is not None
        assert (await observation_state.read(database, "certificates", checked)).state == "failed"
        assert not any("✅ Решено" in message or "private exception" in message for message in sent)
    healthy_at = now+ops_alerts.CERT_EVERY*4
    problems = await ops_alerts.certificate_check(healthy_at, lambda host: 30, db=database)
    assert (await ops_alerts.dispatch(database, problems, healthy_at, sender))["resolved"] == ["cert:private.example"]
    assert sent[-1].startswith("✅ Решено:")
    assert await database.get(AppSetting, "ops_alert:cert:private.example") is None


@pytest.mark.asyncio
async def test_certificate_scheduler_records_without_alert_recipients(database, monkeypatch):
    monkeypatch.setattr(settings, "app_env", "production")
    monkeypatch.setattr(ops_alerts, "recipients", lambda: {"telegram": False, "email": False})
    monkeypatch.setattr(ops_alerts, "shop_hosts", lambda: ["private.example"])
    monkeypatch.setattr(ops_alerts, "cert_days_left", lambda host: 23)
    monkeypatch.setattr(ops_alerts, "_CERT_CACHE", {"at": None, "days": {}})

    async def sleep(seconds):
        if seconds == ops_alerts.TICK_SECONDS:
            raise asyncio.CancelledError

    @asynccontextmanager
    async def session():
        yield database

    monkeypatch.setattr(ops_alerts, "asyncio", SimpleNamespace(sleep=sleep))
    with pytest.raises(asyncio.CancelledError):
        await ops_alerts.ops_alert_scheduler(session)
    async with async_sessionmaker(database.bind)() as api_session:
        output = await observability.operational_metrics(api_session)
    assert value(output, "vpnshop_certificate_minimum_days_remaining") == 23


@pytest.mark.asyncio
async def test_older_replica_cannot_replace_a_newer_sample(database):
    now = datetime(2026, 12, 2, 12)
    await observation_state.record(database, "nodes", now, "failed")
    await database.commit()
    await observation_state.record(database, "nodes", now-timedelta(seconds=10), "ok",
                                   counts={"online": 5, "offline": 0, "disabled": 0, "unknown": 0})
    await database.commit()
    output = await observability.operational_metrics(database, now)
    assert value(output, "vpnshop_observation_state", '{monitor="nodes",state="failed"}') == 1


@pytest.mark.asyncio
@pytest.mark.parametrize("raw", ["not-json", "[]", '{"version":1,"checked_at":"bad","state":"ok"}',
    json.dumps({"version": 1, "checked_at": "2999-01-01T00:00:00", "state": "failed"}),
    json.dumps({"version": 1, "checked_at": "2026-12-02T12:00:00", "state": "ok", "counts": {"online": -1}})])
async def test_invalid_or_future_observation_is_never_zero_down(database, raw):
    database.add(AppSetting(key=observation_state.KEYS["nodes"], value=raw))
    await database.commit()
    now = datetime(2026, 12, 2, 12)
    output = await observability.operational_metrics(database, now)
    assert value(output, "vpnshop_observation_state", '{monitor="nodes",state="invalid"}') == 1
    assert math.isnan(value(await observability.security_metrics(database, now), "vpnshop_nodes_down"))


@pytest.mark.asyncio
async def test_http_metrics_reads_only_shared_samples_and_authenticates(database, monkeypatch):
    from app import db as database_module, main as shop
    now = datetime.utcnow()
    await observation_state.record(database, "nodes", now, "ok", counts={"online": 2, "offline": 1, "disabled": 0, "unknown": 0})
    await observation_state.record(database, "certificates", now, "ok",
                                   counts={"valid": 1, "warning": 0, "critical": 0, "expired": 0, "unknown": 0}, minimum_days=40)
    await database.commit()
    monkeypatch.setattr(database_module, "SessionLocal", async_sessionmaker(database.bind, expire_on_commit=False))
    monkeypatch.setattr(settings, "metrics_enabled", True)
    monkeypatch.setattr(settings, "metrics_token", "metrics-test-token")

    def forbidden(*args, **kwargs):
        raise AssertionError("a metrics scrape must not contact a node or certificate host")

    monkeypatch.setattr(ops_alerts, "cert_days_left", forbidden)
    monkeypatch.setattr(node_health, "_fetch_node_page", forbidden)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=shop.app), base_url="http://localhost") as client:
        assert (await client.get("/metrics")).status_code == 401
        response = await client.get("/metrics", headers={"X-Metrics-Token": "metrics-test-token"})
    assert response.status_code == 200
    assert value(response.text, "vpnshop_nodes_down") == 1
    assert value(response.text, "vpnshop_certificate_minimum_days_remaining") == 40
    families = [line.split()[2] for line in response.text.splitlines() if line.startswith("# TYPE ")]
    assert len(families) == len(set(families)), "each Prometheus metric family is declared once"
