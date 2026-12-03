"""Private operations record for v41 incidents, including pre-workflow incidents."""
from datetime import datetime
import json
from typing import Annotated, Literal

from fastapi import HTTPException
from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from .models import AppSetting, IncidentActivity, SecurityIncidentEvent
from .ops_alerts import PREFIX

Stage = Literal["detected", "acknowledged", "investigating", "mitigated", "resolved", "postmortem"]
STAGES = ("detected", "acknowledged", "investigating", "mitigated", "resolved", "postmortem")
AlertKey = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=90)]


class IncidentCreateIn(BaseModel):
    severity: Literal["low", "medium", "high", "critical"]
    category: str = Field(min_length=1, max_length=64)
    title: str = Field(min_length=1, max_length=255)
    details: str = Field(default="", max_length=10000)
    owner: str = Field(default="", max_length=320)
    impact: str = Field(default="", max_length=5000)
    related_alerts: list[AlertKey] = Field(default_factory=list, max_length=50)


class IncidentUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    expected_revision: int = Field(ge=0)
    stage: Stage | None = None
    owner: str | None = Field(default=None, max_length=320)
    impact: str | None = Field(default=None, max_length=5000)
    related_alerts: list[AlertKey] | None = Field(default=None, max_length=50)
    action: str = Field(default="", max_length=5000)
    postmortem: str | None = Field(default=None, max_length=10000)


def empty_record():
    return {"owner": "", "impact": "", "related_alerts": [], "postmortem": ""}


def legacy_history(incident):
    """Previous software recorded detection and resolution, but no intervening stages or attribution."""
    events = [IncidentActivity(incident_id=incident.id, revision=1, stage="detected", actor=None, action="",
                               record=empty_record(), at=incident.created_at)]
    if incident.status == "resolved":
        events.append(IncidentActivity(incident_id=incident.id, revision=2, stage="resolved", actor=None,
                                       action="", record=empty_record(), at=incident.resolved_at))
    return events


def unrecorded_resolution(incident, latest):
    # During a rolling upgrade an older worker can resolve an incident after an operator has recorded its first stages.
    if incident.status == "resolved" and latest is not None and latest.stage not in {"resolved", "postmortem"}:
        return IncidentActivity(incident_id=incident.id, revision=latest.revision + 1, stage="resolved", actor=None,
                                action="", record=latest.record, at=incident.resolved_at)
    return None


def summary(incident, latest):
    latest = unrecorded_resolution(incident, latest) or latest
    record = latest.record if latest else empty_record()
    return {"id": incident.id, "severity": incident.severity, "category": incident.category, "title": incident.title,
            "details": incident.details, "status": incident.status, "created_at": str(incident.created_at),
            "resolved_at": str(incident.resolved_at) if incident.resolved_at else None,
            "stage": latest.stage if latest else ("resolved" if incident.status == "resolved" else "detected"),
            "revision": latest.revision if latest else 0, "owner": record["owner"], "impact": record["impact"]}


async def incident_list(db):
    latest_revision = (select(func.max(IncidentActivity.revision))
                       .where(IncidentActivity.incident_id == SecurityIncidentEvent.id)
                       .correlate(SecurityIncidentEvent).scalar_subquery())
    rows = await db.execute(
        select(SecurityIncidentEvent, IncidentActivity)
        .outerjoin(IncidentActivity, (IncidentActivity.incident_id == SecurityIncidentEvent.id)
                   & (IncidentActivity.revision == latest_revision))
        .order_by(SecurityIncidentEvent.id.desc()).limit(100)
        .execution_options(populate_existing=True)
    )
    return [summary(incident, latest) for incident, latest in rows]


async def lock_incident(db, incident_id):
    query = select(SecurityIncidentEvent).where(SecurityIncidentEvent.id == incident_id).with_for_update()
    incident = await db.scalar(query.execution_options(populate_existing=True))
    if incident is None:
        raise HTTPException(404, "Инцидент не найден")
    return incident


async def detail(db, incident_id):
    # PostgreSQL READ COMMITTED takes a new snapshot for every statement.
    rows = (await db.execute(
        select(SecurityIncidentEvent, IncidentActivity)
        .outerjoin(IncidentActivity, IncidentActivity.incident_id == SecurityIncidentEvent.id)
        .where(SecurityIncidentEvent.id == incident_id).order_by(IncidentActivity.revision)
        .execution_options(populate_existing=True)
    )).all()
    if not rows:
        raise HTTPException(404, "Инцидент не найден")
    incident = rows[0][0]
    events = [event for _, event in rows if event is not None]
    last = events[-1] if events else None
    record = last.record if last else empty_record()
    history = events or legacy_history(incident)
    recovered = unrecorded_resolution(incident, last)
    if recovered is not None:
        history.append(recovered)
    timeline = []
    previous = None
    for entry in history:
        changed = [key for key in entry.record if previous is not None and previous[key] != entry.record[key]]
        timeline.append({"stage": entry.stage, "actor": entry.actor, "action": entry.action, "changed_fields": changed,
                         "at": entry.at.isoformat() + "Z" if entry.at else None})
        previous = entry.record
    return {**summary(incident, last), "related_alerts": record["related_alerts"], "postmortem": record["postmortem"],
            "timeline": timeline}


async def linked_alerts(db, keys, previous):
    """Keep alert titles visible even after the alert dispatcher clears the open alert."""
    keys = list(dict.fromkeys(keys))
    known = {item["key"]: item["title"] for item in previous}
    new = [PREFIX + key for key in keys if key not in known]
    if new:
        for row in await db.scalars(select(AppSetting).where(AppSetting.key.in_(new))):
            key = row.key[len(PREFIX):]
            known[key] = json.loads(row.value).get("title") or key
    if any(key not in known for key in keys):
        raise HTTPException(422, "Связанное оповещение не найдено среди открытых")
    return [{"key": key, "title": known[key]} for key in keys]


def detected(db, incident, actor, record, at):
    db.add(IncidentActivity(incident_id=incident.id, revision=1, stage="detected", actor=actor, action="", record=record, at=at))


async def change(db, incident, actor, update, *, direct_resolve=False, at=None):
    """The caller holds the incident row lock and commits the state, timeline and audit together."""
    last = await db.scalar(select(IncidentActivity).where(IncidentActivity.incident_id == incident.id)
                           .order_by(IncidentActivity.revision.desc()).limit(1))
    recovered = unrecorded_resolution(incident, last)
    current = summary(incident, recovered or last)
    if direct_resolve and incident.status == "resolved":
        return False
    if not direct_resolve and current["revision"] != update.expected_revision:
        raise HTTPException(409, "Карточка инцидента изменилась. Обновите её перед сохранением")
    old_stage = current["stage"]
    stage = "resolved" if direct_resolve else update.stage or old_stage
    if stage != old_stage and not direct_resolve and STAGES.index(stage) != STAGES.index(old_stage) + 1:
        raise HTTPException(409, "Выберите следующий этап инцидента")
    previous = last.record if last else empty_record()
    record = previous.copy()
    for field in ("owner", "impact", "postmortem"):
        value = getattr(update, field)
        if value is not None:
            record[field] = value
    if update.related_alerts is not None:
        record["related_alerts"] = await linked_alerts(db, update.related_alerts, previous["related_alerts"])
    if stage == "postmortem" and not record["postmortem"]:
        raise HTTPException(422, "Заполните разбор инцидента")
    if stage == old_stage and record == previous and not update.action:
        return False
    revision = current["revision"]
    if last is None:
        baseline = legacy_history(incident)
        db.add_all(baseline)
        revision = baseline[-1].revision
    elif recovered is not None:
        db.add(recovered)
    now = at or datetime.utcnow()
    resolved_now = stage == "resolved" and incident.status != "resolved"
    if resolved_now:
        incident.status, incident.resolved_at = "resolved", now
    db.add(IncidentActivity(incident_id=incident.id, revision=revision + 1, stage=stage, actor=actor,
                            action=update.action, record=record, at=now))
    identity = incident.id
    try:
        await db.flush()
    except IntegrityError:
        # A competing insert is detectable even on engines without SELECT FOR UPDATE.
        await db.rollback()
        latest = await db.scalar(select(func.max(IncidentActivity.revision)).where(IncidentActivity.incident_id == identity))
        if latest and latest > current["revision"]:
            raise HTTPException(409, "Карточка инцидента изменилась. Обновите её перед сохранением") from None
        raise
    from .main import audit
    await audit(db, "incident.resolved" if resolved_now else "incident.updated", actor, str(incident.id),
                {"stage": stage, "revision": revision + 1, "changed_fields": [key for key in record if record[key] != previous[key]]})
    return resolved_now
