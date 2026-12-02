"""Private incident cards, serialized commands and honest legacy-state projection.

No network operation is part of the state transaction. Public notification intents
record an accepted edge; a claimed attempt is not evidence of Telegram delivery.
"""
from __future__ import annotations

import copy
import hashlib
import json
import logging
import uuid
from dataclasses import dataclass
from datetime import datetime
from types import SimpleNamespace

from sqlalchemy import func, select, text, update
from sqlalchemy.orm import aliased

from .models import (
    AdminUser, AppSetting, AuditLog, IncidentLink, IncidentNotificationIntent,
    IncidentOperation, IncidentTimelineEntry, Job, SecurityIncidentEvent,
)
from .security import PERMISSIONS

logger = logging.getLogger("vpnshop.incidents")
PHASES = ("detected", "acknowledged", "investigating", "mitigated", "resolved", "postmortem")
ACTIVE_PHASES = frozenset(PHASES[:4])
SEVERITIES = ("low", "medium", "high", "critical")
EDGES = {
    "detected": ("acknowledged", "resolved"),
    "acknowledged": ("investigating", "resolved"),
    "investigating": ("mitigated", "resolved"),
    "mitigated": ("investigating", "resolved"),
    "resolved": ("postmortem",),
    "postmortem": (),
}
LINK_PERMISSIONS = {"ops_alert": "ops.diagnostics", "job": "read", "audit_action": "read"}
STATE_FIELDS = (
    "id", "severity", "category", "title", "details", "status", "created_at", "resolved_at",
    "phase", "owner_admin_id", "impact", "postmortem", "version", "updated_at", "origin", "source_key",
)


def now():
    return datetime.utcnow()


def iso(value):
    return value.isoformat() + "Z" if value is not None else None


def pick_language(header: str | None) -> str:
    for item in (header or "").split(","):
        code = item.split(";")[0].strip().lower().split("-")[0]
        if code in {"ru", "en", "uk"}:
            return code
    return "ru"


MESSAGES = {
    "incident_not_found": ("Инцидент не найден", "Incident not found", "Інцидент не знайдено"),
    "incident_conflict": ("Инцидент изменён. Обновите данные и подтвердите действие ещё раз.", "The incident changed. Refresh and confirm the action again.", "Інцидент змінено. Оновіть дані та підтвердьте дію ще раз."),
    "incident_transition_invalid": ("Этот переход стадии недоступен", "This phase transition is unavailable", "Цей перехід стадії недоступний"),
    "incident_operation_conflict": ("Ключ операции уже использован для другого действия", "The operation key was used for a different action", "Ключ операції вже використано для іншої дії"),
    "incident_owner_invalid": ("Ответственный недоступен или не имеет права на инциденты", "The owner is unavailable or cannot manage incidents", "Відповідальний недоступний або не має права на інциденти"),
    "incident_link_not_found": ("Источник или связь не найдены", "Source or link not found", "Джерело або зв'язок не знайдено"),
    "incident_link_exists": ("Этот источник уже связан с инцидентом", "This source is already linked", "Це джерело вже пов'язано з інцидентом"),
    "incident_link_limit": ("Достигнут предел 100 активных связей", "The limit of 100 active links was reached", "Досягнуто межі 100 активних зв'язків"),
    "incident_postmortem_phase": ("Сначала начните разбор решённого инцидента", "Start the resolved incident review first", "Спочатку почніть розбір вирішеного інциденту"),
    "incident_empty_change": ("Нет изменений для сохранения", "There are no changes to save", "Немає змін для збереження"),
    "incident_source_forbidden": ("Нет доступа к источнику", "Access to this source is denied", "Немає доступу до джерела"),
}


class IncidentError(Exception):
    def __init__(self, status, code, current=None):
        super().__init__(code)
        self.status, self.code, self.current = status, code, current

    def body(self, language="ru"):
        result = {"detail": MESSAGES[self.code][("ru", "en", "uk").index(language)], "code": self.code}
        if self.current is not None:
            result["current"] = self.current
        return result


@dataclass(frozen=True)
class Actor:
    kind: str
    id: int | None
    label: str
    permissions: frozenset[str]

    @classmethod
    def admin(cls, admin):
        return cls("admin", admin.id, admin.email, frozenset(PERMISSIONS.get(admin.role, set())))


SYSTEM = Actor("system", None, "regional_watch", frozenset({"ops.incidents", "ops.diagnostics", "read"}))


def effective_phase(row):
    if row.status == "resolved":
        return "postmortem" if row.phase == "postmortem" else "resolved"
    return row.phase if row.phase in ACTIVE_PHASES else "detected"


def state_token(row):
    state = {key: getattr(row, key) for key in STATE_FIELDS}
    return hashlib.sha256(json.dumps(state, sort_keys=True, default=iso, ensure_ascii=False).encode()).hexdigest()


def _owner(row):
    if row is None:
        return None
    return {"id": row.id, "label": row.email,
            "active": not row.disabled and "ops.incidents" in PERMISSIONS.get(row.role, set())}


def summary(row, owner=None):
    phase = effective_phase(row)
    return {"id": row.id, "severity": row.severity, "category": row.category, "title": row.title,
            "details": row.details, "status": row.status, "created_at": iso(row.created_at),
            "resolved_at": iso(row.resolved_at), "phase": phase, "phase_inferred": row.phase != phase,
            "owner": _owner(owner), "impact": row.impact, "version": row.version,
            "state_token": state_token(row), "updated_at": iso(row.updated_at), "origin": row.origin,
            "allowed_transitions": list(EDGES[phase]),
            "postmortem_state": "documented" if (row.postmortem or "").strip() else "draft"}


async def owner_options(db):
    roles = [role for role, permissions in PERMISSIONS.items() if "ops.incidents" in permissions]
    rows = (await db.scalars(select(AdminUser).where(AdminUser.disabled.is_(False), AdminUser.role.in_(roles))
                             .order_by(AdminUser.email, AdminUser.id))).all()
    return [{"id": row.id, "label": row.email} for row in rows]


async def list_incidents(db, *, limit=100):
    rows = (await db.scalars(select(SecurityIncidentEvent).order_by(SecurityIncidentEvent.id.desc())
                            .limit(min(100, max(1, limit))))).all()
    ids = {row.owner_admin_id for row in rows if row.owner_admin_id}
    owners = {row.id: row for row in (await db.scalars(select(AdminUser).where(AdminUser.id.in_(ids)))).all()} if ids else {}
    return [summary(row, owners.get(row.owner_admin_id)) for row in rows]


def visible_detail(detail, permissions=None):
    """Apply current permissions to snapshots too: a replay must not restore revoked source access."""
    result = copy.deepcopy(detail)
    if permissions is None:
        return result
    allowed = {kind for kind, permission in LINK_PERMISSIONS.items() if permission in permissions}
    for key in ("linked_alerts", "actions"):
        result[key] = [item for item in result[key] if item["kind"] in allowed]
    result["timeline"] = [entry for entry in result["timeline"] if entry["kind"] not in {"link_added", "link_removed"}
                          or entry["data"].get("kind") in allowed]
    return result


async def incident_detail(db, incident_id, *, before_id=None, limit=50, permissions=None):
    row = await db.get(SecurityIncidentEvent, incident_id)
    if row is None:
        raise IncidentError(404, "incident_not_found")
    owner = await db.get(AdminUser, row.owner_admin_id) if row.owner_admin_id else None
    result = summary(row, owner)
    limit = min(100, max(1, limit))
    statement = select(IncidentTimelineEntry).where(IncidentTimelineEntry.incident_id == row.id)
    if before_id is not None:
        statement = statement.where(IncidentTimelineEntry.id < before_id)
    entries = (await db.scalars(statement.order_by(IncidentTimelineEntry.id.desc()).limit(limit + 1))).all()
    result.update(postmortem=row.postmortem, timeline=[{
        "id": entry.id, "version": entry.version, "kind": entry.kind, "recorded_at": iso(entry.recorded_at),
        "actor": {"kind": entry.actor_kind, "id": entry.actor_id, "label": entry.actor_label}, "data": entry.data,
    } for entry in entries[:limit]], timeline_next_before_id=entries[limit - 1].id if len(entries) > limit else None,
        linked_alerts=[], actions=[])
    links = (await db.scalars(select(IncidentLink).where(IncidentLink.incident_id == row.id,
                             IncidentLink.removed_at.is_(None)).order_by(IncidentLink.id).limit(100))).all()
    available = await _available_sources(db, links)
    for link in links:
        item = {"id": link.id, "kind": link.kind, "source_ref": link.source_ref, "label": link.label,
                "snapshot": link.snapshot, "source_available": (link.kind, link.source_ref) in available,
                "created_at": iso(link.created_at)}
        result["linked_alerts" if link.kind == "ops_alert" else "actions"].append(item)
    return visible_detail(result, permissions)


async def _available_sources(db, links):
    """At most three bounded local queries; no N+1 or live alert collection on a card read."""
    available = set()
    alerts = {"ops_alert:" + link.source_ref for link in links if link.kind == "ops_alert"}
    if alerts:
        for key in await db.scalars(select(AppSetting.key).where(AppSetting.key.in_(alerts))):
            available.add(("ops_alert", key.removeprefix("ops_alert:")))
    for kind, model in (("job", Job), ("audit_action", AuditLog)):
        ids = {int(link.source_ref) for link in links if link.kind == kind}
        if ids:
            for source_id in await db.scalars(select(model.id).where(model.id.in_(ids))):
                available.add((kind, str(source_id)))
    return available


async def reserve_write(db):
    """SQLite uses a real database write reservation, not simulated PostgreSQL row locking.

    PostgreSQL command keys and rows are locked below. The SQLite no-op UPDATE
    obtains its database writer reservation before reading mutable command state.
    """
    if db.bind.dialect.name == "sqlite":
        await db.execute(update(AppSetting).where(AppSetting.key == "status.regions_state").values(value=AppSetting.value))


async def _operation_lock(db, scope):
    await reserve_write(db)
    if db.bind.dialect.name == "postgresql":
        await db.execute(text("SELECT pg_advisory_xact_lock(:key)"),
                         {"key": int.from_bytes(bytes.fromhex(scope)[:8], "big", signed=True)})


async def locked_incident(db, incident_id):
    row = await db.scalar(select(SecurityIncidentEvent).where(SecurityIncidentEvent.id == incident_id)
                          .with_for_update().execution_options(populate_existing=True))
    if row is None:
        raise IncidentError(404, "incident_not_found")
    return row


async def _validate_owner(db, owner_id):
    if owner_id is None:
        return
    owner = await db.get(AdminUser, owner_id)
    if owner is None or not _owner(owner)["active"]:
        raise IncidentError(422, "incident_owner_invalid")


def _entry(db, row, actor, kind, data, at):
    db.add(IncidentTimelineEntry(incident_id=row.id, version=row.version, kind=kind, recorded_at=at,
                                actor_kind=actor.kind, actor_id=actor.id, actor_label=actor.label, data=data))


def _normalize(db, row, at):
    phase = effective_phase(row)
    if row.phase != phase:
        _entry(db, row, Actor("legacy", None, "legacy writer observed", frozenset()), "legacy_status_observed",
               {"stored_phase": row.phase, "status": row.status, "resolved_at": iso(row.resolved_at),
                "effective_phase": phase}, at)
        row.phase = phase


async def _intent(db, row, edge, at):
    if row.category != "service":
        return
    if await db.scalar(select(IncidentNotificationIntent.id).where(
            IncidentNotificationIntent.incident_id == row.id, IncidentNotificationIntent.edge == edge)):
        return
    db.add(IncidentNotificationIntent(incident_id=row.id, edge=edge, public_title=row.title,
                                      public_details=row.details, accepted_at=at, state="pending", recipient_count=0))


async def _source(db, kind, ref, *, missing_ok=False):
    result = None
    if kind == "ops_alert":
        source = await db.get(AppSetting, "ops_alert:" + ref)
        try:
            value = json.loads(source.value) if source else None
        except (ValueError, TypeError):
            value = None
        if isinstance(value, dict) and isinstance(value.get("title"), str):
            result = (value["title"][:255], {"title": value["title"][:255],
                      "severity": str(value.get("severity") or "")[:16], "sent_at": str(value.get("sent_at") or "")[:40]})
    elif kind in {"job", "audit_action"} and ref.isascii() and ref.isdigit() and 0 < int(ref) < 2**31:
        source = await db.get(Job if kind == "job" else AuditLog, int(ref))
        if source is not None and kind == "job":
            result = (f"Job #{source.id}: {source.kind}"[:255], {"id": source.id, "kind": source.kind,
                      "status": source.status, "attempts": source.attempts, "completed_at": iso(source.completed_at)})
        elif source is not None:
            result = (f"Audit #{source.id}: {source.action}"[:255],
                      {"id": source.id, "action": source.action, "created_at": iso(source.created_at)})
    if result is None and not missing_ok:
        raise IncidentError(404, "incident_link_not_found")
    return result


async def _mutate(db, row, command, payload, actor, at, link_id=None):
    if command == "transition":
        phase = effective_phase(row)
        target = payload["phase"]
        if target not in EDGES[phase]:
            raise IncidentError(409, "incident_transition_invalid", summary(row))
        row.phase = target
        row.status = "open" if target in ACTIVE_PHASES else "resolved"
        if target == "resolved":
            row.resolved_at = at
            await _intent(db, row, "closed", at)
        _entry(db, row, actor, "phase_changed", {"from": phase, "to": target, "note": payload.get("note", "")}, at)
    elif command == "update":
        changes = {key: {"before": getattr(row, key), "after": value} for key, value in payload.items()
                   if key in {"severity", "title", "details", "owner_admin_id", "impact"} and getattr(row, key) != value}
        if not changes:
            raise IncidentError(422, "incident_empty_change")
        if "owner_admin_id" in changes:
            await _validate_owner(db, payload["owner_admin_id"])
        for key in changes:
            setattr(row, key, payload[key])
        _entry(db, row, actor, "metadata_changed", {"changes": changes}, at)
    elif command == "note":
        _entry(db, row, actor, "note_added", {"note": payload["note"]}, at)
    elif command == "postmortem":
        if effective_phase(row) != "postmortem":
            raise IncidentError(409, "incident_postmortem_phase")
        previous = row.postmortem
        row.postmortem = payload["postmortem"]
        _entry(db, row, actor, "postmortem_saved", {"before": previous, "after": row.postmortem,
               "state": "documented" if row.postmortem.strip() else "draft"}, at)
    elif command == "link":
        kind, ref = payload["kind"], payload["source_ref"]
        if LINK_PERMISSIONS[kind] not in actor.permissions:
            raise IncidentError(403, "incident_source_forbidden")
        label, snapshot = await _source(db, kind, ref)
        if kind != "ops_alert":
            ref = str(int(ref))
        active = select(IncidentLink).where(IncidentLink.incident_id == row.id, IncidentLink.removed_at.is_(None))
        if await db.scalar(active.where(IncidentLink.kind == kind, IncidentLink.source_ref == ref)):
            raise IncidentError(409, "incident_link_exists")
        if await db.scalar(select(func.count()).select_from(active.subquery())) >= 100:
            raise IncidentError(409, "incident_link_limit")
        link = IncidentLink(incident_id=row.id, kind=kind, source_ref=ref, label=label, snapshot=snapshot, created_at=at)
        db.add(link)
        await db.flush()
        _entry(db, row, actor, "link_added", {"id": link.id, "kind": kind, "source_ref": ref,
                                            "label": label, "snapshot": snapshot}, at)
    elif command == "unlink":
        link = await db.scalar(select(IncidentLink).where(IncidentLink.id == link_id,
                               IncidentLink.incident_id == row.id, IncidentLink.removed_at.is_(None)))
        if link is None:
            raise IncidentError(404, "incident_link_not_found")
        if LINK_PERMISSIONS[link.kind] not in actor.permissions:
            raise IncidentError(403, "incident_source_forbidden")
        link.removed_at = at
        _entry(db, row, actor, "link_removed", {"id": link.id, "kind": link.kind, "source_ref": link.source_ref,
                                              "label": link.label, "snapshot": link.snapshot}, at)
    else:
        raise ValueError("Unknown incident command")


async def execute(db, actor, command, payload, *, incident_id=None, link_id=None, commit=True,
                  origin="manual", source_key=None, at=None):
    """Apply one validated command; watch uses commit=False within its locked source transaction."""
    at = at or now()
    key = payload.get("operation_key") or str(uuid.uuid4())
    scope = hashlib.sha256(f"{actor.kind}:{actor.id if actor.id is not None else actor.label}:{key}".encode()).hexdigest()
    fingerprint = hashlib.sha256(json.dumps({"command": command, "incident_id": incident_id, "link_id": link_id,
                                "payload": payload}, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    try:
        await _operation_lock(db, scope)
        previous = await db.get(IncidentOperation, scope, populate_existing=True)
        if previous is not None:
            if previous.fingerprint != fingerprint:
                raise IncidentError(409, "incident_operation_conflict")
            result = copy.deepcopy(previous.result)
            if commit:
                await db.commit()
            result["incident"] = visible_detail(result["incident"], actor.permissions)
            result["replayed"] = True
            return await _create_metadata(db, result, command)
        if command == "create":
            await _validate_owner(db, payload.get("owner_admin_id"))
            row = SecurityIncidentEvent(severity=payload["severity"], category=payload["category"], title=payload["title"],
                details=payload.get("details", ""), owner_admin_id=payload.get("owner_admin_id"), impact=payload.get("impact"),
                phase="detected", status="open", version=1, origin=origin, source_key=source_key, created_at=at, updated_at=at)
            db.add(row)
            await db.flush()
            _entry(db, row, actor, "created", {"phase": "detected", "origin": origin}, at)
            await _intent(db, row, "open", at)
        else:
            row = await locked_incident(db, incident_id)
            if payload["expected_version"] != row.version or payload["expected_state_token"] != state_token(row):
                owner = await db.get(AdminUser, row.owner_admin_id) if row.owner_admin_id else None
                raise IncidentError(409, "incident_conflict", summary(row, owner))
            if command == "transition" and payload["phase"] not in EDGES[effective_phase(row)]:
                owner = await db.get(AdminUser, row.owner_admin_id) if row.owner_admin_id else None
                raise IncidentError(409, "incident_transition_invalid", summary(row, owner))
            row.version += 1
            _normalize(db, row, at)
            await _mutate(db, row, command, payload, actor, at, link_id)
            row.updated_at = at
        # The existing helper adds only to this transaction and preserves the
        # validated HTTP request context (or its system fallback for a worker).
        from .main import audit
        await audit(db, "incident.created" if command == "create" else "incident." + command,
                    actor.label, str(row.id), {"result": "ok", "version": row.version, "phase": effective_phase(row)})
        await db.flush()
        result = {"ok": True, "incident": await incident_detail(db, row.id), "operation_key": key}
        db.add(IncidentOperation(key=scope, fingerprint=fingerprint, incident_id=row.id,
                                 result=copy.deepcopy(result), created_at=at))
        if commit:
            await db.commit()
        else:
            await db.flush()
    except Exception:
        if commit:
            await db.rollback()
        raise
    if commit:
        await dispatch_intents(db, [row.id])
    result["incident"] = visible_detail(result["incident"], actor.permissions)
    result["replayed"] = False
    return await _create_metadata(db, result, command)


async def _create_metadata(db, result, command):
    if command == "create":
        # Delivery bookkeeping is intentionally outside the immutable command result.
        count = await db.scalar(select(IncidentNotificationIntent.recipient_count).where(
            IncidentNotificationIntent.incident_id == result["incident"]["id"], IncidentNotificationIntent.edge == "open"))
        result.update(id=result["incident"]["id"], status=result["incident"]["status"], notified=count or 0)
    return result


async def legacy_resolve(db, incident_id, actor, *, commit=True, at=None):
    """Old no-body resolve stays a terminal no-op, including after postmortem began."""
    try:
        await reserve_write(db)
        row = await locked_incident(db, incident_id)
        if row.status == "resolved":
            if commit:
                await db.commit()
            return False
        # Already locked; the same domain edge without new legacy-client preconditions.
        at = at or now()
        row.version += 1
        _normalize(db, row, at)
        await _mutate(db, row, "transition", {"phase": "resolved", "note": ""}, actor, at)
        row.updated_at = at
        from .main import audit
        await audit(db, "incident.resolved", actor.label, str(row.id), {"result": "ok", "version": row.version})
        if commit:
            await db.commit()
        else:
            await db.flush()
    except Exception:
        if commit:
            await db.rollback()
        raise
    if commit:
        await dispatch_intents(db, [incident_id])
    return True


async def dispatch_intents(db, incident_ids, sender=None):
    """Claim each new-code intent once; process death after claim leaves an honest unknown attempt.

    A snapshot, not a possibly edited incident row, is given to the existing
    subscriber/notification policy. No retry daemon or exactly-once transport is implied.
    """
    from . import status_page
    earlier = aliased(IncidentNotificationIntent)
    blocked = select(earlier.id).where(earlier.incident_id == IncidentNotificationIntent.incident_id,
        earlier.id < IncidentNotificationIntent.id, earlier.state.in_(("pending", "attempting"))).exists()
    # There are at most two edges per incident. A second scan picks up a close
    # accepted while its open sender was in flight, without holding a DB lock over I/O.
    for _ in range(2):
        ids = (await db.scalars(select(IncidentNotificationIntent.id).where(
            IncidentNotificationIntent.incident_id.in_(incident_ids), IncidentNotificationIntent.state == "pending")
            .order_by(IncidentNotificationIntent.id))).all()
        claimed_any = False
        for intent_id in ids:
            claimed = await db.scalar(update(IncidentNotificationIntent).where(IncidentNotificationIntent.id == intent_id,
                IncidentNotificationIntent.state == "pending", ~blocked).values(state="attempting", attempted_at=now())
                .returning(IncidentNotificationIntent.id))
            await db.commit()
            if claimed is None:
                continue
            claimed_any = True
            intent = await db.get(IncidentNotificationIntent, intent_id, populate_existing=True)
            snapshot = SimpleNamespace(id=intent.incident_id, category="service", title=intent.public_title,
                                       details=intent.public_details)
            opened = intent.edge == "open"
            try:
                cfg = {**status_page.DEFAULT, **(await status_page._load(db, status_page.CONFIG_KEY, status_page.DEFAULT))}
                if not cfg["notify"]:
                    state, count = "skipped", 0
                else:
                    count = await status_page.notify(db, snapshot, opened, sender)
                    state = "attempted"  # The sender may swallow errors; never label this delivered.
            except Exception:
                await db.rollback()
                logger.warning("Incident notification attempt failed for intent %s", intent_id)
                state, count = "failed", 0
            await db.execute(update(IncidentNotificationIntent).where(IncidentNotificationIntent.id == intent_id)
                             .values(state=state, recipient_count=count))
            await db.commit()
        if not claimed_any:
            break
