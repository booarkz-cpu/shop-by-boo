"""Bounded, non-personal operational gauges shared by all API replicas."""
from datetime import datetime, timedelta
import math

from sqlalchemy import and_, func, or_, select
from .models import Job, Payment, PaymentProviderEvent, RefundRequest, Subscription, SupportTicket, WorkerState
from . import observation_state

STATUS_METRICS = (
    ('vpnshop_jobs', Job, ('queued', 'processing', 'completed', 'failed')),
    ('vpnshop_payments', Payment, ('pending', 'paid', 'fulfilled', 'failed', 'cancelled', 'refunded')),
    ('vpnshop_refunds', RefundRequest, ('requested', 'approved', 'processing', 'refunded', 'failed', 'review')),
    ('vpnshop_support_tickets', SupportTicket, ('open', 'in_progress', 'answered', 'closed')),
)


def gauge(name, description, values):
    return f'# HELP {name} {description}\n# TYPE {name} gauge\n' + ''.join(
        f'{name}{labels} {"NaN" if isinstance(value, float) and not math.isfinite(value) else value}\n' for labels, value in values)


async def webhook_metrics(db, now):
    """SQL aggregates only: local receipt-to-processing delay, never provider delivery latency."""
    event = PaymentProviderEvent
    pending_statuses = ("verified", "processing", "retry", "failed")
    statuses = (*pending_statuses, "processed")
    pending = event.status.in_(pending_statuses)
    completed = event.status == "processed"
    receipt_valid = and_(event.received_at.is_not(None), event.received_at >= datetime(1970, 1, 1), event.received_at <= now)
    completion_valid = and_(event.processed_at.is_not(None), event.processed_at >= event.received_at, event.processed_at <= now)
    if db.get_bind().dialect.name == "sqlite":
        receipt_valid = and_(receipt_valid, func.julianday(event.received_at).is_not(None))
        completion_valid = and_(completion_valid, func.julianday(event.processed_at).is_not(None))
        duration = (func.julianday(event.processed_at) - func.julianday(event.received_at)) * 86400
    else:
        duration = func.extract("epoch", event.processed_at - event.received_at)
    pending_valid = and_(receipt_valid, event.processed_at.is_(None))
    processed_valid = and_(receipt_valid, completion_valid)
    recent = and_(completed, processed_valid, event.processed_at >= now - timedelta(days=1))
    # One statement keeps counts and durations on the same database snapshot while workers finish events.
    statistics = (await db.execute(select(
        *(func.count().filter(event.status == status).label(status) for status in statuses),
        func.count().label("total"),
        func.min(event.received_at).filter(pending, pending_valid).label("oldest"),
        func.count().filter(pending, ~pending_valid).label("bad_pending"),
        func.count().filter(completed, ~processed_valid).label("bad_processed"),
        func.count().filter(recent).label("samples"),
        func.avg(duration).filter(recent).label("mean"),
        func.max(duration).filter(recent).label("maximum"),
    ))).mappings().one()
    counts = {status: statistics[status] for status in statuses}
    counts["other"] = statistics["total"] - sum(counts.values())
    oldest = statistics["oldest"]
    age = (now - oldest).total_seconds() if oldest else 0
    if statistics["bad_pending"] or counts["other"]:
        age = math.nan
    samples = statistics["samples"]
    return ''.join([
        gauge("vpnshop_webhook_events", "Payment webhook records by bounded status; no event or provider labels",
              [(f'{{status="{status}"}}', count) for status, count in counts.items()]),
        gauge("vpnshop_webhook_pending_oldest_age_seconds", "Age since latest stored local receipt or claim of oldest outstanding webhook; NaN for invalid timing or unknown status",
              [("", round(age, 3))]),
        gauge("vpnshop_webhook_invalid_timestamps", "Webhook records with missing, future or inconsistent local timestamps",
              [('{phase="pending"}', statistics["bad_pending"]), ('{phase="processed"}', statistics["bad_processed"])]),
        gauge("vpnshop_webhook_processing_samples", "Valid webhook completions in the last 24 hours used for local processing delay", [("", samples)]),
        gauge("vpnshop_webhook_processing_seconds", "Latest local receipt or claim to completion in the last 24 hours; NaN without valid samples",
              [('{statistic="mean"}', round(float(statistics["mean"]), 3) if samples else math.nan),
               ('{statistic="max"}', round(float(statistics["maximum"]), 3) if samples else math.nan)]),
    ])


async def observation_metrics(db, now):
    lines = []
    states, ages = [], []
    for monitor in observation_state.KEYS:
        sample = await observation_state.read(db, monitor, now)
        states.extend((f'{{monitor="{monitor}",state="{state}"}}', int(sample.state == state)) for state in observation_state.STATES)
        ages.append((f'{{monitor="{monitor}"}}', round(sample.age, 3)))
        name = "vpnshop_nodes_observed" if monitor == "nodes" else "vpnshop_certificates_observed"
        lines.append(gauge(name, "Counts from a fresh bounded observation; NaN when no usable observation exists",
                           [(f'{{status="{status}"}}', sample.counts.get(status, math.nan)) for status in observation_state.COUNT_STATES[monitor]]))
        if monitor == "certificates":
            minimum = sample.minimum_days if sample.state == "ok" and sample.minimum_days is not None else math.nan
            lines.append(gauge("vpnshop_certificate_minimum_days_remaining", "Minimum whole days remaining at the collector check; NaN if incomplete or stale",
                               [("", minimum)]))
    lines.append(gauge("vpnshop_observation_state", "State of a persisted collector observation; exactly one state per monitor", states))
    lines.append(gauge("vpnshop_observation_age_seconds", "Age of the collector timestamp; NaN for missing, invalid or future timestamps", ages))
    return ''.join(lines)


async def operational_metrics(db, now=None):
    now = observation_state.utc(now or datetime.utcnow())
    lines=[]
    for name, model, statuses in STATUS_METRICS:
        rows=(await db.execute(select(model.status, func.count()).group_by(model.status))).all()
        counts=dict(rows)
        other=sum(count for status, count in rows if status not in statuses)
        lines.append(gauge(name, 'Current database records by bounded status',
            [(f'{{status="{status}"}}', int(counts.get(status, 0))) for status in statuses]+[('{status="other"}', other)]))
    oldest=await db.scalar(select(func.min(Job.created_at)).where(Job.status == 'queued'))
    seconds=max(0, (now-oldest).total_seconds()) if oldest else 0
    online=await db.scalar(select(func.count()).select_from(WorkerState).where(
        WorkerState.status == 'online', WorkerState.last_seen_at >= now-timedelta(seconds=90)))
    active=await db.scalar(select(func.count()).select_from(Subscription).where(
        Subscription.lifecycle_status.in_(['active','cancel_scheduled','grace']),
        or_(Subscription.expires_at.is_(None), Subscription.expires_at > now)))
    lines.extend([
        gauge('vpnshop_oldest_queued_job_seconds','Age of oldest queued job including retry backoff',[('',round(seconds,3))]),
        gauge('vpnshop_workers_online','Workers with heartbeat within ninety seconds',[('',int(online or 0))]),
        gauge('vpnshop_subscriptions_active','Current locally active subscriptions, not a remote VPN probe',[('',int(active or 0))]),
        gauge('vpnshop_database_metrics_available','One when this scrape read database metrics',[('',1)]),
    ])
    # v28.147.0 (REQ-INFRA-0025): latency percentiles, disk, memory, CPU load and the database pool.
    from .host_metrics import lines as host_lines
    from .config import settings
    lines.append(host_lines(getattr(settings, 'media_dir', None)))
    lines.append(await webhook_metrics(db, now))
    lines.append(await observation_metrics(db, now))
    return ''.join(lines)


async def security_metrics(db, now=None):
    """v28.75.0 (stage 16): security, backups and Remnawave — counts only, nothing personal."""
    from .models import AuditLog, BackupJob, RemnawaveInstallation, RemnawaveServer
    from .rw_ssh import KEY_MAX_AGE_DAYS
    now = observation_state.utc(now or datetime.utcnow())

    async def audits(action, since):
        return int(await db.scalar(select(func.count()).select_from(AuditLog).where(
            AuditLog.action == action, AuditLog.created_at >= since)) or 0)
    backup = await db.scalar(select(func.max(BackupJob.created_at)).where(BackupJob.status == 'completed'))
    servers = (await db.execute(select(RemnawaveServer.ssh_key_marker, RemnawaveServer.ssh_key_rotated_at))).all()
    due = sum(1 for marker, at in servers if not marker or (at and (now - at).days >= KEY_MAX_AGE_DAYS))
    failed = int(await db.scalar(select(func.count()).select_from(RemnawaveInstallation).where(
        RemnawaveInstallation.status == 'failed', RemnawaveInstallation.finished_at >= now - timedelta(days=1))) or 0)
    nodes = await observation_state.read(db, "nodes", now)
    down = nodes.counts.get("offline", math.nan) if nodes.state == "ok" else math.nan
    return ''.join([
        gauge('vpnshop_admin_login_failures_15m', 'Failed sign-ins to the admin panel in the last 15 minutes',
              [('', await audits('admin.login.failed', now - timedelta(minutes=15)))]),
        gauge('vpnshop_admin_stepup_failures_1h', 'Wrong confirmations of dangerous actions in the last hour',
              [('', await audits('security.stepup.failed', now - timedelta(hours=1)))]),
        gauge('vpnshop_backup_last_success_age_seconds', 'Seconds since the last completed backup (-1: none yet)',
              [('', round((now - backup).total_seconds()) if backup else -1)]),
        gauge('vpnshop_rw_ssh_key_rotation_due', 'Wizard servers with an owner key or a shop key older than the limit',
              [('', due)]),
        gauge('vpnshop_rw_installations_failed_24h', 'Remnawave wizard runs that failed in the last day', [('', failed)]),
        gauge('vpnshop_nodes_down', 'Offline nodes in a complete fresh monitor sample; NaN when incomplete, unknown or stale', [('', down)]),
    ])
